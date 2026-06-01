from django.contrib import admin
from .models import AliasMergeLog, DataQualityRule, DuplicateCandidate, ValidationWarning


@admin.register(DataQualityRule)
class DataQualityRuleAdmin(admin.ModelAdmin):
    list_display = ('name', 'rule_type', 'severity', 'is_active', 'threshold', 'min_value', 'max_value')
    list_filter = ('rule_type', 'severity', 'is_active')
    search_fields = ('name', 'message_uz', 'message_ru')


@admin.register(DuplicateCandidate)
class DuplicateCandidateAdmin(admin.ModelAdmin):
    list_display = ('entity_type', 'candidate_name', 'existing_name', 'similarity_score', 'status', 'created_at')
    list_filter = ('entity_type', 'status')
    search_fields = ('candidate_name', 'existing_name', 'normalized_name')
    readonly_fields = ('created_at', 'updated_at')


@admin.register(ValidationWarning)
class ValidationWarningAdmin(admin.ModelAdmin):
    list_display = ('severity', 'code', 'title', 'entity_type', 'entity_id', 'status', 'created_at')
    list_filter = ('severity', 'status', 'code', 'source')
    search_fields = ('title', 'message', 'entity_type')
    readonly_fields = ('created_at', 'updated_at')


@admin.register(AliasMergeLog)
class AliasMergeLogAdmin(admin.ModelAdmin):
    list_display = ('target_type', 'target_name', 'alias', 'action', 'created_at')
    list_filter = ('target_type', 'action')
    search_fields = ('target_name', 'alias', 'normalized_alias')
