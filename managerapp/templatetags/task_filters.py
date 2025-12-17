from django import template

register = template.Library()

@register.filter
def unassigned_tasks_count(tasks):
    """Count unassigned tasks"""
    return tasks.filter(assignee__isnull=True).count()

@register.filter
def assigned_tasks_count(tasks):
    """Count assigned tasks"""
    return tasks.filter(assignee__isnull=False).count()

@register.filter
def tasks_by_status(tasks, status):
    """Filter tasks by status"""
    return tasks.filter(status=status).count()

@register.filter
def tasks_by_priority(tasks, priority):
    """Filter tasks by priority"""
    return tasks.filter(priority=priority).count()

@register.filter
def format_duration(seconds):
    """Format duration in seconds to readable format"""
    if not seconds:
        return "0h"
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    if hours and minutes:
        return f"{hours}h {minutes}m"
    elif hours:
        return f"{hours}h"
    else:
        return f"{minutes}m"