from PyQt5.QtWidgets import (
    QListWidgetItem,
    QLabel,
    QListWidget,
)
from PyQt5.QtCore import pyqtSignal

from src.services.search_service import SearchService
from src.ui.widgets.word_item import WordListItem
from src.workers.audio_play import play_audio_file


class WordList(QListWidget):

    _search_succeed_signal = pyqtSignal(list)
    create_card_from_dict = pyqtSignal(dict)

    def __init__(self):
        super().__init__()

        self._search_succeed_signal.connect(self.show_words)
        self._search_service = SearchService(self._search_succeed_signal)

        self.init_ui()

    def init_ui(self):
        self.addItem('Waiting ...')
        self.itemDoubleClicked.connect(self.on_item_double_clicked)
        self.setResizeMode(QListWidget.Adjust)

    def search_words(self, words, sources: list[str] = ['anki', 'mdict']):
        self.clear()
        self.addItem(f'Searching {", ".join(sources)} ...')

        self._search_service.search_words(words, sources)

    def on_item_double_clicked(self, item: QListWidgetItem):
        widget = self.itemWidget(item)

    def show_words(self, words):
        self.clear()
        if len(words) > 0:
            for word in words:
                self.add_word(word)
            self._auto_play(words)
        else:
            self.addItem('Not Found.')

    def _auto_play(self, words):
        for word in words:
            if word.source != 'anki':
                continue

            audio = (word.raw_data or {}).get('audio')
            if not audio:
                continue

            play_audio_file(audio)
            break

    def add_word(self, word):
        item = QListWidgetItem(self)
        wordItem = WordListItem(word)

        if word.source == 'mdict':
            wordItem.create_card_requested.connect(self.create_card_from_dict.emit)

        size = wordItem.sizeHint()
        item.setSizeHint(size)

        self.addItem(item)
        self.setItemWidget(item, wordItem)
