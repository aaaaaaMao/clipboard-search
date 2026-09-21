from dataclasses import dataclass
import os
import re
import logging

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from src.core.constants import ANKI_URL, ANKI_AUDIO_SERVER_URL, REQUEST_TIMEOUT

@dataclass
class AnkiJPWord:
    note_id: int
    kanji: str
    furigana: str
    pitch: str
    pos: str
    def_cn: str
    extra: str
    audio: str
    tags: list[str]

class AnkiConnectClient:
    def __init__(self, url=ANKI_URL):
        super().__init__()

        self._url = url
        self._session = requests.Session()

        retries = Retry(total=3, connect=False, read=False, other=3, backoff_factor=0.1)
        adapter = HTTPAdapter(max_retries=retries)
        self._session.mount("http://", adapter)
        self._session.mount("https://", adapter)

    def invoke(self, action: str, params: dict = {}) -> str:

        payload = {
            "action": action,
            "version": 6,
            "params": params
        }

        r = self._session.post(self._url, json=payload, timeout=REQUEST_TIMEOUT)
        return r.json()

    def query_notes(self, query: str) -> list[dict]:
        result_data = self.invoke("notesInfo", {
            "query": query
        })

        if result_data['error'] is not None:
            logging.error(f"AnkiConnectClient query_notes error: {result_data['error']}")
            return []

        return result_data['result']

    def search_jp_words(self, word: str) -> list[AnkiJPWord]:
        query = f'(note:JLPT-NEW) and (vocabkanji:"{word}" or vocabfurigana:"{word}" or vocabplus:"{word}")'
        notes = self.query_notes(query)

        return [
            AnkiJPWord(
                note_id=item['noteId'],
                kanji=item['fields']['VocabKanji']['value'],
                furigana=item['fields']['VocabFurigana']['value'],
                pitch=item['fields']['VocabPitch']['value'],
                pos=item['fields']['VocabPoS']['value'],
                def_cn=item['fields']['VocabDefCN']['value'],
                extra=item['fields']['VocabPlus']['value'],
                audio=item['fields']['VocabAudio']['value'],
                tags=item['tags']
            ) for item in notes
        ]

    def add_tags(self, note_ids: list[int], tags: list[str]) -> None:
        result_data = self.invoke("addTags", {
            "notes": note_ids,
            "tags": ' '.join(tags)
        })

        return result_data['result'] is None

    def remove_tags(self, note_ids: list[int], tags: list[str]) -> None:
        result_data = self.invoke("removeTags", {
            "notes": note_ids,
            "tags": ' '.join(tags)
        })

        return result_data['result'] is None

    def get_audio_file_path(self, filename: str) -> str:
        result_data = self.invoke("getMediaDirPath")

        if result_data['error'] is not None:
            logging.error(f"AnkiConnectClient get_audio_file_path error: {result_data['error']}")
            return ""

        return os.path.join(result_data['result'], re.sub(r'^\[sound:(.+)\]$', r'\1', filename))

    def list_audio_sources(self, term: str, reading: str):
        r = self._session.get(f"{ANKI_AUDIO_SERVER_URL}/?term={term}&reading={reading}", timeout=REQUEST_TIMEOUT)
        if r.status_code != 200:
            logging.error(f"AnkiConnectClient list_audio_sources error: status code {r.status_code}")
            return []

        sources = r.json()["audioSources"]
        for source in sources:
            source["url"] = re.sub(r'\\', '/', source["url"])

        return sources

    def check_connection(self, timeout=1) -> bool:
        try:
            resp = self._session.post(self._url, json={"action": "version", "version": 6}, timeout=timeout)
            return resp.status_code == 200 and resp.json().get("error") is None
        except Exception:
            return False

    def add_note(self, deck_name: str, model_name: str, fields: dict, tags: list[str] = [], audio=None) -> bool:
        note = {
            "deckName": deck_name,
            "modelName": model_name,
            "fields": fields,
            "tags": tags,
            "options": {
                "allowDuplicate": False,
                "duplicateScope": "deck",
                "duplicateScopeOptions": {
                    "deckName": deck_name,
                    "checkChildren": False,
                    "checkAllModels": False
                }
            },
            "audio": [audio] if audio else []
        }

        result_data = self.invoke("addNote", {
            "note": note
        })

        if result_data['error'] is not None:
            logging.error(f"AnkiConnectClient add_note error: {result_data['error']}")
            return False

        return result_data['result']
