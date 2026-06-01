from decimal import Decimal

def get_balance(warehouse, product):
    from apps.stock.models import StockLedger
    rows = StockLedger.objects.filter(warehouse=warehouse, product=product, status='approved')
    total = Decimal('0')
    for row in rows:
        if row.direction == 'in':
            total += row.base_quantity
        else:
            total -= row.base_quantity
    return total
