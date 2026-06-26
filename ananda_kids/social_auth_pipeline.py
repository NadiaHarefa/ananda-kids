# ananda_kids/social_auth_pipeline.py
"""
Custom pipeline for social authentication (Google OAuth2)
Handles user creation and profile synchronization
"""

from django.contrib.auth import get_user_model

def get_username(strategy, details, user=None, *args, **kwargs):
    """
    Extract username from email for our custom User model
    """
    if user:
        return {'username': user.email}
    
    email = details.get('email', '')
    return {'username': email}


def create_user(strategy, details, user=None, *args, **kwargs):
    """
    Create a new user using email and Google profile data
    """
    if user:
        return {'user': user}
    
    if not details.get('email'):
        return None
    
    email = details.get('email')
    # Prefer the full name fields commonly returned by Google
    full_name = (
        details.get('fullname')
        or details.get('name')
        or (details.get('given_name') and details.get('family_name') and f"{details.get('given_name')} {details.get('family_name')}")
        or details.get('given_name')
        or details.get('first_name')
        or ''
    )
    
    # Check if user already exists
    User = get_user_model()
    
    try:
        user = User.objects.get(email=email)
        return {'user': user}
    except User.DoesNotExist:
        # Create new user
        # create_user accepts password=None which sets an unusable password
        user = User.objects.create_user(email=email, full_name=full_name, password=None)
        return {'user': user}
    except User.MultipleObjectsReturned:
        return None


def update_user_profile(strategy, details, user=None, *args, **kwargs):
    """
    Update user profile with Google data on every login
    """
    if not user:
        return None
    
    # Update full name if it changed
    if details.get('fullname'):
        user.full_name = details.get('fullname')
    elif details.get('first_name'):
        user.full_name = details.get('first_name', '')
        if details.get('last_name'):
            user.full_name += ' ' + details.get('last_name')
    
    user.save()
    return {'user': user}
