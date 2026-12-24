from django import template

register = template.Library()

SERVICE_ICON_MAP = {
    'cleaning': 'bi-stars',
    'electric': 'bi-lightning-charge-fill',
    'plumb': 'bi-droplet-fill',
    'ac': 'bi-snow',
    'air': 'bi-snow',
    'paint': 'bi-brush-fill',
    'appliance': 'bi-tools',
}


@register.filter
def service_icon(service_name):
    """Return a Bootstrap Icons class matching the given service name."""
    name_lower = (service_name or '').lower()
    for keyword, icon_class in SERVICE_ICON_MAP.items():
        if keyword in name_lower:
            return icon_class
    return 'bi-house-check-fill'
