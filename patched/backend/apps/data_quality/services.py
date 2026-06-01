from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation
from difflib import SequenceMatcher
from typing import Iterable

from django.db import IntegrityError, transaction
from django.utils import timezone

CYR_TO_LAT = str.maketrans({
    'а': 'a', 'б': 'b', 'в': 'v', 'г': 'g', 'д': 'd', 'е': 'e', 'ё': 'yo', 'ж': 'j', 'з': 'z',
    'и': 'i', 'й': 'y', 'к': 'k', 'л': 'l', 'м': 'm', 'н': 'n', 'о': 'o', 'п': 'p', 'р': 'r',
    'с': 's', 'т': 't', 'у': 'u', 'ф': 'f', 'х': 'x', 'ц': 's', 'ч': 'ch', 'ш': 'sh', 'щ': 'sh',
    'ъ': '', 'ы': 'i', 'ь': '', 'э': 'e', 'ю': 'yu', 'я': 'ya', 'ў': 'o', 'қ': 'q', 'ғ': 'g', 'ҳ': 'h',
    'А': 'a', 'Б': 'b', 'В': 'v', 'Г': 'g', 'Д': 'd', 'Е': 'e', 'Ё': 'yo', 'Ж': 'j', 'З': 'z',
    'И': 'i', 'Й': 'y', 'К': 'k', 'Л': 'l', 'М': 'm', 'Н': 'n', 'О': 'o', 'П': 'p', 'Р': 'r',
    'С': 's', 'Т': 't', 'У': 'u', 'Ф': 'f', 'Х': 'x', 'Ц': 's', 'Ч': 'ch', 'Ш': 'sh', 'Щ': 'sh',
    'Ъ': '', 'Ы': 'i', 'Ь': '', 'Э': 'e', 'Ю': 'yu', 'Я': 'ya', 'Ў': 'o', 'Қ': 'q', 'Ғ': 'g', 'Ҳ': 'h',
})

UZ_VARIANTS = {
    'o‘': 'o', 'oʻ': 'o', "o'": 'o', 'o`': 'o', 'o’': 'o', 'ў': 'o',
    'g‘': 'g', 'gʻ': 'g', "g'": 'g', 'g`': 'g', 'g’': 'g', 'ғ': 'g',
    'ʼ': '', '’': '', '‘': '', '`': '', "'": '', '´': '',
}

LEGAL_WORDS = {'ooo', 'mchj', 'llc', 'ip', 'ooo.', 'm ch j', 'фермер', 'хк', 'xk'}


def normalize_smart(value: str) -> str:
    """Katta-kichik harf, apostrof, o‘zbek/rus harflari va belgilarni bir xil ko‘rinishga keltiradi."""
    text = (value or '').strip().lower().translate(CYR_TO_LAT)
    for src, dst in UZ_VARIANTS.items():
        text = text.replace(src, dst)
    text = re.sub(r'[^a-z0-9]+', ' ', text)
    tokens = [t for t in text.split() if t and t not in LEGAL_WORDS]
    return ' '.join(tokens)


def normalize_phone(value: str) -> str:
    digits = re.sub(r'\D+', '', value or '')
    if digits.startswith('998') and len(digits) == 12:
        return '+' + digits
    if len(digits) == 9:
        return '+998' + digits
    return digits


def similarity(a: str, b: str) -> Decimal:
    na, nb = normalize_smart(a), normalize_smart(b)
    if not na or not nb:
        return Decimal('0.00')
    if na == nb:
        return Decimal('1.00')
    if na in nb or nb in na:
        return Decimal('0.92')
    return Decimal(str(round(SequenceMatcher(None, na, nb).ratio(), 2)))


def _to_decimal(value, default='0') -> Decimal:
    try:
        return Decimal(str(value or default))
    except (InvalidOperation, ValueError):
        return Decimal(default)


def find_product_candidates(name: str, threshold: Decimal = Decimal('0.82')) -> list[dict]:
    from apps.catalog.models import Product, ProductAlias
    normalized = normalize_smart(name)
    candidates = []
    if not normalized:
        return candidates
    for product in Product.objects.all()[:5000]:
        score = similarity(normalized, product.normalized_name or product.name_uz)
        if score >= threshold:
            candidates.append({'model': 'Product', 'id': product.id, 'name': product.name_uz, 'score': score})
    for alias in ProductAlias.objects.select_related('product').all()[:10000]:
        score = similarity(normalized, alias.normalized_alias or alias.alias)
        if score >= threshold:
            candidates.append({'model': 'ProductAlias', 'id': alias.product_id, 'name': alias.product.name_uz, 'score': score})
    return sorted(candidates, key=lambda x: x['score'], reverse=True)[:8]


def find_partner_candidates(name: str, phone: str = '', inn: str = '', threshold: Decimal = Decimal('0.82')) -> list[dict]:
    from apps.partners.models import Partner, PartnerAlias
    normalized = normalize_smart(name)
    phone_norm = normalize_phone(phone)
    candidates = []
    if not normalized and not phone_norm and not inn:
        return candidates
    qs = Partner.objects.all()[:5000]
    for partner in qs:
        score = similarity(normalized, partner.normalized_name or partner.name) if normalized else Decimal('0.00')
        reason = 'nom o‘xshash'
        if phone_norm and normalize_phone(partner.phone) == phone_norm:
            score, reason = Decimal('1.00'), 'telefon bir xil'
        if inn and partner.inn and partner.inn == inn:
            score, reason = Decimal('1.00'), 'INN/STIR bir xil'
        if score >= threshold:
            candidates.append({'model': 'Partner', 'id': partner.id, 'name': partner.name, 'score': score, 'reason': reason})
    for alias in PartnerAlias.objects.select_related('partner').all()[:10000]:
        score = similarity(normalized, alias.normalized_alias or alias.alias) if normalized else Decimal('0.00')
        if score >= threshold:
            candidates.append({'model': 'PartnerAlias', 'id': alias.partner_id, 'name': alias.partner.name, 'score': score, 'reason': 'alias o‘xshash'})
    return sorted(candidates, key=lambda x: x['score'], reverse=True)[:8]


def create_duplicate_candidate(entity_type: str, candidate_name: str, existing: dict, reason: str = ''):
    from .models import DuplicateCandidate
    normalized = normalize_smart(candidate_name)
    if not normalized:
        return None
    try:
        obj, _ = DuplicateCandidate.objects.get_or_create(
            entity_type=entity_type,
            normalized_name=normalized,
            existing_model=existing.get('model', ''),
            existing_id=existing.get('id'),
            defaults={
                'candidate_name': candidate_name,
                'existing_name': existing.get('name', ''),
                'similarity_score': existing.get('score', Decimal('0.00')),
                'reason': reason or existing.get('reason', ''),
            },
        )
        return obj
    except IntegrityError:
        return None


def validate_product_price_quantity(product, price_per_unit=None, quantity=None, entity_type='operation', entity_id=None, source='system') -> list:
    from .models import ValidationWarning
    warnings = []
    price = _to_decimal(price_per_unit)
    qty = _to_decimal(quantity)
    if price <= 0:
        warnings.append(('invalid_price', 'Narx 0 yoki manfiy', f'{product} uchun narx 0 dan katta bo‘lishi kerak.', 'high'))
    if qty <= 0:
        warnings.append(('invalid_quantity', 'Miqdor 0 yoki manfiy', f'{product} uchun miqdor 0 dan katta bo‘lishi kerak.', 'high'))
    if getattr(product, 'min_reasonable_price', None) and product.min_reasonable_price and price and price < product.min_reasonable_price:
        warnings.append(('low_price', 'Narx odatdagidan past', f'{product} narxi minimal chegaradan past: {price}', 'warning'))
    if getattr(product, 'max_reasonable_price', None) and product.max_reasonable_price and price and price > product.max_reasonable_price:
        warnings.append(('high_price', 'Narx odatdagidan baland', f'{product} narxi maksimal chegaradan baland: {price}', 'warning'))
    created = []
    for code, title, message, severity in warnings:
        obj = ValidationWarning.objects.create(
            entity_type=entity_type, entity_id=entity_id, code=code, severity=severity,
            title=title, message=message, new_value=str(price if 'price' in code else qty), source=source,
        )
        created.append(obj)
    return created


def scan_products_for_duplicates(threshold: Decimal = Decimal('0.82')) -> int:
    from apps.catalog.models import Product
    count = 0
    products = list(Product.objects.all())
    for i, product in enumerate(products):
        for other in products[i + 1:]:
            score = similarity(product.normalized_name or product.name_uz, other.normalized_name or other.name_uz)
            if score >= threshold:
                if create_duplicate_candidate('product', other.name_uz, {'model': 'Product', 'id': product.id, 'name': product.name_uz, 'score': score}, 'mahsulot nomi o‘xshash'):
                    count += 1
    return count


def scan_partners_for_duplicates(threshold: Decimal = Decimal('0.82')) -> int:
    from apps.partners.models import Partner
    count = 0
    partners = list(Partner.objects.all())
    for i, partner in enumerate(partners):
        for other in partners[i + 1:]:
            score = similarity(partner.normalized_name or partner.name, other.normalized_name or other.name)
            same_phone = partner.phone and other.phone and normalize_phone(partner.phone) == normalize_phone(other.phone)
            same_inn = partner.inn and other.inn and partner.inn == other.inn
            if score >= threshold or same_phone or same_inn:
                reason = 'telefon bir xil' if same_phone else 'INN/STIR bir xil' if same_inn else 'hamkor nomi o‘xshash'
                if create_duplicate_candidate('partner', other.name, {'model': 'Partner', 'id': partner.id, 'name': partner.name, 'score': Decimal('1.00') if same_phone or same_inn else score, 'reason': reason}, reason):
                    count += 1
    return count


@transaction.atomic
def close_warning(warning, user=None, note=''):
    from .models import QualityStatus
    warning.status = QualityStatus.CLOSED
    warning.resolved_by = user
    warning.resolved_at = timezone.now()
    warning.resolution_note = note
    warning.save(update_fields=['status', 'resolved_by', 'resolved_at', 'resolution_note', 'updated_at'])
    return warning
