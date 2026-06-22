import json

from src.models.jp_word import JPWord


def dump_to_json(file='./data/favorites.json'):
    result = []
    for item in JPWord.select():
        result.append({
            'word': item.word,
            'kana': item.kana,
            'source': item.source,
            'content': item.content,
            'created_time': item.created_time.isoformat(),
        })
    with open(file, 'w', encoding='utf8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
