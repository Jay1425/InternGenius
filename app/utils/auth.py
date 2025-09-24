"""Authentication utilities and role-based decorators"""

from functools import wraps
from flask import abort, redirect, url_for, flash
from flask_login import current_user


def role_required(required_role):
    """Decorator to require specific user role"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                flash("Please log in to access this page.", "error")
                return redirect(url_for("auth.login"))
            
            if current_user.role != required_role:
                flash("Access denied. Insufficient permissions.", "error")
                abort(403)
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator


def company_verified_required(f):
    """Decorator to require verified company status"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            flash("Please log in to access this page.", "error")
            return redirect(url_for("company.login"))
        
        if current_user.role != "company":
            flash("Access denied. Company account required.", "error")
            abort(403)
        
        if not current_user.company_profile or not current_user.company_profile.company_verified:
            flash("Your company account is pending verification.", "warning")
            return redirect(url_for("company.verification_pending"))
        
        return f(*args, **kwargs)
    return decorated_function


def admin_required(f):
    """Decorator to require admin access"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            flash("Please log in to access this page.", "error")
            return redirect(url_for("admin.login"))
        
        if current_user.role != "admin":
            flash("Access denied. Admin privileges required.", "error")
            abort(403)
        
        return f(*args, **kwargs)
    return decorated_function


def student_required(f):
    """Decorator to require student access"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            flash("Please log in to access this page.", "error")
            return redirect(url_for("auth.login"))
        
        if current_user.role != "student":
            flash("Access denied. Student account required.", "error")
            abort(403)
        
        return f(*args, **kwargs)
    return decorated_function