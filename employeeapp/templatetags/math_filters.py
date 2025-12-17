# employeeapp/templatetags/math_filters.py
from django import template

register = template.Library()

@register.filter
def multiply(value, arg):
    """Multiplies the value by the argument"""
    try:
        return float(value) * float(arg)
    except (ValueError, TypeError):
        return 0

@register.filter
def divide(value, arg):
    """Divides the value by the argument"""
    try:
        arg = float(arg)
        if arg != 0:
            return float(value) / arg
        return 0
    except (ValueError, TypeError):
        return 0

@register.filter
def percentage(value, arg):
    """Calculates percentage: (value / arg) * 100"""
    try:
        arg = float(arg)
        if arg != 0:
            return (float(value) / arg) * 100
        return 0
    except (ValueError, TypeError):
        return 0
# Ajoutez cette fonction à math_filters.py
@register.filter
def get_item(dictionary, key):
    """Get item from dictionary"""
    return dictionary.get(key, 0)