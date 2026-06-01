from django.contrib import admin
from .models import SystemSetting, HighValueRule
admin.site.register(SystemSetting)
admin.site.register(HighValueRule)
