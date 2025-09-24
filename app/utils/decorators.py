from functools import wraps
from flask import redirect, url_for, flash
from flask_login import current_user


def require_profile_complete(f):
    """
    Decorator to require users to complete their profile before accessing protected routes.
    
    Redirects incomplete profiles to the appropriate setup step.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # User must be logged in (assume @login_required is also used)
        if not current_user.is_authenticated:
            return redirect(url_for('auth.login'))
        
        # Check if user has a profile
        if not current_user.profile:
            flash("Please complete your profile setup to continue.", "info")
            return redirect(url_for('main.profile_setup_step1'))
        
        # Check if profile is complete
        if not current_user.profile.profile_complete:
            flash("Please complete your profile setup to access this page.", "info")
            step = max(1, min(4, current_user.profile.current_step))
            return redirect(url_for(f'main.profile_setup_step{step}'))
        
        return f(*args, **kwargs)
    return decorated_function


def require_step_access(required_step):
    """
    Decorator to ensure user can only access the step they're currently on or have completed.
    
    Args:
        required_step (int): The step number (1-4) this route requires
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                return redirect(url_for('auth.login'))
            
            if not current_user.profile:
                return redirect(url_for('main.profile_setup_step1'))
            
            profile = current_user.profile
            
            # If profile is complete, allow access to view any step
            if profile.profile_complete:
                return f(*args, **kwargs)
            
            # Otherwise, enforce step order
            if profile.current_step < required_step:
                flash("Please complete the previous steps first.", "warning")
                return redirect(url_for(f'main.profile_setup_step{profile.current_step}'))
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator