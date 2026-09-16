invalid_tokens = [
    ' ', '　', '、', '。', '、', '・', '「', '」', '（', '）',
    '【', '】', '〔', '〕', '［', '］', '《', '》', '〈', '〉',
    '\n', '\r', '\t', '!', '?', '…', 'ー', '゛', '゜', 'ヽ', 'ヾ',
    '『', '』',
]


def is_hiragana(ch: str) -> bool:
    return '\u3041' <= ch <= '\u3096'


def is_katakana(ch: str) -> bool:
    return '\u30a1' <= ch <= '\u30fa'


def is_kana(ch: str) -> bool:
    return is_hiragana(ch) or is_katakana(ch)
