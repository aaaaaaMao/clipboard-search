from typing import Dict
import random
import re

from bs4 import BeautifulSoup, NavigableString

MAX_SENTENCES = 4


def _has_purple_style(style: str) -> bool:
    normalized = re.sub(r'\s*:\s*', ':', style).lower().strip()
    return 'color:purple' in normalized or 'color:#800080' in normalized


def _is_pitch_char(ch: str) -> bool:
    if len(ch) != 1:
        return False
    cp = ord(ch)
    return cp == 0x24EA or (0x2460 <= cp <= 0x2473)


def _extract_pitch_from_spans(parent) -> str:
    for span in parent.find_all('span'):
        text = span.get_text().strip()
        style = span.get('style', '')
        if _has_purple_style(style) and _is_pitch_char(text):
            return text
    for span in parent.find_all('span'):
        text = span.get_text().strip()
        if _is_pitch_char(text):
            return text
    for span in parent.find_all('span'):
        text = span.get_text().strip()
        style = span.get('style', '')
        if _has_purple_style(style) and text:
            return text
    return ''


def _extract_pos_from_element(parent) -> str:
    for span in parent.find_all('span'):
        text = span.get_text().strip()
        style = span.get('style', '')
        if _has_purple_style(style) and '·' in text:
            return text
    for span in parent.find_all('span'):
        text = span.get_text().strip()
        if '·' in text:
            return text
    for span in parent.find_all('span'):
        text = span.get_text().strip()
        style = span.get('style', '')
        if _has_purple_style(style) and text:
            return text
    return ''


def _find_heading_element(soup) -> dict:
    result = {}
    heading = soup.find('h3') or soup.find('div')
    if not heading:
        return result

    if heading.contents:
        first = heading.contents[0]
        if isinstance(first, NavigableString):
            text = first.strip()
            if text:
                result['furigana'] = text
    if not result.get('furigana'):
        spans = heading.find_all('span')
        if spans:
            result['furigana'] = spans[0].get_text().strip()

    result['pitch'] = _extract_pitch_from_spans(heading)

    full_text = heading.get_text()
    match = re.search(r'【(.+?)】', full_text)
    if match:
        result['kanji'] = match.group(1).strip()
    else:
        spans = heading.find_all('span')
        if len(spans) > 1:
            last_text = spans[-1].get_text().strip()
            if re.search(r'[\u4e00-\u9fff]', last_text):
                result['kanji'] = last_text

    return result


def _find_meaning_elements(soup) -> list[dict]:
    results = []

    for div in soup.find_all('div'):
        b_tag = div.find('b')
        if not b_tag:
            continue
        if not b_tag.get_text().strip().isdigit():
            continue
        pos = _extract_pos_from_element(div)
        if not pos:
            continue
        full_text = div.get_text()
        pos_idx = full_text.find(pos)
        if pos_idx >= 0:
            def_cn = full_text[pos_idx + len(pos):].strip()
        else:
            def_cn = full_text[len(b_tag.get_text().strip()):].strip()
        if def_cn:
            results.append({'pos': pos.strip(), 'def_cn': def_cn})

    if not results:
        meaning = (
            soup.find('p', class_='meaning') or
            soup.find('div', class_='meaning') or
            (soup.find_all('div')[1] if len(soup.find_all('div')) > 1 else None)
        )
        if meaning:
            pos = _extract_pos_from_element(meaning)
            full_text = meaning.get_text()
            if pos:
                pos_idx = full_text.find(pos)
                def_cn = full_text[pos_idx + len(pos):].strip() if pos_idx >= 0 else ''
            else:
                def_cn = re.sub(r'^\d+\s*', '', full_text).strip()
            if def_cn:
                results.append({'pos': pos.strip() if pos else '', 'def_cn': def_cn})

    return results


def _find_sentence_element(soup) -> dict:
    result = {}
    ex_elem = (
        soup.find('div', class_='sec ex') or
        soup.find('div', class_='example') or
        soup.find('p', class_='example')
    )
    if not ex_elem:
        for span in soup.find_all('span', class_='sec'):
            text = span.get_text().strip()
            if '●' in text:
                text = re.sub(r'^●\s*', '', text)
                if '/' in text:
                    parts = text.split('/', 1)
                    result['sent_jp'] = parts[0].strip()
                    result['sent_cn'] = parts[1].strip().rstrip('。')
                    break
        return result

    jpexam = ex_elem.find('jpexam')
    cnexam = ex_elem.find('cnexam') or ex_elem.find('enexam')
    if jpexam:
        result['sent_jp'] = jpexam.get_text().strip()
    if cnexam:
        result['sent_cn'] = cnexam.get_text().strip()
    if result.get('sent_jp') and result.get('sent_cn'):
        return result

    text = ex_elem.get_text().strip()
    text = re.sub(r'^▸\s*', '', text)
    text = re.sub(r'^▷\s*', '', text)
    if '/' in text:
        parts = text.split('/', 1)
        result['sent_jp'] = parts[0].strip()
        result['sent_cn'] = parts[1].strip()

    return result


def _is_meaning_div(element) -> bool:
    b_tag = element.find('b', recursive=False) or element.find('b')
    return bool(b_tag and b_tag.get_text().strip().isdigit())


def _is_example_element(element) -> bool:
    classes = element.get('class') or []
    if 'ex' in classes or 'example' in classes:
        return True
    if (
        element.find('jpexam', recursive=False) or
        element.find('cnexam', recursive=False) or
        element.find('enexam', recursive=False)
    ):
        return True
    for span in element.find_all('span', recursive=False):
        if 'sec' in (span.get('class') or []) and (
            '●' in span.get_text() or '/' in span.get_text()
        ):
            return True
    return False


def _parse_example_element(element) -> dict:
    jpexam = element.find('jpexam')
    cnexam = element.find('cnexam') or element.find('enexam')
    if jpexam and cnexam:
        sent_jp = jpexam.get_text().strip()
        sent_cn = cnexam.get_text().strip()
        if sent_jp and sent_cn:
            return {'sent_jp': sent_jp, 'sent_cn': sent_cn}

    sec_span = None
    for span in element.find_all('span', recursive=False):
        if 'sec' in (span.get('class') or []):
            sec_span = span
            break

    target = sec_span or element
    text = target.get_text(' ', strip=True)
    text = re.sub(r'^[▸▷●]\s*', '', text)
    if '/' in text:
        sent_jp, sent_cn = text.split('/', 1)
        sent_jp = sent_jp.strip()
        sent_cn = sent_cn.strip()
        if sec_span is not None:
            sent_cn = sent_cn.rstrip('。')
        if sent_jp and sent_cn:
            return {'sent_jp': sent_jp, 'sent_cn': sent_cn}

    return {}


def _collect_example_groups(soup) -> tuple[list[list[dict]], list[dict]]:
    groups = []
    ungrouped = []
    current = None

    for div in soup.find_all('div'):
        if _is_meaning_div(div):
            current = []
            groups.append(current)
            continue

        if not _is_example_element(div):
            continue

        example = _parse_example_element(div)
        if not example:
            continue

        if current is None:
            ungrouped.append(example)
        else:
            current.append(example)

    return groups, ungrouped


def _select_examples(groups, ungrouped, limit: int) -> list[dict]:
    selected = []
    seen = set()

    def add(example) -> bool:
        if not example.get('sent_jp'):
            return False
        key = (example['sent_jp'], example.get('sent_cn', ''))
        if key in seen:
            return False
        seen.add(key)
        selected.append(example)
        return True

    for group in groups:
        for example in group:
            if add(example):
                break

    remaining = []
    for group in groups:
        for example in group:
            key = (example.get('sent_jp', ''), example.get('sent_cn', ''))
            if example.get('sent_jp') and key not in seen:
                remaining.append(example)
    for example in ungrouped:
        key = (example.get('sent_jp', ''), example.get('sent_cn', ''))
        if example.get('sent_jp') and key not in seen:
            remaining.append(example)

    random.shuffle(remaining)
    for example in remaining:
        if len(selected) >= limit:
            break
        add(example)

    return selected[:limit]


def _replace_placeholders(sentence: str, kanji: str, furigana_raw: str) -> str:
    if '～·' in sentence:
        if '·' in furigana_raw:
            stem = furigana_raw.split('·', 1)[0]
        else:
            stem = furigana_raw
        sentence = sentence.replace('～·', stem or kanji)

    if kanji:
        sentence = sentence.replace('～', kanji)

    return sentence


def parse_mdict_html(content: str) -> Dict[str, str]:
    soup = BeautifulSoup(content, 'html.parser')

    result = {
        "VocabFurigana": "",
        "VocabKanji": "",
        "VocabPitch": "",
        "VocabPoS": "",
        "VocabDefCN": "",
        "VocabPlus": "",
    }
    for index in range(1, MAX_SENTENCES + 1):
        result[f"SentKanji{index}"] = ""
        result[f"SentFurigana{index}"] = ""
        result[f"SentDef{index}"] = ""

    heading = _find_heading_element(soup)
    furigana_raw = heading.get('furigana', '')
    result["VocabFurigana"] = furigana_raw.replace('·', '')
    kanji_raw = re.sub(r'[▽▼]', '', heading.get('kanji', ''))

    if '·' in kanji_raw:
        parts = kanji_raw.split('·')
        result["VocabKanji"] = parts[0].strip()
        result["VocabPlus"] = '·'.join(p.strip() for p in parts[1:] if p.strip())
    else:
        result["VocabKanji"] = kanji_raw

    result["VocabPitch"] = heading.get('pitch', '')

    if not result["VocabKanji"]:
        result["VocabKanji"] = result["VocabFurigana"]

    meanings = _find_meaning_elements(soup)

    pos_list = []
    def_list = []
    for m in meanings:
        def_cn = m['def_cn'].rstrip('。').replace('。', '；')
        if def_cn and def_cn not in def_list:
            def_list.append(def_cn)
        if m['pos'] and m['pos'] not in pos_list:
            pos_list.append(m['pos'])

    result["VocabPoS"] = '；'.join(pos_list)
    result["VocabDefCN"] = '；'.join(def_list)

    groups, ungrouped = _collect_example_groups(soup)
    sentences = _select_examples(groups, ungrouped, MAX_SENTENCES)

    if not sentences:
        sentence = _find_sentence_element(soup)
        if sentence.get('sent_jp'):
            sentences = [{
                'sent_jp': sentence['sent_jp'],
                'sent_cn': sentence.get('sent_cn', ''),
            }]

    for index, sentence in enumerate(sentences, 1):
        sent_jp = _replace_placeholders(
            sentence['sent_jp'],
            result["VocabKanji"],
            furigana_raw,
        )
        result[f"SentKanji{index}"] = sent_jp
        result[f"SentDef{index}"] = sentence.get('sent_cn', '')

    return result
