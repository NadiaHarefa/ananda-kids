"""
Context processors for Ananda Kids project.
These provide global context variables available to all templates.
"""

from orders.models import Notification


def notification_context(request):
    """
    Provide notification context to all templates.
    Includes:
    - notifications: List of latest 10 notifications for authenticated user
    - unread_notifications: Count of unread notifications for authenticated user
    """
    context = {
        'notifications': [],
        'unread_notifications': 0,
    }
    
    if request.user.is_authenticated:
        # Get all notifications for the user, ordered by most recent
        user_notifications = Notification.objects.filter(
            recipient=request.user
        ).order_by('-created_at')
        
        # Add latest 10 notifications to context
        context['notifications'] = user_notifications[:10]
        
        # Count unread notifications
        context['unread_notifications'] = user_notifications.filter(
            is_read=False
        ).count()
    
    return context
