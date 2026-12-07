import json
import re

from openai import OpenAI

from src.core.constants import (
    AI_MODEL,
    AI_SYSTEM_PROMPT,
    AI_EXAMPLE_SYSTEM_PROMPT,
    AI_REQUEST_TIMEOUT,
)

_client = None


def get_client():
    global _client
    if _client is None:
        from src.core.services import config_manager
        ai_cfg = config_manager.get('ai')[0]
        _client = OpenAI(api_key=ai_cfg['api_key'], base_url=ai_cfg['base_url'])
    return _client


def _chat(system_prompt: str, user_prompt: str) -> str:
    client = get_client()
    response = client.chat.completions.create(
        model=AI_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        stream=False,
        timeout=AI_REQUEST_TIMEOUT,
        reasoning_effort="low",
        extra_body={"thinking": {"type": "disabled"}}
    )
    return response.choices[0].message.content


def translate(text: str) -> str:
    return _chat(AI_SYSTEM_PROMPT, text)


def _strip_code_fence(content: str) -> str:
    content = (content or '').strip()
    match = re.search(r'```(?:json)?\s*(.*?)\s*```', content, re.S | re.I)
    if match:
        return match.group(1).strip()
    return content


def _parse_examples_response(content: str, limit: int) -> list[dict]:
    text = _strip_code_fence(content)
    if not text:
        return []

    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r'[\[{].*[\]}]', text, re.S)
        if not match:
            raise
        data = json.loads(match.group(0))

    if isinstance(data, dict):
        raw_examples = data.get('examples') or data.get('sentences') or []
    elif isinstance(data, list):
        raw_examples = data
    else:
        raw_examples = []

    examples = []
    seen = set()
    for item in raw_examples:
        if not isinstance(item, dict):
            continue

        kanji = item.get('kanji') or item.get('jp') or item.get('sent_jp') or ''
        furigana = (
            item.get('furigana') or
            item.get('reading') or
            item.get('sent_furigana') or
            item.get('kana') or
            ''
        )
        def_cn = (
            item.get('def_cn') or
            item.get('cn') or
            item.get('translation') or
            item.get('sent_cn') or
            ''
        )

        kanji = str(kanji).strip()
        furigana = str(furigana).strip()
        def_cn = str(def_cn).strip()
        if not kanji or not def_cn:
            continue

        key = (kanji, def_cn)
        if key in seen:
            continue
        seen.add(key)

        examples.append({
            'kanji': kanji,
            'furigana': furigana,
            'def_cn': def_cn,
        })
        if len(examples) >= limit:
            break

    return examples


def generate_examples(
    kanji: str,
    furigana: str = '',
    pitch: str = '',
    pos: str = '',
    def_cn: str = '',
    plus: str = '',
    count: int = 4,
) -> list[dict]:
    user_prompt = (
        f"汉字：{kanji}\n"
        f"假名：{furigana}\n"
        f"音调：{pitch}\n"
        f"词性：{pos}\n"
        f"中文释义：{def_cn}\n"
        f"补充信息：{plus}\n"
        f"例句数量：最多 {count} 条。"
    )
    content = _chat(AI_EXAMPLE_SYSTEM_PROMPT, user_prompt)
    return _parse_examples_response(content, count)

