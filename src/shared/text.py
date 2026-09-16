from typing import List
import re

import jaconv

from .kana import is_hiragana, is_katakana, is_kana


def trim(content: str, remove_new_line=False) -> str:
    if remove_new_line:
        return re.sub(r'(\r\n|\n)+', '', content).strip()
    else:
        return content.strip().replace('\r\n', '\n')


def transform_kana(text: str) -> List[str]:
    if not all(is_kana(c) for c in text):
        return [text]
    result = [text]
    if any(is_hiragana(c) for c in text):
        result.append(jaconv.hira2kata(text))
    if any(is_katakana(c) for c in text):
        result.append(jaconv.kata2hira(text))
    return result
