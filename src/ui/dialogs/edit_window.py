import re
import hashlib
import logging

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
from src.workers.example_generation import ExampleGenerationThread


class EditWindow(QDialog):

    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.WindowCloseButtonHint)
        self.setWindowTitle('编辑')
        self.resize(380, 640)

        self.audio_sources = []
        self.selected_audio_source = None
        self._example_threads = []
        self._example_thread_words = {}
        self._example_running_words = set()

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

        self.input['中文释义'].editingFinished.connect(
            self._maybe_generate_examples
        )

        self.audio_layout = QVBoxLayout()
        self.audio_label = QLabel('音频')
        self.audio_label.mousePressEvent = lambda _: self.on_audio_label_click()
        self.main_layout.addRow(self.audio_label, self.audio_layout)

        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setWidget(form_widget)

        self.example_status_label = QLabel('')
        self.example_status_label.setWordWrap(True)

        self.save_btn = QPushButton('保存')
        self.save_btn.clicked.connect(self.save_word)

        layout = QVBoxLayout()
        layout.addWidget(self.scroll_area)
        layout.addWidget(self.example_status_label)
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
        self.example_status_label.clear()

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

        self._maybe_generate_examples()

    def _has_examples(self):
        return any(
            self.input[f'例句{index}汉字'].text().strip()
            for index in range(1, MAX_SENTENCES + 1)
        )

    def _maybe_generate_examples(self):
        if not self.isVisible():
            return

        word = self.input['汉字'].text().strip()
        def_cn = self.input['中文释义'].text().strip()
        if not word or not def_cn:
            return
        if self._has_examples():
            return
        if word in self._example_running_words:
            return

        thread = ExampleGenerationThread(
            word,
            furigana=self.input['假名'].text().strip(),
            pitch=self.input['音调'].text().strip(),
            pos=self.input['词性'].text().strip(),
            def_cn=def_cn,
            plus=self.input['补充信息'].text().strip(),
            count=MAX_SENTENCES,
        )
        self._example_running_words.add(word)
        self._example_threads.append(thread)
        self._example_thread_words[thread] = word

        thread.result.connect(
            lambda examples, w=word: self._on_examples_ready(w, examples)
        )
        thread.failed.connect(
            lambda message, w=word: self._on_examples_failed(w, message)
        )
        thread.finished.connect(
            lambda t=thread: self._on_example_thread_finished(t)
        )

        self.example_status_label.setText('AI 正在生成例句…')
        thread.start()

    def _on_examples_ready(self, request_word, examples):
        if self.input['汉字'].text().strip() != request_word:
            return

        if not examples:
            self.example_status_label.setText('AI 未生成例句')
            return

        filled = 0
        for index in range(1, MAX_SENTENCES + 1):
            if filled >= len(examples):
                break

            kanji_input = self.input[f'例句{index}汉字']
            if kanji_input.text().strip():
                continue

            example = examples[filled]
            filled += 1
            kanji_input.setText(example['kanji'])
            self.input[f'例句{index}假名'].setText(example.get('furigana', ''))
            self.input[f'例句{index}释义'].setText(example.get('def_cn', ''))

        if filled:
            self.example_status_label.setText(f'AI 已生成 {filled} 条例句')

    def _on_examples_failed(self, request_word, message):
        logging.warning(
            f'AI example generation failed for "{request_word}": {message}'
        )
        if self.input['汉字'].text().strip() == request_word:
            self.example_status_label.setText('例句生成失败')

    def _on_example_thread_finished(self, thread):
        word = self._example_thread_words.pop(thread, None)
        if word:
            self._example_running_words.discard(word)
        if thread in self._example_threads:
            self._example_threads.remove(thread)
        thread.deleteLater()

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
