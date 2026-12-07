"""Opening the records with a saved recovery key.

Available on the screen shown when startup stops, because that is exactly
when it is needed: after Windows was reinstalled, or on a new computer, the
key that opened the records is gone and the integrity check refuses the
profile.
"""

from __future__ import annotations

from PySide6.QtCore import Property, QObject, Signal, Slot

from app.language import say
from utils.logging_config import get_logger


class RecoveryController(QObject):
    changed = Signal()
    imported = Signal()
    saved = Signal()

    store = None  # the settings store, set by main.build when there is one

    def __init__(self, parent=None):
        super().__init__(parent)
        self._message = ""
        self._busy = False

    @Property(str, notify=changed)
    def message(self):
        return self._message

    @Property(bool, notify=changed)
    def busy(self):
        return self._busy

    @Slot()
    def clearMessage(self):
        self._message = ""
        self.changed.emit()

    @Slot(str, str)
    def importKey(self, url, passphrase):
        """Replaces this device's key with the one in the recovery file,
        after proving that it opens the records."""
        from database.db import DB_NAME
        from services.key_recovery_service import import_recovery_package
        from utils.crypto import active_key_provider
        from utils.errors import HelyosferError

        from app.settings import local_path

        from utils import key_seal
        from utils.crypto import _get_key_provider

        self._busy = True
        self.changed.emit()
        try:
            sealed = key_seal.is_sealed()
            # Sealed, the device key is what was lost: the recovered data key
            # goes into the key store itself and the seal is dropped. The
            # user can seal it again from Settings.
            provider = _get_key_provider() if sealed else active_key_provider()
            import_recovery_package(local_path(url), passphrase, provider, DB_NAME)
            if sealed and self.store is not None:
                security = self.store.get("security")
                security.pop(key_seal.SEAL_FIELD, None)
                self.store.put("security", **security)
                key_seal.set_sealed(False)
                key_seal.set_facade(None)
        except (HelyosferError, ValueError, OSError) as error:
            get_logger().warning("Kurtarma anahtarı kullanılamadı: %s",
                                 type(error).__name__)
            self._message = say(
                "This recovery key could not be used. Check its password and "
                "that it belongs to these records.")
        else:
            self._message = ""
            self.saved.emit()
            self.imported.emit()
        finally:
            self._busy = False
            self.changed.emit()
