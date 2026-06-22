from typing import List
import re

from .kana import kana, invert_kana


def trim(content: str, remove_new_line=False) -> str:
    if remove_new_line:
        return re.sub(r'(\r\n|\n)+', '', content).strip()
    else:
        return content.strip().replace('\r\n', '\n')


def transform_kana(text: str) -> List[str]:
    result = [text]
    katagan = []
    hiragana = []
    for c in text:
        if c not in kana and c not in invert_kana:
            return result
        if c in kana:
            katagan.append(kana[c])
        if c in invert_kana:
            hiragana.append(invert_kana[c])
    if katagan:
        result.append(''.join(katagan))
    if hiragana:
        result.append(''.join(hiragana))

    return result
