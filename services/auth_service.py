"""Local sign-in: first-time setup, login, forced renewal and password change.

The interface only shows what this service returns. Every decision -- is there
a usable credential, is the account throttled, does the password still meet
the policy -- is made here so it can be tested without a window.

The credential lives in the settings store under "security"; the failed
attempt counter under "security_throttle".
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass

from security.security_service import LoginThrottle, PasswordPolicy, SecurityService
from ui.i18n import tr, trf
from utils.logging_config import get_logger

SETUP = "setup"
LOGIN = "login"
RENEWAL = "renewal"
ACCOUNT_SETUP = "account_setup"
HOME = "home"
FAILURE = "failure"
SEALED_KEY_MISMATCH = (
    "Bu cihaz şifrenizle korunan kayıtları açamıyor. Windows yeniden "
    "kurulduysa ya da başka bir bilgisayardaysanız kurtarma anahtarınızı "
    "veya bir yedeği kullanın."
)


@dataclass(frozen=True)
class AuthResult:
    ok: bool
    screen: str
    message: str = ""


class AuthService:
    def __init__(self, store, *, now=None):
        self._store = store
        self._now = now
        self.renewal_required = False
        # Startup work that needs the data key; run after a sealed sign-in.
        # Returns None, or (title, message) when the profile cannot open.
        self.after_unlock = None
        self.failure = None
        self._apply_seal_state()

    # -- the optional password seal ----------------------------------------------
    def _seal(self):
        from utils.key_seal import SEAL_FIELD

        try:
            return self._store.get("security").get(SEAL_FIELD)
        except (OSError, ValueError):
            return None

    def _apply_seal_state(self) -> None:
        from utils import key_seal
        from utils.crypto import _get_key_provider

        sealed = bool(self._seal())
        key_seal.set_sealed(sealed)
        if sealed and key_seal.facade() is None:
            key_seal.set_facade(key_seal.SealedKeyProvider(_get_key_provider(), self._store))

    @property
    def sealed(self) -> bool:
        return bool(self._seal())

    def _drop_seal(self) -> None:
        from utils import key_seal

        security = self._store.get("security")
        security.pop(key_seal.SEAL_FIELD, None)
        self._store.put("security", **security)
        key_seal.set_sealed(False)
        key_seal.set_facade(None)

    def _open(self, password: str) -> bool:
        """Opens the seal with the password just verified. False when the
        device key no longer matches (Windows reinstalled, another computer)."""
        from utils import key_seal
        from utils.crypto import _get_key_provider

        seal = self._seal()
        if not seal:
            return True
        device_key = _get_key_provider().load_key()
        if device_key is None:
            return False
        fingerprint = key_seal.fingerprint(device_key)
        if fingerprint == seal.get("data_fp"):
            # Turning the seal on or off was cut short: the key store still
            # holds the data key itself, so the profile opens unsealed.
            self._drop_seal()
            return True
        if fingerprint != seal.get("device_fp"):
            return False
        try:
            data_key = key_seal.open_seal(seal, device_key, password)
        except key_seal.KeyUnavailableError:
            return False
        self._apply_seal_state()
        key_seal.unlock(data_key)
        key_seal.facade().remember_password(password)
        return True

    def lock(self) -> None:
        """Forgets the data key when the app locks (sealed profiles only)."""
        from utils import key_seal

        if key_seal.is_sealed():
            key_seal.lock()
            if key_seal.facade() is not None:
                key_seal.facade().forget_password()

    def _reseal(self, password: str) -> None:
        """Seals the open data key under a new password."""
        from utils import key_seal

        if not key_seal.is_sealed():
            return
        key_seal.facade().remember_password(password)
        key_seal.facade().store_key(key_seal.unlocked_key())

    def enable_seal(self, password: str) -> AuthResult:
        import os

        from utils import key_seal
        from utils.crypto import _get_key_provider

        if self.sealed:
            return AuthResult(True, HOME)
        if not self._password_matches(password):
            self._record_failure()
            return AuthResult(False, HOME, tr("Hatalı Şifre!"))
        inner = _get_key_provider()
        data_key = inner.get_or_create_key()
        device_key = os.urandom(32)
        # The seal is written before the key store changes: a crash in
        # between leaves the data key in the store, which `_open` treats as
        # "not sealed after all".
        security = self._store.get("security")
        security[key_seal.SEAL_FIELD] = key_seal.make_seal(data_key, device_key, password)
        self._store.put("security", **security)
        inner.replace_key(device_key, expected_current=data_key)
        self._apply_seal_state()
        key_seal.unlock(data_key)
        key_seal.facade().remember_password(password)
        return AuthResult(True, HOME, tr("Kayıtlarınız artık şifrenizle de korunuyor."))

    def disable_seal(self, password: str) -> AuthResult:
        from utils import key_seal
        from utils.crypto import _get_key_provider

        if not self.sealed:
            return AuthResult(True, HOME)
        if not self._password_matches(password):
            self._record_failure()
            return AuthResult(False, HOME, tr("Hatalı Şifre!"))
        inner = _get_key_provider()
        data_key = key_seal.unlocked_key()
        device_key = inner.load_key()
        inner.replace_key(data_key, expected_current=device_key)
        self._drop_seal()
        return AuthResult(True, HOME, tr("Şifreyle koruma kapatıldı."))

    def _password_matches(self, password: str) -> bool:
        security = self._store.get("security")
        return bool(security.get("pin_hash")) and SecurityService.verify_password(
            password, security.get("salt"), security["pin_hash"])

    # -- state ---------------------------------------------------------------
    def credential_exists(self) -> bool:
        """Is there a usable password record? An unreadable one counts as none."""
        try:
            security = self._store.get("security")
        except (OSError, ValueError):
            get_logger().exception("Güvenlik kaydı okunamadı; kurulum ekranına düşülüyor")
            return False
        return bool(
            security.get("is_set") is True
            and security.get("pin_hash")
            and security.get("salt")
        )

    def start_screen(self) -> str:
        return LOGIN if self.credential_exists() else SETUP

    def screen_after_auth(self) -> str:
        from services.account_service import AccountService

        try:
            if not AccountService.has_any_account():
                return ACCOUNT_SETUP
        except (sqlite3.Error, OSError):
            get_logger().exception("Hesap kontrolü yapılamadı")
        return HOME

    # -- throttle ------------------------------------------------------------
    def _throttle_state(self) -> dict:
        return self._store.get("security_throttle")

    def seconds_locked(self) -> int:
        remaining = LoginThrottle.seconds_remaining(self._throttle_state(), self._now)
        return int(remaining) + 1 if remaining > 0 else 0

    def _throttled_message(self) -> str:
        return trf(
            "Çok fazla hatalı deneme. {seconds} saniye sonra tekrar deneyin.",
            seconds=self.seconds_locked(),
        )

    def _record_failure(self) -> None:
        state = LoginThrottle.record_failure(self._throttle_state(), self._now)
        self._store.put("security_throttle", **state)

    def _record_success(self) -> None:
        self._store.put("security_throttle", **LoginThrottle.record_success())

    def _save_password(self, password: str) -> None:
        from utils.key_seal import SEAL_FIELD

        salt = SecurityService.generate_salt()
        kept = self._store.get("security").get(SEAL_FIELD)
        record = dict(
            pin_hash=SecurityService.hash_password(password, salt),
            salt=salt,
            is_set=True,
        )
        if kept:
            record[SEAL_FIELD] = kept
        self._store.put("security", **record)
        # A sealed data key follows the password it is sealed with.
        self._reseal(password)

    # -- flows ---------------------------------------------------------------
    def setup(self, password: str, confirmation: str) -> AuthResult:
        """First-time setup, or the forced renewal that follows a weak login."""
        current = RENEWAL if self.renewal_required else SETUP
        if self.credential_exists() and not self.renewal_required:
            return AuthResult(
                False, LOGIN, tr("Şifre değiştirmek için mevcut şifrenizi girin.")
            )
        valid, policy_error = PasswordPolicy.validate(password)
        if not valid:
            return AuthResult(False, current, tr(policy_error))
        if password != confirmation:
            return AuthResult(False, current, tr("Şifreler eşleşmiyor."))

        self._save_password(password)
        if self.renewal_required:
            self.renewal_required = False
            self._record_success()
            return AuthResult(True, LOGIN)
        return AuthResult(True, self.screen_after_auth())

    def login(self, password: str) -> AuthResult:
        if not self.credential_exists():
            return AuthResult(False, SETUP)
        if self.seconds_locked():
            return AuthResult(False, LOGIN, self._throttled_message())

        security = self._store.get("security")
        if not SecurityService.verify_password(
            password, security["salt"], security["pin_hash"]
        ):
            self._record_failure()
            message = (
                self._throttled_message() if self.seconds_locked()
                else tr("Hatalı Şifre!")
            )
            return AuthResult(False, LOGIN, message)

        self._record_success()
        if not self._open(password):
            self.failure = ("Veritabanı doğrulanamadı", SEALED_KEY_MISMATCH)
            return AuthResult(False, FAILURE)
        if self.after_unlock is not None:
            failure = self.after_unlock()
            if failure is not None:
                self.failure = failure
                return AuthResult(False, FAILURE)
        if not PasswordPolicy.is_compliant(password):
            # Verified against the stored hash first, so a long-standing weak
            # password is never locked out -- it is sent to renewal instead.
            self.renewal_required = True
            return AuthResult(True, RENEWAL, tr(
                "Şifreniz güncel güvenlik politikasını karşılamıyor. "
                "Devam etmek için yeni bir şifre belirleyin."
            ))
        if SecurityService.needs_upgrade(security["pin_hash"]):
            upgraded = dict(self._store.get("security"))
            upgraded.update(pin_hash=SecurityService.hash_password(password),
                            salt=security["salt"], is_set=True)
            self._store.put("security", **upgraded)
        return AuthResult(True, self.screen_after_auth())

    def change_password(self, current: str, password: str, confirmation: str) -> AuthResult:
        if self.seconds_locked():
            return AuthResult(False, HOME, self._throttled_message())

        security = self._store.get("security")
        stored_hash = security.get("pin_hash")
        if not stored_hash or not SecurityService.verify_password(
            current, security.get("salt"), stored_hash
        ):
            self._record_failure()
            return AuthResult(False, HOME, tr("Hatalı Şifre!"))

        valid, policy_error = PasswordPolicy.validate(password)
        if not valid:
            return AuthResult(False, HOME, tr(policy_error))
        if password != confirmation:
            return AuthResult(False, HOME, tr("Şifreler eşleşmiyor."))
        if password == current:
            return AuthResult(
                False, HOME, tr("Yeni şifre mevcut şifreyle aynı olamaz.")
            )

        self._save_password(password)
        self._record_success()
        return AuthResult(True, LOGIN, tr(
            "Şifre başarıyla değiştirildi. Lütfen tekrar giriş yapın."
        ))
