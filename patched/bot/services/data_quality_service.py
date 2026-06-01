from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / 'backend'
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

try:
    import django
    django.setup()
except Exception:
    pass


def check_product_name(name: str):
    from apps.data_quality.services import find_product_candidates, normalize_smart
    return {'normalized': normalize_smart(name), 'candidates': find_product_candidates(name)}


def check_partner_name(name: str, phone: str = '', inn: str = ''):
    from apps.data_quality.services import find_partner_candidates, normalize_smart, normalize_phone
    return {'normalized': normalize_smart(name), 'phone': normalize_phone(phone), 'candidates': find_partner_candidates(name, phone, inn)}


def validate_product_amount(product, price, quantity):
    from apps.data_quality.services import validate_product_price_quantity
    return validate_product_price_quantity(product, price_per_unit=price, quantity=quantity, source='telegram_bot')
