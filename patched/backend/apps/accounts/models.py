from django.db import models
from django.contrib.auth.models import User
from apps.common.models import TimeStampedModel

class Role(TimeStampedModel):
    code = models.SlugField(unique=True)
    name_uz = models.CharField(max_length=120)
    name_ru = models.CharField(max_length=120, blank=True)
    is_system = models.BooleanField(default=False)
    def __str__(self): return self.name_uz

class Permission(TimeStampedModel):
    code = models.SlugField(unique=True)
    name_uz = models.CharField(max_length=160)
    name_ru = models.CharField(max_length=160, blank=True)
    module = models.CharField(max_length=80, db_index=True)
    def __str__(self): return self.code

class RolePermission(TimeStampedModel):
    role = models.ForeignKey(Role, on_delete=models.CASCADE, related_name='role_permissions')
    permission = models.ForeignKey(Permission, on_delete=models.CASCADE)
    class Meta:
        unique_together = [('role','permission')]

class UserProfile(TimeStampedModel):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.ForeignKey(Role, on_delete=models.PROTECT, null=True, blank=True)
    phone = models.CharField(max_length=32, blank=True)
    language = models.CharField(max_length=5, choices=[('uz','O‘zbekcha'),('ru','Русский')], default='uz')
    failed_login_count = models.PositiveIntegerField(default=0)
    locked_until = models.DateTimeField(null=True, blank=True)
    force_password_change = models.BooleanField(default=False)
    def __str__(self): return self.user.get_full_name() or self.user.username
