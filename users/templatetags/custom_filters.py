from django import template

register = template.Library()

@register.filter(name='split')
def split(value, delimiter=' '):
    if value is None:
        return []
    try:
        value = str(value)
    except Exception:
        return []
    if delimiter == '':
        return list(value)
    return value.split(delimiter)


@register.filter(name='mul')
def mul(value, arg):
    """Multiply two numbers."""
    try:
        return float(value) * float(arg)
    except (ValueError, TypeError):
        return 0


@register.filter(name='key')
def key(value, arg):
    """Lookup a dictionary key, casting numeric string keys to int."""
    if value is None:
        return ''
    try:
        if isinstance(arg, str) and arg.isdigit():
            arg = int(arg)
        if isinstance(value, dict):
            return value.get(arg, '')
        return getattr(value, arg, '')
    except Exception:
        return ''
