from PyQt5.QtCore import QThread, pyqtSignal

from src.clients.ai_translation import generate_examples


class ExampleGenerationThread(QThread):
    result = pyqtSignal(list)
    failed = pyqtSignal(str)

    def __init__(
        self,
        kanji,
        furigana='',
        pitch='',
        pos='',
        def_cn='',
        plus='',
        count=4,
    ):
        super().__init__()
        self._kanji = kanji
        self._furigana = furigana
        self._pitch = pitch
        self._pos = pos
        self._def_cn = def_cn
        self._plus = plus
        self._count = count

    def run(self):
        try:
            examples = generate_examples(
                self._kanji,
                furigana=self._furigana,
                pitch=self._pitch,
                pos=self._pos,
                def_cn=self._def_cn,
                plus=self._plus,
                count=self._count,
            )
            self.result.emit(examples)
        except Exception as e:
            self.failed.emit(str(e))
