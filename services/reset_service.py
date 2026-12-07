"""Erases every record and returns the profile to its first-run state."""

from __future__ import annotations

from database.db import managed_connection
from database.init_db import initialize_database

CONFIRMATION_WORD = "DELETE"


def _remove_safety_backups() -> None:
    """Deletes the copies a restore keeps of the profile it replaced.

    They hold the erased records (and the old settings); keeping them would
    make "erase everything" a promise the data folder does not keep.
    """
    from pathlib import Path

    from database.db import DB_NAME

    folder = Path(DB_NAME).parent
    try:
        candidates = list(folder.glob("pre-restore-*.helyosfer-backup"))
    except OSError:
        return
    for path in candidates:
        try:
            path.unlink()
        except OSError:
            pass


def _unseal_for_reset() -> None:
    """A sealed profile goes back to an ordinary key before it is erased:
    the password (and the seal with it) is forgotten by the reset."""
    from utils import key_seal
    from utils.crypto import _get_key_provider

    if not key_seal.is_sealed():
        return
    inner = _get_key_provider()
    inner.replace_key(key_seal.unlocked_key(), expected_current=inner.load_key())
    key_seal.set_sealed(False)
    key_seal.set_facade(None)


def reset_all_data(store) -> None:
    """Empties every table, rebuilds the defaults and forgets the password.

    Tables are emptied inside one transaction with foreign-key checks deferred
    to the commit: `sqlite_master` lists parents before children, so checking
    row by row would refuse the very first delete.

    The failed-attempt counter is removed with the credential it belonged to;
    otherwise a user who reset while locked out would set a new password and
    still be told to wait.
    """
    _unseal_for_reset()
    with managed_connection() as conn:
        cursor = conn.cursor()
        # Without secure_delete the freed pages keep their old bytes, and an
        # account name could still be read out of the file after "erase".
        cursor.execute("PRAGMA secure_delete = ON")
        cursor.execute("BEGIN")
        cursor.execute("PRAGMA defer_foreign_keys = ON")
        cursor.execute(
            "SELECT name FROM sqlite_master "
            "WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
        )
        for row in cursor.fetchall():
            safe_name = row["name"].replace('"', '""')
            cursor.execute(f'DELETE FROM "{safe_name}"')
        cursor.execute("DELETE FROM sqlite_sequence")
        conn.commit()
        cursor.execute("VACUUM")
        cursor.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    initialize_database()
    _remove_safety_backups()

    for key in ("security", "security_throttle"):
        store.delete(key)

    from services.asset_service import invalidate_asset_data_cache
    from services.dashboard_service import invalidate_dashboard_cache

    invalidate_asset_data_cache()
    invalidate_dashboard_cache()
