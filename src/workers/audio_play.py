from PyQt5.QtCore import QThread, pyqtSignal, QUrl, QObject
from PyQt5.QtMultimedia import QMediaPlayer, QMediaContent

from src.core.services import anki_client


class _AudioFileResolveThread(QThread):
    audio_ready = pyqtSignal(str)

    def __init__(self, filename):
        super().__init__()
        self._filename = filename

    def run(self):
        path = anki_client.get_audio_file_path(self._filename)
        if path:
            self.audio_ready.emit(path)


class _AudioPlayer(QObject):
    def __init__(self):
        super().__init__()
        self._player = QMediaPlayer(self)
        self._threads = []

    def play_file(self, filename):
        thread = _AudioFileResolveThread(filename)
        thread.audio_ready.connect(self._on_ready)
        thread.finished.connect(thread.deleteLater)
        self._threads.append(thread)
        thread.start()

    def play_url(self, url):
        self._player.setMedia(QMediaContent(QUrl(url)))
        self._player.play()

    def _on_ready(self, path):
        self._player.setMedia(QMediaContent(QUrl.fromLocalFile(path)))
        self._player.play()


_player = None


def play_audio_file(filename):
    global _player
    if _player is None:
        _player = _AudioPlayer()
    _player.play_file(filename)


def play_audio_url(url):
    global _player
    if _player is None:
        _player = _AudioPlayer()
    _player.play_url(url)
