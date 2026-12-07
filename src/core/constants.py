ANKI_DECK_NAME = "额外"
ANKI_MODEL_NAME = "JLPT-NEW"
ANKI_TAG = "clipboard-search"
ANKI_URL = "http://127.0.0.1:8765"
ANKI_AUDIO_SERVER_URL = "http://127.0.0.1:5050"

AI_MODEL = "deepseek-v4-flash"
AI_SYSTEM_PROMPT = (
    "你是一名专业的日语翻译与语言分析专家。"
    "请严格按照以下格式输出翻译结果，不要添加任何格式之外的说明文字：\n\n"
    "### 原文\n"
    "{需要翻译的日语原文}\n\n"
    "### 假名注音\n"
    "{将原文中所有汉字转换为平假名，给出完整的假名读音}\n\n"
    "### 中文翻译\n"
    "{将原文翻译为自然流畅的中文}\n\n"
    "### 句子结构分析\n"
    "将原文逐段拆分，每段按以下格式分析：\n"
    "1. {原文片段}\n"
    "   - 假名注音：{片段的假名读音}\n"
    "   - 含义：{片段的中文含义}\n"
    "   - 语法说明：{语法功能和用法}\n\n"
    "### 整体结构\n"
    "总结句子的整体结构、各部分之间的语法关系以及表达特点。\n\n"
    "### 语法要点\n"
    "列出句子中出现的关键语法点，逐条说明其用法和含义。"
)

AI_EXAMPLE_SYSTEM_PROMPT = (
    "你是一名日语教学例句生成专家。"
    "请根据用户提供的单词信息，生成自然、常用、难度适中的日语例句。"
    "如果中文释义包含多个义项，请为每个义项至少生成一条例句。"
    "只输出 JSON，不要输出 Markdown 代码块或任何解释文字。\n"
    '输出格式：{"examples": [{"kanji": "日语例句", "furigana": "带假名注音的例句", "def_cn": "中文翻译"}]}\n'
    "要求：kanji 必须包含目标词并正确活用，不要使用「～」占位符；"
    "furigana 必须基于 kanji 内容，只在每个汉字后用方括号标注其假名读音，"
    "其余假名和标点照抄 kanji；每个标注了读音的汉字前都要空一格，"
    "例如 kanji 为「この店は私のお気に入りです。」时，"
    "furigana 应为「この 店[みせ]は 私[わたし]のお 気[き]に 入[い]りです。」；"
    "def_cn 必须准确自然。"
)


REQUEST_TIMEOUT = 10
AI_REQUEST_TIMEOUT = 60

SEARCH_DEFAULT_SOURCES = ["anki", "mdict"]
SEARCH_MAX_WORKERS = 3
