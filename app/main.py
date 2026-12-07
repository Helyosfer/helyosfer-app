"""Application entry point: safe startup first, then the window."""

from __future__ import annotations

import atexit
import os
import sys
import threading

from PySide6.QtCore import QTimer, QUrl
from PySide6.QtGui import QGuiApplication, QIcon
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle

from app.accounts import AccountsController, TransactionFormController
from app.assets import AssetsController
from app.payments import DebtsController, RecurringController
from app.insight import HistoryController, InsightsController, ScenarioController
from app.monthly import BudgetController, CalendarController
from app.calculators import CalculatorController, LoanController
from app.planning import CategoriesController, SavingsController
from app.search import SearchController
from app.settings import SettingsController
from app.language import Translator, say
from app.controllers import (
    AppController, AuthController, DashboardController, Dispatcher,
)
from utils.app_paths import data_dir, resource_dir
from utils.logging_config import get_logger

QML_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "qml")


def _acquire_instance_lock():
    from utils.single_instance import (
        AlreadyRunningError, InstanceLockUnavailableError,
        SingleInstanceLock, notify_already_running,
    )

    lock = SingleInstanceLock(os.path.join(data_dir(), "helyosfer.instance.lock"))
    try:
        lock.acquire()
    except AlreadyRunningError as exc:
        # Nothing of the profile has been read yet, so the notice is in the
        # computer's own language.
        from app import language

        language.set_language(language.system_language())
        notify_already_running(say("Helyosfer is already open for this user."))
        raise SystemExit(2) from exc
    except InstanceLockUnavailableError as exc:
        from app import language

        language.set_language(language.system_language())
        notify_already_running(say(
            "Helyosfer could not use its data folder. Check that the disk is "
            "not full and that the folder can be written to."
        ))
        raise SystemExit(3) from exc
    atexit.register(lock.release)
    return lock


def _warm_crypto_key() -> None:
    def warm():
        from utils.crypto import _get_aead_key
        from utils.errors import HelyosferError
        from utils.logging_config import get_logger

        try:
            _get_aead_key()
        except (HelyosferError, OSError):
            get_logger().exception("Şifreleme anahtarı arka planda ısıtılamadı")

    threading.Thread(target=warm, name="helyosfer-key-warmup", daemon=True).start()


def prepare_profile(config_path: str):
    """Recovery, then the key, then the database -- in that order.

    Returns `None` when the profile is ready, or `(title, message)` built only
    from fixed user-facing text when startup must stop.
    """
    from database.db import migrate_legacy_database_location
    from services.startup_recovery import (
        RECOVERY_FAILURE_TITLE, USER_MESSAGE, StartupRecoveryError,
        run_startup_recovery,
    )
    from utils.logging_config import get_logger

    try:
        run_startup_recovery(config_path=config_path)
    except StartupRecoveryError as exc:
        get_logger().critical("Açılış kurtarması başarısız: %s", exc.outcome)
        return RECOVERY_FAILURE_TITLE, USER_MESSAGE

    migrate_legacy_database_location()
    _snapshot_before_upgrade()
    if _is_sealed(config_path):
        # The data key is sealed with the app password: the database is
        # opened and checked right after sign-in (`open_database`).
        return None
    _warm_crypto_key()
    return open_database()


def _is_sealed(config_path: str) -> bool:
    from utils.config_store import ConfigStore
    from utils.key_seal import SEAL_FIELD

    try:
        return bool(ConfigStore(config_path).get("security").get(SEAL_FIELD))
    except (OSError, ValueError):
        return False


def open_database():
    """Opens and checks the database; None, or (title, message) to stop."""
    from database.init_db import (
        DATA_INTEGRITY_MESSAGE, SCHEMA_TOO_NEW_MESSAGE, initialize_database,
    )
    from services.startup_recovery import DATA_INTEGRITY_TITLE, SCHEMA_TOO_NEW_TITLE
    from utils.errors import FinancialDataIntegrityError, SchemaTooNewError
    from utils.logging_config import get_logger

    try:
        initialize_database()
    except SchemaTooNewError as exc:
        get_logger().critical(
            "Veritabanı şeması bu yapıdan yeni: bulunan=%s desteklenen=%s",
            exc.found, exc.supported,
        )
        return SCHEMA_TOO_NEW_TITLE, SCHEMA_TOO_NEW_MESSAGE
    except FinancialDataIntegrityError as exc:
        get_logger().critical(
            "Veritabanı bütünlük kapısı açılışı durdurdu: "
            "table=%s id=%s field=%s reason=%s",
            exc.table, exc.record_id, exc.field, exc.reason,
        )
        return DATA_INTEGRITY_TITLE, DATA_INTEGRITY_MESSAGE
    _migrate_legacy_encryption()
    return None


def _snapshot_before_upgrade() -> None:
    """A copy of the database before this build upgrades its schema."""
    import sqlite3

    from database.db import DB_NAME
    from database.init_db import SCHEMA_VERSION
    from services.auto_backup_service import snapshot_before_upgrade
    from utils.logging_config import get_logger

    try:
        snapshot_before_upgrade(DB_NAME, SCHEMA_VERSION)
    except (OSError, sqlite3.Error):
        # The upgrade itself is transactional; the copy is an extra.
        get_logger().exception("Yükseltme öncesi kopya alınamadı")


def _migrate_legacy_encryption() -> None:
    from services.crypto_migration_service import (
        migrate_legacy_encryption_at_startup,
    )
    from utils.errors import HelyosferError
    from utils.logging_config import get_logger

    import sqlite3

    try:
        result = migrate_legacy_encryption_at_startup()
    except (HelyosferError, OSError, sqlite3.Error):
        # The records stay in their old, still readable format.
        get_logger().exception("Eski şifreli kayıtlar taşınamadı")
        return
    if not result.get("already_current"):
        get_logger().info(
            "Eski şifreli %s alan AEAD'e taşındı.", result["migrated_fields"])


def build(app: QGuiApplication):
    """Wires services, controllers and the QML engine. Returns the engine."""
    from services.auth_service import AuthService
    from services.background_task_manager import BackgroundTaskManager
    from utils.config_store import ConfigStore, default_config_path
    from utils.ui_dispatch import set_main_thread_scheduler

    config_path = default_config_path()
    failure = prepare_profile(config_path)

    dispatcher = Dispatcher(app)
    set_main_thread_scheduler(dispatcher.post)
    tasks = BackgroundTaskManager(schedule=dispatcher.post)
    app.aboutToQuit.connect(lambda: tasks.shutdown(wait=False))

    store = None if failure else ConfigStore(config_path)
    controller = AppController(store, app)
    # QML's qsTr() asks this for its text, in the language the controller set.
    translator = Translator(app)
    app.installTranslator(translator)
    engine = QQmlApplicationEngine(app)
    context = engine.rootContext()
    context.setContextProperty("app", controller)

    if failure:
        auth = dashboard = accounts = transactions = debts = recurring = None
        settings = assets = savings = loan = budget = calendar = None
        insights = scenario = history = calc = search = categories = None
        preferences = tx_list = notices = None
    else:
        from app.preferences import PreferencesController

        preferences = PreferencesController(store, app)
        # A new number format rebuilds the screens, as a new language does.
        preferences.formatChanged.connect(controller.languageChanged)
        auth_service = AuthService(store)
        if auth_service.sealed:
            auth_service.after_unlock = open_database
        auth = AuthController(controller, auth_service, tasks, app)
        dashboard = DashboardController(tasks, app)
        accounts = AccountsController(tasks, app)
        transactions = TransactionFormController(tasks, app)
        debts = DebtsController(tasks, app)
        recurring = RecurringController(tasks, app)
        assets = AssetsController(tasks, app)
        savings = SavingsController(tasks, app)
        loan = LoanController(tasks, app)
        calc = CalculatorController(tasks, app)
        search = SearchController(tasks, app)
        categories = CategoriesController(tasks, app)
        categories.dataChanged.connect(transactions.categoriesEdited)
        budget = BudgetController(tasks, app)
        calendar = CalendarController(tasks, app)
        insights = InsightsController(tasks, app)
        scenario = ScenarioController(tasks, app)
        history = HistoryController(tasks, app)
        from app.transactions import TransactionListController

        tx_list = TransactionListController(tasks, app)
        from app.notify import NotificationController
        from services import auth_service as auth_screens

        notices = NotificationController(
            tasks, lambda: controller.screen == auth_screens.HOME, app)

        # A write anywhere refreshes every view that shows money.
        views = (dashboard, accounts, debts, recurring, assets, savings, budget,
                 calendar, insights, tx_list)
        for writer in (accounts, transactions, debts, recurring, assets, savings,
                       loan, insights, calc, categories):
            for view in views:
                if view is not writer:
                    writer.dataChanged.connect(view.refresh)
            # Anything written may be worth a notification.
            writer.dataChanged.connect(notices.soon)

        def refresh_all(_changed=None):
            for view in views:
                view.refresh()

        def settle_due_items():
            from services.scheduled_service import process_due_items

            tasks.submit(
                "due-items", lambda _cancel: process_due_items(),
                on_success=lambda changed: (refresh_all(), notices.soon())
                if changed else notices.soon(),
                on_error=lambda error: get_logger().exception(
                    "Vadesi gelen kayıtlar işlenemedi.",
                    exc_info=(type(error), error, error.__traceback__),
                ),
            )

        auth.signedIn.connect(refresh_all)
        auth.signedIn.connect(settle_due_items)
        auth.signedIn.connect(notices.soon)
        controller.dayChanged.connect(notices.soon)

        # Left open over midnight, the day's dues are settled when it comes.
        # Locked, they wait for the sign-in, which settles them anyway.
        def new_day():
            from services import auth_service as screens

            if controller.screen == screens.HOME:
                refresh_all()
                settle_due_items()

        controller.dayChanged.connect(new_day)
        # An automatic payment set up for today is taken now, not tomorrow.
        recurring.saved.connect(settle_due_items)
        debts.saved.connect(settle_due_items)
        controller.checkDay()
        day_watch = QTimer(app)
        day_watch.setInterval(60_000)
        day_watch.timeout.connect(controller.checkDay)
        day_watch.start()

        settings = SettingsController(auth_service, store, tasks, app)
        settings.preferences = preferences

        def scheduled_backup():
            from services.auto_backup_service import run_if_due

            tasks.submit(
                "scheduled-backup", lambda _cancel: run_if_due(store),
                on_success=lambda path: (
                    settings.refreshCopies(), preferences.changed.emit()
                ) if path else None,
                on_error=lambda error: get_logger().exception(
                    "Zamanlanmış yedek alınamadı.",
                    exc_info=(type(error), error, error.__traceback__),
                ),
            )

        auth.signedIn.connect(scheduled_backup)
        controller.dayChanged.connect(scheduled_backup)
        settings.dataChanged.connect(refresh_all)
        settings.passwordChanged.connect(auth.logout)
        settings.wiped.connect(auth.start)
        settings.wiped.connect(refresh_all)
        settings.restored.connect(lambda: controller.halt(
            say("Backup restored"),
            say("Your records, encryption key and settings were replaced with the "
                "ones in the backup."),
            say("Close Helyosfer and open it again to continue."),
        ))
        # Text the controllers hold was built in the old language.
        controller.languageChanged.connect(refresh_all)
    from app.recovery import RecoveryController

    recovery = RecoveryController(app)
    recovery.store = store
    recovery.imported.connect(lambda: controller.halt(
        say("Recovery key accepted"),
        say("This device can open your records again."),
        say("Close Helyosfer and open it again to continue."),
    ))
    context.setContextProperty("recovery", recovery)
    context.setContextProperty("prefs", preferences)
    context.setContextProperty("auth", auth)
    context.setContextProperty("dashboard", dashboard)
    context.setContextProperty("accounts", accounts)
    context.setContextProperty("transactions", transactions)
    context.setContextProperty("debts", debts)
    context.setContextProperty("recurring", recurring)
    context.setContextProperty("settings", settings)
    context.setContextProperty("assets", assets)
    context.setContextProperty("savings", savings)
    context.setContextProperty("loan", loan)
    context.setContextProperty("calc", calc)
    context.setContextProperty("search", search)
    context.setContextProperty("categories", categories)
    context.setContextProperty("budget", budget)
    context.setContextProperty("calendar", calendar)
    context.setContextProperty("insights", insights)
    context.setContextProperty("scenario", scenario)
    context.setContextProperty("history", history)
    context.setContextProperty("txList", tx_list)
    context.setContextProperty("notices", notices)

    engine.load(QUrl.fromLocalFile(os.path.join(QML_DIR, "Main.qml")))
    if not engine.rootObjects():
        raise RuntimeError("The interface could not be loaded.")

    if failure:
        controller.fail(*failure)
    else:
        from app.idle import IdleLock
        from services import auth_service as screens

        # Kept on the controller so it lives as long as the application.
        controller.idle_lock = IdleLock(
            app, lambda: controller.screen == screens.HOME, auth.logout, parent=app)
        controller.idle_lock.watch_window(engine.rootObjects()[0])
        notices.attach_tray(app, engine.rootObjects()[0], auth.logout)
        auth.start()
    return engine


def run() -> int:
    _acquire_instance_lock()
    os.chdir(resource_dir())
    QQuickStyle.setStyle("Basic")
    # The widgets application: the tray icon and Windows notifications need it.
    from PySide6.QtWidgets import QApplication

    app = QApplication(sys.argv)
    # Closing the window is decided in Main.qml (quit, or hide to the tray).
    app.setQuitOnLastWindowClosed(False)
    app.setApplicationName("Helyosfer")
    app.setWindowIcon(QIcon(os.path.join(resource_dir(), "assets", "icon.png")))
    engine = build(app)  # noqa: F841 -- keeps the engine alive for the event loop
    notices = engine.rootContext().contextProperty("notices")
    if "--minimized" in sys.argv and notices is not None and notices.trayAvailable:
        # Started with Windows: wait in the tray until asked for.
        engine.rootObjects()[0].hide()
    return app.exec()
