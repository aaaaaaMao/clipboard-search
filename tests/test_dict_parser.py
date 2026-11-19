import pytest
import os

from src.parsers.mdict_parser import parse_mdict_html


FULL = {
    "VocabFurigana": 'てんせい',
    "VocabKanji": '転生',
    "VocabPitch": '⓪',
    "VocabPoS": '名·自サ',
    "VocabDefCN": '（佛）轉世',
    "VocabPlus": "",
    "SentKanji1": 'こんど生まれる時は男に転生したい',
    "SentFurigana1": '',
    "SentDef1": '希望來生轉世成為男人。',
    "SentKanji2": '',
    "SentFurigana2": '',
    "SentDef2": '',
    "SentKanji3": '',
    "SentFurigana3": '',
    "SentDef3": '',
    "SentKanji4": '',
    "SentFurigana4": '',
    "SentDef4": '',
}

EMPTY = {k: '' for k in FULL}


def read_mock(name: str) -> str:
    path = os.path.join(os.path.dirname(__file__), 'mock', name)
    with open(path, 'r', encoding='utf-8') as f:
        return f.read()


def test_parse_mdict_html_basic():
    assert parse_mdict_html(read_mock('dict_entry_1.html')) == FULL


def test_parse_mdict_html_with_style_prefix():
    html = '<style>body { margin: 0; }</style>' + read_mock('dict_entry_1.html')
    assert parse_mdict_html(html) == FULL


def test_parse_mdict_html_empty():
    assert parse_mdict_html('<div></div>') == EMPTY


def test_parse_mdict_html_pje4_format():
    assert parse_mdict_html(read_mock('dict_entry_2.html')) == FULL


def test_parse_mdict_html_style_no_space():
    html = '''
<div style="margin-left:0.2em">
  <span style="color:purple;font-weight:bold">てんせい</span>
  <span style="color:purple">⓪</span>
  <span>【転生】</span>
</div>
<div style="margin-left:1em">
  <span style="color:purple">名·自サ</span>（佛）轉世。
</div>
<div class="sec ex" style="color:gray">
  ▸ こんど生まれる時は男に～したい / 希望來生轉世成為男人。
</div>
'''
    assert parse_mdict_html(html) == FULL


def test_parse_mdict_html_middle_period_replacement():
    html = '''
<div style="margin-left:0.2em">
  <span style="color:green;font-weight:bold">てんせい</span>
  <span style="color:purple">⓪</span>
  <span>【転生】</span>
</div>
<div style="margin-left:1em">
  <span style="color:purple">名·自サ</span>（佛）轉世。也作「転生」。
</div>
'''
    result = parse_mdict_html(html)
    assert result["VocabDefCN"] == '（佛）轉世；也作「転生」'


def test_parse_mdict_html_kanji_with_dot_split():
    html = '''
<div style="margin-left:0.2em">
  <span style="color:green;font-weight:bold">てんせい</span>
  <span style="color:purple">⓪</span>
  <span>【転生·生まれ変わり】</span>
</div>
'''
    result = parse_mdict_html(html)
    assert result["VocabKanji"] == '転生'
    assert result["VocabPlus"] == '生まれ変わり'
    assert result["VocabFurigana"] == 'てんせい'


def test_parse_mdict_html_kanji_with_dot_and_triangle():
    html = '''
<div style="margin-left:0.2em">
  <span style="color:green;font-weight:bold">てんせい</span>
  <span style="color:purple">⓪</span>
  <span>【転生·生まれ変わり▼】</span>
</div>
'''
    result = parse_mdict_html(html)
    assert result["VocabKanji"] == '転生'
    assert result["VocabPlus"] == '生まれ変わり'


def test_parse_mdict_html_sec_phrase_format():
    result = parse_mdict_html(read_mock('dict_entry_3.html'))
    assert result["VocabFurigana"] == 'こいじ'
    assert result["VocabKanji"] == '恋路'
    assert result["VocabPitch"] == '⓪①'
    assert result["VocabPoS"] == '名'
    assert result["VocabDefCN"] == '戀愛過程'
    assert result["SentKanji1"] == '忍ぶ恋路'
    assert result["SentDef1"] == '秘密戀愛'
    assert result["VocabPlus"] == ''


MULTI_EXAMPLE_HTML = '''
<div style="margin-left:0.2em;margin-bottom:5px;"><span style="color:green;font-weight:bold;font-size:1.1em;">みつ·ける</span> <span style="color:purple">⓪</span><span style="color:green;font-size:1.1em;">【見付ける】</span></div>
<div style="margin-left:1em"><b>1</b><span style="color:purple"> 他下一 </span>發現。發覺。</div>
<div class="sec ex" style="margin-left:3em;color:gray">▸ 込んだ電車の中で昔の友達を～·けた / 在擁擠的電車裡看見了昔日的朋友。 </div>
<div class="sec ex" style="margin-left:3em;color:gray">▸ 授業中ほかの本を読んでいるのを先生に～·けられた / 上課時被老師發現正在看別的書。 </div>
<div class="sec ex" style="margin-left:3em;color:gray">▸ 道端（みちばた）に白い小さな花が咲いているのを～·けた / 在路旁發現了正在綻放的小白花。</div>
<div class="sec ex" style="margin-left:3em;color:gray">▸ 無くした財布を～·けてもらった / 丟掉的錢包被別人找到了。 </div>
<div class="sec ex" style="margin-left:3em;color:gray">▸ 土の中から化石を～ / 從土裡發現化石。</div>
<div style="margin-left:1em"><b>2</b><span style="color:purple"> 他下一 </span>看慣。</div>
<div class="sec ex" style="margin-left:3em;color:gray">▸ あまり～·けない顔 / 不常見的面孔。 </div>
<div class="sec ex" style="margin-left:3em;color:gray">▸ 先生の字は初めは読みにくいが～と読めるようになる / 老師寫的字開始時不好認，看慣了就懂了。</div>
<div class="sec ex" style="margin-left:3em;color:gray">▸ あまり～·けない人が銀行の前に立っている / 陌生臉孔的人站在銀行前面。</div>
'''


def test_parse_mdict_html_multiple_meanings():
    result = parse_mdict_html(MULTI_EXAMPLE_HTML)

    assert result["VocabKanji"] == '見付ける'
    assert result["VocabFurigana"] == 'みつける'
    assert result["VocabPitch"] == '⓪'
    assert result["VocabPoS"] == '他下一'
    assert result["VocabDefCN"] == '發現；發覺；看慣'

    assert result["SentKanji1"] == '込んだ電車の中で昔の友達をみつけた'
    assert result["SentDef1"] == '在擁擠的電車裡看見了昔日的朋友。'
    assert result["SentKanji2"] == 'あまりみつけない顔'
    assert result["SentDef2"] == '不常見的面孔。'

    assert all(result[f"SentKanji{i}"] for i in range(1, 5))
    assert len({result[f"SentKanji{i}"] for i in range(1, 5)}) == 4

    remaining = {
        '授業中ほかの本を読んでいるのを先生にみつけられた',
        '道端（みちばた）に白い小さな花が咲いているのをみつけた',
        '無くした財布をみつけてもらった',
        '土の中から化石を見付ける',
        '先生の字は初めは読みにくいが見付けると読めるようになる',
        'あまりみつけない人が銀行の前に立っている',
    }
    assert result["SentKanji3"] in remaining
    assert result["SentKanji4"] in remaining
    assert result["SentKanji3"] != result["SentKanji4"]
    assert all('～' not in result[f"SentKanji{i}"] for i in range(1, 5))
    assert all('·' not in result[f"SentKanji{i}"] for i in range(1, 5))

