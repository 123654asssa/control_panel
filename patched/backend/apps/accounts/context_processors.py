from .permissions import NAV_SECTIONS, user_has_permission, user_permissions


def permission_context(request):
    user = getattr(request, 'user', None)
    perms = user_permissions(user)
    visible_sections = []
    for title, items in NAV_SECTIONS:
        visible_items = []
        for label, url, perm in items:
            if user_has_permission(user, perm):
                visible_items.append({'label': label, 'url': url, 'permission': perm})
        if visible_items:
            visible_sections.append({'title': title, 'items': visible_items})
    return {
        'cp_user_permissions': perms,
        'cp_nav_sections': visible_sections,
        'cp_has_perm': lambda code: user_has_permission(user, code),
    }
