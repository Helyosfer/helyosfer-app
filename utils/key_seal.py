"""Optional: the records can only be opened with the app password.

By default the data key is kept by Windows (DPAPI) and the app password only
locks the window. With "Encrypt with my password" turned on
(Settings > Security), the key store holds a *device key* instead, and the
data key is kept in the settings file sealed under a key derived from both:

    KEK  = HKDF-SHA256(device key || Argon2id(password, salt))
    seal = AES-256-GCM(KEK, data key)

Neither the settings file alone, nor the device key alone, nor the password
alone opens the records; someone signed in to the Windows account who edits
the settings file to drop the password gets nothing readable. The cost is
real: forgetting the password loses the records, unless a backup or a
recovery key was saved. The interface says so before turning it on.

The record also carries the fingerprints of the device key and the data key
(SHA-256 of random 32-byte keys, which reveal nothing). They let a crash in
the middle of turning the mode on or off be recognised at the next sign-in:
if the key store still holds the *data* key, the seal is stale and is
dropped, and the profile simply opens unsealed.
"""

from __future__ import annotations

import base64
import hashlib
import os
import threading

from utils.errors import KeyUnavailableError

SEAL_FIELD = "key_seal"
_VERSION = 1
_ARGON_TIME, _ARGON_MEMORY, _ARGON_LANES = 3, 64 * 1024, 4

_lock = threading.Lock()
_sealed = False
_unlocked: bytes | None = None
_facade = None


def set_facade(provider) -> None:
    """The SealedKeyProvider the application uses while sealed."""
    global _facade
    _facade = provider


def facade():
    return _facade


def _b64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def _unb64(text: str) -> bytes:
    return base64.b64decode(text, validate=True)


def fingerprint(key: bytes) -> str:
    return hashlib.sha256(key).hexdigest()


def _kek(device_key: bytes, password: str, salt: bytes) -> bytes:
    from argon2.low_level import Type, hash_secret_raw
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.kdf.hkdf import HKDF

    stretched = hash_secret_raw(
        password.encode("utf-8"), salt, time_cost=_ARGON_TIME,
        memory_cost=_ARGON_MEMORY, parallelism=_ARGON_LANES, hash_len=32,
        type=Type.ID,
    )
    return HKDF(
        algorithm=hashes.SHA256(), length=32, salt=salt,
        info=b"helyosfer-key-seal-v1",
    ).derive(device_key + stretched)


def make_seal(data_key: bytes, device_key: bytes, password: str) -> dict:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

    salt = os.urandom(16)
    nonce = os.urandom(12)
    kek = _kek(device_key, password, salt)
    sealed = AESGCM(kek).encrypt(nonce, data_key, b"helyosfer-data-key")
    return {
        "version": _VERSION,
        "salt": _b64(salt),
        "nonce": _b64(nonce),
        "sealed": _b64(sealed),
        "device_fp": fingerprint(device_key),
        "data_fp": fingerprint(data_key),
    }


def open_seal(seal: dict, device_key: bytes, password: str) -> bytes:
    from cryptography.exceptions import InvalidTag
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

    try:
        salt = _unb64(seal["salt"])
        nonce = _unb64(seal["nonce"])
        sealed = _unb64(seal["sealed"])
    except (KeyError, TypeError, ValueError) as exc:
        raise KeyUnavailableError("Anahtar mührü bozuk.") from exc
    try:
        data_key = AESGCM(_kek(device_key, password, salt)).decrypt(
            nonce, sealed, b"helyosfer-data-key")
    except InvalidTag as exc:
        raise KeyUnavailableError("Anahtar mührü açılamadı.") from exc
    if fingerprint(data_key) != seal.get("data_fp"):
        raise KeyUnavailableError("Anahtar mührü doğrulanamadı.")
    return data_key


# -- process state ---------------------------------------------------------------
def set_sealed(sealed: bool) -> None:
    """Whether this profile is sealed (read from the settings at start)."""
    global _sealed, _unlocked
    with _lock:
        _sealed = bool(sealed)
        if not _sealed:
            _unlocked = None
    _clear_cache()


def is_sealed() -> bool:
    with _lock:
        return _sealed


def unlock(data_key: bytes) -> None:
    global _unlocked
    with _lock:
        _unlocked = bytes(data_key)
    _clear_cache()


def lock() -> None:
    """Forgets the data key; nothing can be decrypted until the next sign-in."""
    global _unlocked
    with _lock:
        _unlocked = None
    _clear_cache()


def unlocked_key() -> bytes:
    with _lock:
        if _unlocked is None:
            raise KeyUnavailableError("Kayıtlar kilitli; önce giriş yapın.")
        return _unlocked


def _clear_cache() -> None:
    try:
        from utils.crypto import _get_aead_key

        _get_aead_key.cache_clear()
    except (ImportError, AttributeError):
        pass


class SealedKeyProvider:
    """The key store as the rest of the application sees it when sealed.

    `load_key` gives the data key (once unlocked); changing the key re-seals
    the new one into the settings file with the same device key and the
    password of this session. The device key itself never changes here.
    """

    def __init__(self, inner, store):
        self.inner = inner
        self.store = store
        self.status = getattr(inner, "status", None)
        self._password = None

    def remember_password(self, password: str) -> None:
        """Kept only while signed in, to re-seal a key a restore brings in."""
        self._password = password

    def forget_password(self) -> None:
        self._password = None

    def load_key(self):
        return unlocked_key()

    def get_or_create_key(self):
        return unlocked_key()

    def _reseal(self, key: bytes) -> None:
        if self._password is None:
            raise KeyUnavailableError("Kayıtlar kilitli; önce giriş yapın.")
        device_key = self.inner.load_key()
        if device_key is None:
            raise KeyUnavailableError("Cihaz anahtarı bulunamadı.")
        security = self.store.get("security")
        security[SEAL_FIELD] = make_seal(key, device_key, self._password)
        self.store.put("security", **security)
        unlock(key)

    def store_key(self, key: bytes) -> None:
        self._reseal(key)

    def replace_key(self, key: bytes, *, expected_current: bytes) -> None:
        if unlocked_key() != expected_current:
            raise KeyUnavailableError("Anahtar değişti; işlem iptal edildi.")
        self._reseal(key)

    def delete_key(self, *, expected_current: bytes) -> None:
        raise KeyUnavailableError("Mühürlü anahtar silinemez.")
