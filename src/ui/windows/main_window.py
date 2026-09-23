import sys
import traceback
import logging

from PyQt5.QtWidgets import (
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QSystemTrayIcon,
    QLineEdit,
    QStackedWidget,
    QApplication,
)
from PyQt5.QtCore import QSize, Qt, QObject, QThread, QEvent, QPoint, QTimer, pyqtSignal
from PyQt5.QtGui import QIcon, QCursor

from src.core.services import config_manager, ctx, anki_client
from src.ui.widgets.floating_icon import FloatingIcon
from src.ui.dialogs.edit_window import EditWindow
from src.ui.widgets.translation import Translation
from src.ui.tray_icon import TrayIcon
from src.ui.widgets.word_list import WordList
from src.ui.widgets.token_list import TokenList
from src.workers.mouse_monitor import MouseMonitorWorker


class MainWindow(QMainWindow):

    _error_occurred_sig = pyqtSignal()

    def __init__(self):
        QMainWindow.__init__(self)

        self.installEventFilter(self)

        self.position = QPoint(10, 10)

        self.floating_icon = FloatingIcon()
        self.floating_icon.action_signal.connect(self.action_handler)

        self.edit_window = EditWindow()

        self.init_ui()

        QTimer.singleShot(100, self.check_anki_connection)
        self._error_occurred_sig.connect(lambda: self.error_label.setText('运行异常'))

        self.thread = QThread()
        self.worker = MouseMonitorWorker()
        self.worker.moveToThread(self.thread)
        self.thread.started.connect(self.worker.run)
        self.worker.show_icon_window_sig.connect(self.show_floating_icon)
        self.worker.show_search_window_sig.connect(self.show_window)

        self.thread.finished.connect(self.thread.deleteLater)
        self.thread.start()

        self.tray_icon.activated.connect(self.on_tray_icon_activated)

        self.copy_text = ''
        self.current_token = ''

        self.old_hook = sys.excepthook
        sys.excepthook = self.catch_exceptions

    def init_ui(self):

        self.main_icon = QIcon(config_manager.get_icon_path('icon'))

        minimum_size = config_manager.get('main_window')
        self.setMinimumSize(QSize(minimum_size['width'], minimum_size['height']))
        self.setWindowTitle("Clipboard search")
        self.setWindowFlags(Qt.WindowStaysOnTopHint)
        self.setWindowIcon(self.main_icon)

        vbox = QVBoxLayout()

        hbox = QHBoxLayout()
        search_label = QLabel()
        search_label.setText('search: ')
        self.search_input = QLineEdit()
        self.search_input.returnPressed.connect(
            lambda: self.search(self.search_input.text())
        )

        hbox.addWidget(search_label)
        hbox.addWidget(self.search_input)
        vbox.addLayout(hbox)

        source_hbox = QHBoxLayout()
        source_hbox.addStretch(1)

        self.content_switch_label = QLabel('翻译')
        self.content_switch_label.mousePressEvent = lambda _: self.on_switch_content()
        source_hbox.addWidget(self.content_switch_label)

        if config_manager.hujiang_enabled():
            hujiang_label = QLabel('hujiang')
            hujiang_label.mousePressEvent = lambda _: self.word_list.search_words([self.current_token], sources=['hujiang'])
            source_hbox.addWidget(hujiang_label)

        new_label = QLabel('编辑')
        new_label.mousePressEvent = lambda _: self.show_edit_window()
        source_hbox.addWidget(new_label)

        vbox.addLayout(source_hbox)

        self.token_list = TokenList()
        self.token_list.itemDoubleClicked.connect(
            lambda item: self.select_token(item.text())
        )
        vbox.addWidget(self.token_list)

        self.stack_widget = QStackedWidget()
        self.word_list = WordList()
        self.word_list.create_card_from_dict.connect(self.show_edit_window_from_dict)
        self.translation = Translation()
        self.stack_widget.addWidget(self.word_list)
        self.stack_widget.addWidget(self.translation)
        self.stack_widget.setContentsMargins(0, 0, 0, 0)
        vbox.addWidget(self.stack_widget)

        status_hbox = QHBoxLayout()

        self.error_label = QLabel()
        self.error_label.setStyleSheet('color: red;')
        status_hbox.addWidget(self.error_label)

        status_hbox.addStretch(1)

        self.anki_status_label = QLabel()
        status_hbox.addWidget(self.anki_status_label)

        vbox.addLayout(status_hbox)

        main_widget = QWidget()
        main_widget.setLayout(vbox)
        self.setCentralWidget(main_widget)

        self.tray_icon = TrayIcon(self.main_icon)
        self.tray_icon.show()

        self.setWindowFlags(Qt.WindowStaysOnTopHint)
        self.showNormal()

    def action_handler(self, action: str):
        self.current_token = ''

        if action == 'search':
            self.search(self.copy_text)
        elif action == 'translate':
            self.show_window(1)
            self.on_translate()

    def search(self, text=''):
        self.current_token = ''
        self.error_label.clear()
        if text:
            if config_manager.in_debug():
                logging.info(f'Search: {text}')

            self.show_window()
            self.search_input.clear()
            self.token_list.clear()

            tokens = self.token_list.tokenizer(text)
            if tokens:
                self.current_token = tokens[0]
                self.word_list.search_words(tokens[0:1])
            else:
                self.word_list.show_words([])

    def check_anki_connection(self):
        self.anki_status_label.setText('anki ⬤')
        if anki_client.check_connection():
            self.anki_status_label.setStyleSheet('color: green;')
        else:
            self.anki_status_label.setStyleSheet('color: red;')

    def show_window(self, stack_index=0):

        if (self.isMinimized() or not self.isVisible()) and self.copy_text:
            ctx.copy_clipboard_disabled = True

            self.position = self.position + QPoint(20, -100)
            self.move(self.position)

            self.setWindowFlags(Qt.WindowStaysOnTopHint)
            if self.floating_icon.isVisible():
                self.floating_icon.close()

            content_switch_label = '翻译' if stack_index == 0 else '词典'
            self.content_switch_label.setText(content_switch_label)
            self.stack_widget.setCurrentIndex(stack_index)

            self.showNormal()

    def show_floating_icon(self, selectedText):
        self.position = QCursor().pos() + QPoint(20, -20)

        if self.isVisible():
            self.hide()

        self.copy_text = selectedText
        self.floating_icon.show(self.position)

    def select_token(self, token: str):
        self.word_list.search_words([token])
        
        self.copy_text = token
        self.current_token = token

    def on_tray_icon_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.setWindowFlags(Qt.WindowStaysOnTopHint)
            self.showNormal()

    def eventFilter(self, source: 'QObject', event: 'QEvent') -> bool:
        if source == self:
            if event.type() == QEvent.WindowDeactivate:
                if not self.edit_window.isVisible():
                    ctx.copy_clipboard_disabled = False

                    self.hide()
            if event.type() == QEvent.WindowActivate:
                pass

        return super().eventFilter(source, event)

    def moveEvent(self, event):
        super().moveEvent(event)
        self.position = self.pos()

    def catch_exceptions(self, err_type, err_value, err_traceback):
        traceback_format = traceback.format_exception(
            err_type,
            err_value,
            err_traceback
        )
        logging.error("".join(traceback_format))
        self._error_occurred_sig.emit()
        self.old_hook(err_type, err_value, err_traceback)

    def _position_edit_window(self):
        screen_right = QApplication.desktop().availableGeometry().right()
        win_right = self.position.x() + self.width()
        edit_w = self.edit_window.width()

        if win_right + edit_w <= screen_right:
            x = win_right
        else:
            x = self.position.x() - edit_w

        self.edit_window.move(x, self.position.y())

    def show_edit_window(self):
        self._position_edit_window()
        self.edit_window.show_window(self.current_token)

    def show_edit_window_from_dict(self, data: dict):
        self._position_edit_window()
        self.edit_window.show_window(field_data=data)

    def on_translate(self):
        if not self.copy_text:
            return

        self.stack_widget.setCurrentIndex(1)
        self.translation.translate(self.copy_text)

    def on_switch_content(self):
        if self.stack_widget.currentIndex() == 0:
            self.content_switch_label.setText('词典')
            self.stack_widget.setCurrentIndex(1)
            self.on_translate()
        else:
            self.content_switch_label.setText('翻译')
            self.stack_widget.setCurrentIndex(0)
