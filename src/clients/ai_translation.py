from openai import OpenAI

from src.core.constants import AI_MODEL, AI_SYSTEM_PROMPT, AI_REQUEST_TIMEOUT

_client = None


def get_client():
    global _client
    if _client is None:
        from src.core.services import config_manager
        ai_cfg = config_manager.get('ai')[0]
        _client = OpenAI(api_key=ai_cfg['api_key'], base_url=ai_cfg['base_url'])
    return _client


def translate(text: str) -> str:
    client = get_client()
    response = client.chat.completions.create(
        model=AI_MODEL,
        messages=[
            {"role": "system", "content": AI_SYSTEM_PROMPT},
            {"role": "user", "content": text},
        ],
        stream=False,
        timeout=AI_REQUEST_TIMEOUT,
        reasoning_effort="low",
        extra_body={"thinking": {"type": "disabled"}}
    )
    return response.choices[0].message.content
