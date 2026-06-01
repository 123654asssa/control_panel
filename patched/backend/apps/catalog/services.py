from __future__ import annotations

import re

CYR_MAP = str.maketrans({
    'а':'a','б':'b','в':'v','г':'g','д':'d','е':'e','ё':'yo','ж':'j','з':'z','и':'i','й':'y','к':'k','л':'l','м':'m','н':'n','о':'o','п':'p','р':'r','с':'s','т':'t','у':'u','ф':'f','х':'x','ц':'s','ч':'ch','ш':'sh','щ':'sh','ъ':'','ы':'i','ь':'','э':'e','ю':'yu','я':'ya','ў':'o','қ':'q','ғ':'g','ҳ':'h',
    'А':'a','Б':'b','В':'v','Г':'g','Д':'d','Е':'e','Ё':'yo','Ж':'j','З':'z','И':'i','Й':'y','К':'k','Л':'l','М':'m','Н':'n','О':'o','П':'p','Р':'r','С':'s','Т':'t','У':'u','Ф':'f','Х':'x','Ц':'s','Ч':'ch','Ш':'sh','Щ':'sh','Ъ':'','Ы':'i','Ь':'','Э':'e','Ю':'yu','Я':'ya','Ў':'o','Қ':'q','Ғ':'g','Ҳ':'h',
})

REPLACEMENTS = {
    "o‘": "o", "oʻ": "o", "o'": "o", "o`": "o", "o’": "o", "ў": "o",
    "g‘": "g", "gʻ": "g", "g'": "g", "g`": "g", "g’": "g", "ғ": "g",
    "ʼ": "", "’": "", "‘": "", "`": "", "'": "",
}


def normalize_name(value: str) -> str:
    """Mahsulot nomini dublga chidamli canonical ko‘rinishga keltiradi."""
    text = str(value or '').strip().lower().translate(CYR_MAP)
    for src, dst in REPLACEMENTS.items():
        text = text.replace(src, dst)
    text = re.sub(r'[^a-z0-9]+', ' ', text)
    return re.sub(r'\s+', ' ', text).strip()
