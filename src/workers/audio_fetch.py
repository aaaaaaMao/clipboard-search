from PyQt5.QtCore import QThread, pyqtSignal

from src.core.services import anki_client


class AudioFetchThread(QThread):
    result = pyqtSignal(list)

    def __init__(self, term, reading):
        super().__init__()
        self._term = term
        self._reading = reading

    def run(self):
        sources = anki_client.list_audio_sources(self._term, self._reading)
        self.result.emit(sources)
