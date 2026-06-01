from django.contrib.auth.decorators import login_required
from apps.accounts.permissions import permission_required
from django.shortcuts import render
from .models import HighValueRule
@login_required
@permission_required('manage_settings')
def settings_home(request):
    rule = HighValueRule.objects.order_by('-id').first()
    return render(request, 'settings/home.html', {'rule': rule})
