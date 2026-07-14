from PyQt5.QtWidgets import (
    QVBoxLayout,
    QWidget,
    QTextEdit,
)

from src.workers.translation import TranslationWorker


class Translation(QWidget):

    def __init__(self):
        super().__init__()
        self.last_text = ''
        self._thread = None

        vbox = QVBoxLayout()
        vbox.setContentsMargins(0, 0, 0, 0)

        self.content = QTextEdit()
        self.content.setStyleSheet('border: 1px solid #888;')
        vbox.addWidget(self.content)

        self.setLayout(vbox)

    def translate(self, text=''):
        if text == self.last_text:
            return

        self.content.setText('翻译中...')

        if self._thread is not None and self._thread.isRunning():
            self._thread.quit()
            self._thread.wait(1000)

        self._thread = TranslationWorker(text)
        self._thread.translated_sig.connect(
            lambda x: self._set_content(text, x)
        )
        self._thread.start()

    def _set_content(self, text, result):
        self.last_text = text
        self.content.setMarkdown(result)
