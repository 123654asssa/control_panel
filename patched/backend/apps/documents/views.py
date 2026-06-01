from __future__ import annotations

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from apps.accounts.permissions import permission_required
from django.views.decorators.http import require_POST
from django.http import Http404, FileResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from apps.audit.models import AuditLog
from .forms import AttachmentForm
from .models import Attachment
from .services import create_attachment

ALLOWED_ENTITY_TYPES = {'stock_entry', 'stock_output', 'sale', 'money_transaction', 'debt', 'debt_payment', 'correction_request'}


def _entity_redirect(entity_type: str, entity_id: int):
    if entity_type == 'stock_entry':
        return reverse('stock_entry_detail', kwargs={'pk': entity_id})
    if entity_type == 'stock_output':
        return reverse('stock_output_detail', kwargs={'pk': entity_id})
    if entity_type == 'sale':
        return reverse('sale_detail', kwargs={'pk': entity_id})
    if entity_type == 'money_transaction':
        return reverse('money_detail', kwargs={'pk': entity_id})
    if entity_type == 'debt':
        return reverse('debt_detail', kwargs={'pk': entity_id})
    return reverse('document_list')


@login_required
@permission_required('manage_documents')
def document_list(request):
    qs = Attachment.objects.filter(is_deleted=False).select_related('uploaded_by').order_by('-created_at')
    entity_type = request.GET.get('entity_type') or ''
    if entity_type:
        qs = qs.filter(entity_type=entity_type)
    return render(request, 'documents/list.html', {'attachments': qs[:500], 'entity_type': entity_type})


@login_required
@require_POST
@permission_required('manage_documents')
def upload_for_entity(request, entity_type: str, entity_id: int):
    if entity_type not in ALLOWED_ENTITY_TYPES:
        raise Http404('Noma’lum entity type')
    if request.method != 'POST':
        return redirect(_entity_redirect(entity_type, entity_id))
    form = AttachmentForm(request.POST, request.FILES)
    if form.is_valid():
        att = create_attachment(
            entity_type=entity_type,
            entity_id=entity_id,
            uploaded_file=form.cleaned_data['file'],
            document_type=form.cleaned_data.get('document_type') or 'other',
            note=form.cleaned_data.get('note') or '',
            user=request.user,
            source='web',
            required=True,
        )
        AuditLog.objects.create(
            user_id_snapshot=getattr(request.user, 'id', None),
            action='attachment_uploaded', entity_type=entity_type, entity_id=str(entity_id), source='web',
            new_values={'attachment_id': att.id, 'filename': att.filename, 'size': att.file_size},
        )
        messages.success(request, 'Hujjat/fayl muvaffaqiyatli biriktirildi.')
    else:
        messages.error(request, 'Fayl yuklashda xato: ' + '; '.join([f'{k}: {", ".join(v)}' for k, v in form.errors.items()]))
    return redirect(_entity_redirect(entity_type, entity_id))


@login_required
@permission_required('manage_documents')
def download_attachment(request, pk: int):
    att = get_object_or_404(Attachment, pk=pk, is_deleted=False)
    AuditLog.objects.create(
        user_id_snapshot=getattr(request.user, 'id', None),
        action='attachment_downloaded', entity_type=att.entity_type, entity_id=str(att.entity_id), source='web',
        new_values={'attachment_id': att.id, 'filename': att.filename},
    )
    return FileResponse(att.file.open('rb'), as_attachment=False, filename=att.filename)


@login_required
@require_POST
@permission_required('manage_documents')
def delete_attachment(request, pk: int):
    att = get_object_or_404(Attachment, pk=pk, is_deleted=False)
    entity_type, entity_id = att.entity_type, att.entity_id
    if request.method == 'POST':
        att.soft_delete(request.user)
        AuditLog.objects.create(
            user_id_snapshot=getattr(request.user, 'id', None),
            action='attachment_deleted', entity_type=entity_type, entity_id=str(entity_id), source='web',
            old_values={'attachment_id': att.id, 'filename': att.filename},
        )
        messages.warning(request, 'Fayl o‘chirildi, lekin audit tarixi saqlandi.')
    return redirect(_entity_redirect(entity_type, entity_id))
