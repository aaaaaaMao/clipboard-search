import re
import hashlib

from PyQt5.QtWidgets import (
    QVBoxLayout,
    QLabel,
    QLineEdit,
    QDialog,
    QPushButton,
    QFormLayout,
    QFrame,
    QScrollArea,
    QWidget,
)
from PyQt5.QtCore import Qt

from src.core.services import anki_client
from src.core.constants import ANKI_DECK_NAME, ANKI_MODEL_NAME, ANKI_TAG
from src.parsers.mdict_parser import MAX_SENTENCES
from src.workers.audio_fetch import AudioFetchThread
from src.workers.audio_play import play_audio_url


class EditWindow(QDialog):

    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.WindowCloseButtonHint)
        self.setWindowTitle('编辑')
        self.resize(380, 640)

        self.audio_sources = []
        self.selected_audio_source = None

        self.input = {}
        self.fields = {
            "汉字": "VocabKanji",
            "假名": "VocabFurigana",
            "音调": "VocabPitch",
            "词性": "VocabPoS",
            "中文释义": "VocabDefCN",
            "补充信息": "VocabPlus",
        }
        for index in range(1, MAX_SENTENCES + 1):
            self.fields[f"例句{index}汉字"] = f"SentKanji{index}"
            self.fields[f"例句{index}假名"] = f"SentFurigana{index}"
            self.fields[f"例句{index}释义"] = f"SentDef{index}"
        self._field_labels = {v: k for k, v in self.fields.items()}

        form_widget = QWidget()
        self.main_layout = QFormLayout(form_widget)

        for field in self.fields:
            if field.startswith('例句') and field.endswith('汉字'):
                self._add_example_separator()

            line_edit = QLineEdit()
            self.input[field] = line_edit

            self.main_layout.addRow(field, line_edit)

        self.audio_layout = QVBoxLayout()
        self.audio_label = QLabel('音频')
        self.audio_label.mousePressEvent = lambda _: self.on_audio_label_click()
        self.main_layout.addRow(self.audio_label, self.audio_layout)

        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setWidget(form_widget)

        self.save_btn = QPushButton('保存')
        self.save_btn.clicked.connect(self.save_word)

        layout = QVBoxLayout()
        layout.addWidget(self.scroll_area)
        layout.addWidget(self.save_btn)
        self.setLayout(layout)

    def _add_example_separator(self):
        separator = QWidget()
        separator_layout = QVBoxLayout(separator)
        separator_layout.setContentsMargins(0, 10, 0, 4)

        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setFrameShadow(QFrame.Sunken)
        separator_layout.addWidget(line)

        self.main_layout.addRow(separator)

    def show_window(self, word='', field_data: dict = None):
        self.save_btn.setDisabled(True)
        self.selected_audio_source = None
        self.audio_sources = []

        self.clear_audio_layout()

        for field in self.fields:
            self.input[field].clear()

        if field_data:
            for anki_field, value in field_data.items():
                label = self._field_labels.get(anki_field)
                if label:
                    self.input[label].setText(value)
        else:
            self.input['汉字'].setText(word)

        self.setWindowFlags(Qt.WindowStaysOnTopHint)

        self.show()

        if self.input['汉字'].text() and self.input['中文释义'].text():
            self._start_audio_fetch()

    def save_word(self):
        deck_name = ANKI_DECK_NAME
        model_name = ANKI_MODEL_NAME

        fields = {}
        for field in self.fields:
            value = self.input[field].text().strip()
            if value:
                fields[self.fields[field]] = re.sub(r' ', '&nbsp', value) if ' ' in value else value

        tags = [ANKI_TAG]
        audio = None
        if self.selected_audio_source:
            audio = {
                "filename": self.selected_audio_source['name'],
                "url": self.selected_audio_source['url'],
                "fields": ["VocabAudio"]
            }

            audio['filename'] = re.sub(r' ', '-', f'{fields["VocabKanji"]}_{fields["VocabFurigana"]}━{audio['filename']}.mp3')
            audio['skipHash'] = hashlib.md5(audio['filename'].encode('utf-8')).hexdigest()

        fields['NoteID'] = hashlib.md5(f'{deck_name}:{fields["VocabKanji"]}_{fields["VocabFurigana"]}'.encode('utf-8')).hexdigest()

        if 'VocabKanji' not in fields or 'VocabFurigana' not in fields:
            return

        anki_client.add_note(deck_name, model_name, fields, tags, audio)
        self.close()

    def clear_audio_layout(self):
        if self.audio_layout is not None:
            while self.audio_layout.count():
                item = self.audio_layout.takeAt(0)
                widget = item.widget()
                if widget is not None:
                    widget.deleteLater()

    def on_audio_label_click(self):
        self._start_audio_fetch()

    def _start_audio_fetch(self):
        term = self.input['汉字'].text()
        reading = self.input['假名'].text() or term

        self.clear_audio_layout()

        self._audio_thread = AudioFetchThread(term, reading)
        self._audio_thread.result.connect(self._on_audio_ready)
        self._audio_thread.finished.connect(self._audio_thread.deleteLater)
        self._audio_thread.start()

    def _on_audio_ready(self, sources):
        self.audio_sources = sources
        self.save_btn.setDisabled(False)

        for source in sources:
            audio_label = QLabel(source['name'])
            audio_label.mousePressEvent = lambda _, s=source: self.on_play_audio(s)
            self.audio_layout.addWidget(audio_label)

        if sources:
            self.on_play_audio(sources[0])

    def on_play_audio(self, source):
        self.selected_audio_source = source
        play_audio_url(source['url'])
