import pytest

from src.clients.ai_translation import _parse_examples_response


def test_parse_examples_response_plain_json():
    content = (
        '{"examples": ['
        '{"kanji": "本を読む", "furigana": "ほんをよむ", "def_cn": "读书"}'
        ']}'
    )

    assert _parse_examples_response(content, 4) == [
        {'kanji': '本を読む', 'furigana': 'ほんをよむ', 'def_cn': '读书'}
    ]


def test_parse_examples_response_code_fence():
    content = '''
```json
{"examples": [{"kanji": "水を飲む", "furigana": "みずをのむ", "def_cn": "喝水"}]}
```
'''

    assert _parse_examples_response(content, 4) == [
        {'kanji': '水を飲む', 'furigana': 'みずをのむ', 'def_cn': '喝水'}
    ]


def test_parse_examples_response_aliases_and_limit():
    content = (
        '{"examples": ['
        '{"jp": "一", "reading": "いち", "cn": "一"}, '
        '{"sent_jp": "二", "sent_furigana": "に", "sent_cn": "二"}, '
        '{"kanji": "三", "def_cn": "三"}'
        ']}'
    )

    assert _parse_examples_response(content, 2) == [
        {'kanji': '一', 'furigana': 'いち', 'def_cn': '一'},
        {'kanji': '二', 'furigana': 'に', 'def_cn': '二'},
    ]


def test_parse_examples_response_skips_invalid_and_duplicates():
    content = (
        '{"examples": ['
        '{"kanji": "", "def_cn": "空"}, '
        '{"kanji": "有", "def_cn": ""}, '
        '{"kanji": "同じ", "furigana": "おなじ", "def_cn": "相同"}, '
        '{"kanji": "同じ", "furigana": "おなじ", "def_cn": "相同"}, '
        '{"kanji": "別", "furigana": "べつ", "def_cn": "不同"}'
        ']}'
    )

    assert _parse_examples_response(content, 4) == [
        {'kanji': '同じ', 'furigana': 'おなじ', 'def_cn': '相同'},
        {'kanji': '別', 'furigana': 'べつ', 'def_cn': '不同'},
    ]


def test_parse_examples_response_extracts_json_from_text():
    content = '结果如下：{"examples": [{"kanji": "空", "furigana": "そら", "def_cn": "天空"}]}'

    assert _parse_examples_response(content, 4) == [
        {'kanji': '空', 'furigana': 'そら', 'def_cn': '天空'}
    ]


def test_parse_examples_response_invalid_json():
    with pytest.raises(ValueError):
        _parse_examples_response('not json', 4)
