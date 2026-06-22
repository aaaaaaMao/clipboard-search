from PyQt5.QtCore import QThread, pyqtSignal

from src.clients.ai_translation import translate


class TranslationWorker(QThread):

    translated_sig = pyqtSignal(str)

    def __init__(self, text: str):
        super().__init__()
        self.text = text

    def run(self):
        try:
            result = translate(self.text)
            self.translated_sig.emit(result)
        except Exception as e:
            self.translated_sig.emit(f"[翻译失败] {e}")
