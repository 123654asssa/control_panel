from __future__ import annotations

import re

CYR_MAP = str.maketrans({
    'а':'a','б':'b','в':'v','г':'g','д':'d','е':'e','ё':'yo','ж':'j','з':'z','и':'i','й':'y','к':'k','л':'l','м':'m','н':'n','о':'o','п':'p','р':'r','с':'s','т':'t','у':'u','ф':'f','х':'x','ц':'s','ч':'ch','ш':'sh','щ':'sh','ъ':'','ы':'i','ь':'','э':'e','ю':'yu','я':'ya','ў':'o','қ':'q','ғ':'g','ҳ':'h',
    'А':'a','Б':'b','В':'v','Г':'g','Д':'d','Е':'e','Ё':'yo','Ж':'j','З':'z','И':'i','Й':'y','К':'k','Л':'l','М':'m','Н':'n','О':'o','П':'p','Р':'r','С':'s','Т':'t','У':'u','Ф':'f','Х':'x','Ц':'s','Ч':'ch','Ш':'sh','Щ':'sh','Ъ':'','Ы':'i','Ь':'','Э':'e','Ю':'yu','Я':'ya','Ў':'o','Қ':'q','Ғ':'g','Ҳ':'h',
})
LEGAL_WORDS = {'ooo','mchj','llc','ip','xk','фермер'}


def normalize_partner_name(value: str) -> str:
    text = str(value or '').strip().lower().translate(CYR_MAP)
    text = text.replace('ʼ','').replace('’','').replace('‘','').replace("'",'').replace('`','')
    text = re.sub(r'[^a-z0-9]+', ' ', text)
    tokens = [t for t in text.split() if t not in LEGAL_WORDS]
    return ' '.join(tokens)
