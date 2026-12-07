"""Backups the user does not have to remember to take.

* Scheduled backups (Settings > Backup): daily, weekly or monthly, into a
  folder of the user's choice, keeping the newest N. They are ordinary
  `.helyosfer-backup` files, protected by a backup password the user chooses
  once. That password is kept on this device under the same protection as
  the encryption key (DPAPI on Windows), so later backups need no typing;
  restoring one on another computer needs the password itself.
* A copy of the database before its schema is upgraded, so a failed or
  unwanted upgrade can be undone.
* A list of the copies Helyosfer keeps by itself (before a restore, before
  an upgrade, scheduled ones), so the user can find and restore them.
"""

from __future__ import annotations

import datetime
import os
import sqlite3
from contextlib import closing
from pathlib import Path

from utils.errors import DecryptionError, KeyUnavailableError

AUTO_PREFIX = "helyosfer-auto-"
PRE_MIGRATION_PREFIX = "pre-upgrade-"
BACKUP_SUFFIX = ".helyosfer-backup"
_SECRET_FILE = "auto-backup.secret"
_INTERVAL_DAYS = {"daily": 1, "weekly": 7, "monthly": 30}
_KEEP_PRE_MIGRATION = 3


# -- the stored backup password ---------------------------------------------------
def _secret_slot():
    from utils.app_paths import data_dir
    from utils.crypto import active_key_provider
    from utils.key_provider import escrow_slot

    return escrow_slot(active_key_provider(), data_dir(), "auto-backup-key")


def store_passphrase(passphrase: str) -> None:
    """Keeps the backup password, sealed with a key the OS protects."""
    from utils import aead_crypto
    from utils.app_paths import data_dir
    from utils.key_provider import clear_escrow_slot

    if not isinstance(passphrase, str) or len(passphrase) < 12:
        raise ValueError("Yedek şifresi en az 12 karakter olmalıdır.")
    slot = _secret_slot()
    if slot is None:
        raise KeyUnavailableError("Yedek şifresi bu cihazda saklanamıyor.")
    clear_escrow_slot(slot)
    key = os.urandom(32)
    slot.store_key(key)
    sealed = aead_crypto.encrypt(passphrase, key)
    target = Path(data_dir()) / _SECRET_FILE
    staged = target.with_suffix(".tmp")
    staged.write_text(sealed, encoding="utf-8")
    os.replace(staged, target)


def load_passphrase() -> str | None:
    from utils import aead_crypto
    from utils.app_paths import data_dir

    target = Path(data_dir()) / _SECRET_FILE
    if not target.exists():
        return None
    slot = _secret_slot()
    key = slot.load_key() if slot is not None else None
    if key is None:
        return None
    try:
        return aead_crypto.decrypt(target.read_text(encoding="utf-8"), key)
    except (DecryptionError, ValueError, OSError):
        return None


def forget_passphrase() -> None:
    from utils.app_paths import data_dir
    from utils.key_provider import clear_escrow_slot

    clear_escrow_slot(_secret_slot())
    try:
        (Path(data_dir()) / _SECRET_FILE).unlink()
    except FileNotFoundError:
        pass


# -- scheduled backups ---------------------------------------------------------
def is_due(interval: str, last_backup_at: str,
           now: datetime.datetime | None = None) -> bool:
    days = _INTERVAL_DAYS.get(interval)
    if days is None:
        return False
    if not last_backup_at:
        return True
    try:
        last = datetime.datetime.fromisoformat(last_backup_at)
    except ValueError:
        return True
    now = now or datetime.datetime.now()
    return now - last >= datetime.timedelta(days=days) - datetime.timedelta(hours=1)


def default_folder() -> str:
    from utils.app_paths import data_dir

    return str(Path(data_dir()) / "backups")


def take_backup(folder: str, passphrase: str, *, keep: int,
                config_path: str | None = None,
                now: datetime.datetime | None = None) -> str:
    """Writes one scheduled backup and removes the oldest beyond `keep`."""
    from database.db import DB_NAME
    from services.backup_service import create_backup

    now = now or datetime.datetime.now()
    target_folder = Path(folder or default_folder())
    target_folder.mkdir(parents=True, exist_ok=True)
    destination = target_folder / f"{AUTO_PREFIX}{now:%Y%m%d-%H%M%S}{BACKUP_SUFFIX}"
    from utils.crypto import active_key_provider

    create_backup(destination, passphrase, db_path=DB_NAME,
                  config_path=config_path, key_provider=active_key_provider())
    prune(target_folder, keep)
    return str(destination)


def prune(folder, keep: int) -> list[str]:
    """Deletes the oldest scheduled backups beyond the newest `keep`."""
    backups = sorted(Path(folder).glob(f"{AUTO_PREFIX}*{BACKUP_SUFFIX}"))
    removed = []
    for old in backups[:-keep] if keep > 0 else backups:
        try:
            old.unlink()
            removed.append(str(old))
        except OSError:
            continue
    return removed


def run_if_due(store, now: datetime.datetime | None = None) -> str | None:
    """Takes a scheduled backup when one is due; returns its path or None."""
    from utils import preferences

    prefs = preferences.current()
    if not is_due(prefs.backup_interval, prefs.last_backup_at, now):
        return None
    passphrase = load_passphrase()
    if passphrase is None:
        return None
    path = take_backup(
        prefs.backup_folder, passphrase, keep=prefs.backup_keep,
        config_path=getattr(store, "path", None), now=now,
    )
    stamp = (now or datetime.datetime.now()).isoformat(timespec="seconds")
    preferences.update(store, last_backup_at=stamp)
    return path


# -- before a schema upgrade -----------------------------------------------------
def snapshot_before_upgrade(db_path: str, target_version: int) -> str | None:
    """Copies the database aside when its schema is older than this build's.

    Only an existing database with an older `user_version` is copied; the
    copy is a consistent SQLite backup, kept next to the database, and only
    the newest three are kept.
    """
    path = Path(db_path)
    if not path.exists():
        return None
    try:
        with closing(sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro",
                                     uri=True)) as conn:
            found = conn.execute("PRAGMA user_version").fetchone()[0]
            tables = conn.execute(
                "SELECT COUNT(*) FROM sqlite_master WHERE type='table'"
            ).fetchone()[0]
    except sqlite3.Error:
        return None
    if not tables or found >= target_version:
        return None
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    copy = path.with_name(f"{PRE_MIGRATION_PREFIX}v{found}-{stamp}.db")
    with closing(sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro",
                                 uri=True)) as source:
        with closing(sqlite3.connect(copy)) as destination:
            source.backup(destination)
    try:
        os.chmod(copy, 0o600)
    except OSError:
        pass
    older = sorted(path.parent.glob(f"{PRE_MIGRATION_PREFIX}*.db"))
    for old in older[:-_KEEP_PRE_MIGRATION]:
        try:
            old.unlink()
        except OSError:
            continue
    return str(copy)


# -- what is kept ----------------------------------------------------------------
def kept_copies(backup_folder: str | None = None) -> list[dict]:
    """The copies Helyosfer made by itself, newest first.

    [{path, name, kind ('auto' | 'pre-restore' | 'pre-upgrade'), size, modified}]
    """
    from utils.app_paths import data_dir

    folders = {Path(data_dir())}
    folders.add(Path(backup_folder or default_folder()))
    found: list[dict] = []
    for folder in folders:
        if not folder.is_dir():
            continue
        for item in folder.iterdir():
            name = item.name
            if name.startswith(AUTO_PREFIX) and name.endswith(BACKUP_SUFFIX):
                kind = "auto"
            elif name.startswith("pre-restore-") and name.endswith(BACKUP_SUFFIX):
                kind = "pre-restore"
            elif name.startswith(PRE_MIGRATION_PREFIX) and name.endswith(".db"):
                kind = "pre-upgrade"
            else:
                continue
            try:
                stat = item.stat()
            except OSError:
                continue
            found.append({
                "path": str(item), "name": name, "kind": kind,
                "size": stat.st_size,
                "modified": datetime.datetime.fromtimestamp(stat.st_mtime),
            })
    found.sort(key=lambda entry: entry["modified"].timestamp(), reverse=True)
    return found


def restore_database_copy(path: str) -> None:
    """Puts a pre-update copy back in place of the database.

    The copy is checked first (it must be a readable database that this
    device's key opens); the current database is kept aside as another
    copy, so the step can itself be undone.
    """
    from database.db import DB_NAME
    from services.backup_service import _integrity_check, verify_database_key
    from utils.crypto import active_key_provider

    source = Path(path)
    if not (source.name.startswith(PRE_MIGRATION_PREFIX) and source.suffix == ".db"):
        raise ValueError("Bu dosya bir güncelleme öncesi kopyası değil.")
    _integrity_check(source)
    key = active_key_provider().load_key()
    if key is None:
        raise KeyUnavailableError("Şifreleme anahtarı bulunamadı.")
    verify_database_key(source, key)
    live = Path(DB_NAME)
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    staged = live.with_name(f".restore-{stamp}.db")
    with closing(sqlite3.connect(f"{source.resolve().as_uri()}?mode=ro",
                                 uri=True)) as reader:
        with closing(sqlite3.connect(staged)) as writer:
            reader.backup(writer)
    if live.exists():
        keep = live.with_name(f"{PRE_MIGRATION_PREFIX}current-{stamp}.db")
        with closing(sqlite3.connect(f"{live.resolve().as_uri()}?mode=ro",
                                     uri=True)) as reader:
            with closing(sqlite3.connect(keep)) as writer:
                reader.backup(writer)
    os.replace(staged, live)
