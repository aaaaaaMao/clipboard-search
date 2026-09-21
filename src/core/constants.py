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

REQUEST_TIMEOUT = 10
AI_REQUEST_TIMEOUT = 60

SEARCH_DEFAULT_SOURCES = ["anki", "mdict"]
SEARCH_MAX_WORKERS = 3
