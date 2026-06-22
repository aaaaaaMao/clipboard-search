import sys

from src.core.logging_config import setup_logging
from src.core.config import ConfigManager
from src.core.context import Context
from src.clients.anki_connect import AnkiConnectClient
from src.models.jp_word import init_db
from src.core import services


def bootstrap():
    setup_logging()
    services.config_manager = ConfigManager()
    services.ctx = Context()
    services.anki_client = AnkiConnectClient()
    init_db()


def run():
    bootstrap()

    from PyQt5.QtWidgets import QApplication
    from src.ui.windows.main_window import MainWindow

    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    main_win = MainWindow()
    sys.exit(app.exec_())
