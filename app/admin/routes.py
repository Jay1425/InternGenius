"""Admin routes for system administration"""

from datetime import datetime
from flask import render_template, redirect, url_for, flash, request, current_app, jsonify
from flask_login import login_user, logout_user, login_required, current_user

from . import admin_bp
from .forms import AdminLoginForm, CompanyVerificationForm, UserManagementForm, InternshipModerationForm
from app.models import db, User, CompanyProfile, Internship, InternshipApplication, UserProfile
from app.utils.auth import admin_required


@admin_bp.route('/login', methods=['GET', 'POST'])
def login():
    """Admin login"""
    if current_user.is_authenticated and current_user.role == 'admin':
        return redirect(url_for('admin.dashboard'))
    
    form = AdminLoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.lower(), role='admin').first()
        
        if user and user.check_password(form.password.data):
            login_user(user)
            next_page = request.args.get('next')
            flash(f'Welcome back, {user.name}!', 'success')
            return redirect(next_page) if next_page else redirect(url_for('admin.dashboard'))
        else:
            flash('Invalid admin credentials.', 'error')
    
    return render_template('admin/login.html', form=form)


@admin_bp.route('/logout')
@login_required
@admin_required
def logout():
    """Admin logout"""
    logout_user()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('admin.login'))


@admin_bp.route('/dashboard')
@login_required
@admin_required
def dashboard():
    """Admin dashboard with system overview"""
    # Get system statistics
    stats = {
        'total_users': User.query.count(),
        'total_students': User.query.filter_by(role='student').count(),
        'total_companies': User.query.filter_by(role='company').count(),
        'verified_companies': CompanyProfile.query.filter_by(company_verified=True).count(),
        'pending_companies': CompanyProfile.query.filter_by(company_verified=False).count(),
        'total_internships': Internship.query.count(),
        'active_internships': Internship.query.filter_by(status='active').count(),
        'total_applications': InternshipApplication.query.count(),
        'completed_profiles': UserProfile.query.filter_by(profile_complete=True).count()
    }
    
    # Recent activity
    recent_companies = CompanyProfile.query.order_by(CompanyProfile.created_at.desc()).limit(5).all()
    recent_internships = Internship.query.order_by(Internship.created_at.desc()).limit(5).all()
    recent_users = User.query.filter_by(role='student').order_by(User.created_at.desc()).limit(5).all()
    
    return render_template('admin/dashboard.html', 
                         stats=stats,
                         recent_companies=recent_companies,
                         recent_internships=recent_internships,
                         recent_users=recent_users)


@admin_bp.route('/companies')
@login_required
@admin_required
def companies():
    """List all companies with verification status"""
    page = request.args.get('page', 1, type=int)
    status_filter = request.args.get('status', 'all')
    per_page = 20

    # Counts for tabs
    total_companies = CompanyProfile.query.count()
    pending_count = CompanyProfile.query.filter_by(company_verified=False).count()
    verified_count = CompanyProfile.query.filter_by(company_verified=True).count()
    # If you later add rejected status, adapt here

    # Build query based on filter
    query = CompanyProfile.query
    if status_filter == 'pending':
        query = query.filter_by(company_verified=False)
    elif status_filter == 'verified':
        query = query.filter_by(company_verified=True)
    elif status_filter == 'rejected':
        # Placeholder if rejected logic added (field not currently defined)
        query = query.filter(CompanyProfile.verification_status == 'rejected') if hasattr(CompanyProfile, 'verification_status') else query.filter(db.text('1=0'))

    companies_pagination = query.order_by(CompanyProfile.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )

    return render_template(
        'admin/companies.html',
        companies=companies_pagination.items,
        pagination=companies_pagination,
        current_filter=status_filter,
        pending_count=pending_count,
        verified_count=verified_count,
        total_companies=total_companies
    )


@admin_bp.route('/companies/<int:id>')
@login_required
@admin_required
def company_detail(id):
    """View company details"""
    company = CompanyProfile.query.get_or_404(id)
    
    # Get company's internships
    internships = Internship.query.filter_by(company_id=company.user_id).order_by(
        Internship.created_at.desc()
    ).limit(10).all()
    
    return render_template('admin/company_detail.html', 
                         company=company, 
                         internships=internships)


@admin_bp.route('/companies/<int:id>/verify', methods=['GET', 'POST'])
@login_required
@admin_required
def verify_company(id):
    """Approve (verify) a company or update notes.
    Quick-action forms send only csrf_token + hidden company_verified=y.
    The full form (GET) allows adding notes.
    We NEVER mark a company rejected here (separate /reject endpoint).
    """
    company = CompanyProfile.query.get_or_404(id)
    form = CompanyVerificationForm()

    if form.validate_on_submit():
        try:
            if form.company_verified.data:
                # Approve company
                company.company_verified = True
                if form.verification_notes.data:
                    company.verification_notes = form.verification_notes.data
                company.verified_at = datetime.utcnow()
                company.verified_by = current_user.id
                db.session.commit()
                flash(f'Company {company.company_name} has been approved.', 'success')
            else:
                # Just update notes (still pending)
                if form.verification_notes.data:
                    company.verification_notes = form.verification_notes.data
                    db.session.commit()
                    flash('Verification notes updated (company still pending).', 'info')
                else:
                    flash('No changes made.', 'info')
            return redirect(url_for('admin.companies'))
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Company verification error: {str(e)}")
            flash('Failed to update company verification status.', 'error')

    # Pre-populate form when rendering full page
    form.company_verified.data = company.company_verified
    form.verification_notes.data = company.verification_notes
    return render_template('admin/verify_company.html', company=company, form=form)


@admin_bp.route('/companies/<int:id>/reject', methods=['POST'])
@login_required
@admin_required
def reject_company(id):
    """Explicitly reject a company application.
    Stores a rejection marker inside verification_notes (no schema change).
    """
    company = CompanyProfile.query.get_or_404(id)
    if company.company_verified:
        flash('Cannot reject an already verified company.', 'error')
        return redirect(url_for('admin.company_detail', id=id))
    try:
        # Prefix notes with 'Rejected:' so helper property derives status
        stamp = datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')
        base_note = company.verification_notes or ''
        company.verification_notes = f"Rejected: {base_note}" if not base_note.lower().startswith('rejected:') else base_note
        company.verified_at = None
        company.verified_by = None
        db.session.commit()
        flash(f'Company {company.company_name} has been rejected.', 'info')
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Reject company error: {e}")
        flash('Failed to reject company.', 'error')
    return redirect(url_for('admin.company_detail', id=id))


@admin_bp.route('/companies/<int:id>/notes', methods=['POST'])
@login_required
@admin_required
def update_company_notes(id):
    """Update admin notes (verification_notes alias)."""
    company = CompanyProfile.query.get_or_404(id)
    new_notes = request.form.get('admin_notes', '')
    try:
        # Preserve rejection prefix if present
        if company.verification_status == 'rejected' and not new_notes.lower().startswith('rejected'):
            company.verification_notes = f"Rejected: {new_notes}" if new_notes else 'Rejected'
        else:
            company.verification_notes = new_notes
        db.session.commit()
        flash('Admin notes updated.', 'success')
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Update company notes error: {e}")
        flash('Failed to update notes.', 'error')
    return redirect(url_for('admin.company_detail', id=id))


@admin_bp.route('/internships')
@login_required
@admin_required
def internships():
    """List all internships for moderation"""
    page = request.args.get('page', 1, type=int)
    status_filter = request.args.get('status', 'all')
    per_page = 20
    
    # Build query based on filter
    query = Internship.query
    if status_filter != 'all':
        query = query.filter_by(status=status_filter)
    
    internships_pagination = query.order_by(Internship.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return render_template('admin/internships.html',
                         internships=internships_pagination.items,
                         pagination=internships_pagination,
                         current_filter=status_filter)


@admin_bp.route('/internships/<int:id>')
@login_required
@admin_required
def internship_detail(id):
    """View internship details"""
    internship = Internship.query.get_or_404(id)
    
    # Get applications count
    applications_count = InternshipApplication.query.filter_by(internship_id=id).count()
    
    return render_template('admin/internship_detail.html', 
                         internship=internship, 
                         applications_count=applications_count)


@admin_bp.route('/internships/<int:id>/moderate', methods=['GET', 'POST'])
@login_required
@admin_required
def moderate_internship(id):
    """Moderate internship post"""
    internship = Internship.query.get_or_404(id)
    form = InternshipModerationForm(obj=internship)
    
    if form.validate_on_submit():
        try:
            internship.status = form.status.data
            internship.featured = form.featured.data
            internship.updated_at = datetime.utcnow()
            
            # You could add a moderation log here
            
            db.session.commit()
            flash('Internship status updated successfully.', 'success')
            return redirect(url_for('admin.internships'))
            
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Internship moderation error: {str(e)}")
            flash('Failed to update internship status.', 'error')
    
    return render_template('admin/moderate_internship.html', 
                         internship=internship, 
                         form=form)


@admin_bp.route('/users')
@login_required
@admin_required
def users():
    """List all users"""
    page = request.args.get('page', 1, type=int)
    role_filter = request.args.get('role', 'all')
    per_page = 20
    
    # Build query based on filter
    query = User.query
    if role_filter != 'all':
        query = query.filter_by(role=role_filter)
    
    users_pagination = query.order_by(User.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return render_template('admin/users.html',
                         users=users_pagination.items,
                         pagination=users_pagination,
                         current_filter=role_filter)


@admin_bp.route('/users/<int:id>')
@login_required
@admin_required
def user_detail(id):
    """View user details"""
    user = User.query.get_or_404(id)
    
    # Get additional info based on user role
    additional_info = None
    if user.role == 'company' and user.company_profile:
        additional_info = user.company_profile
    elif user.role == 'student' and user.profile:
        additional_info = user.profile
    
    return render_template('admin/user_detail.html', 
                         user=user, 
                         additional_info=additional_info)


@admin_bp.route('/statistics')
@login_required
@admin_required
def statistics():
    """Detailed system statistics"""
    # User statistics
    user_stats = {
        'total': User.query.count(),
        'students': User.query.filter_by(role='student').count(),
        'companies': User.query.filter_by(role='company').count(),
        'admins': User.query.filter_by(role='admin').count(),
    }
    
    # Company statistics
    company_stats = {
        'total': CompanyProfile.query.count(),
        'verified': CompanyProfile.query.filter_by(company_verified=True).count(),
        'pending': CompanyProfile.query.filter_by(company_verified=False).count(),
    }
    
    # Internship statistics
    internship_stats = {
        'total': Internship.query.count(),
        'active': Internship.query.filter_by(status='active').count(),
        'closed': Internship.query.filter_by(status='closed').count(),
        'draft': Internship.query.filter_by(status='draft').count(),
        'featured': Internship.query.filter_by(featured=True).count(),
    }
    
    # Application statistics
    application_stats = {
        'total': InternshipApplication.query.count(),
        'pending': InternshipApplication.query.filter_by(status='pending').count(),
        'reviewed': InternshipApplication.query.filter_by(status='reviewed').count(),
        'shortlisted': InternshipApplication.query.filter_by(status='shortlisted').count(),
        'selected': InternshipApplication.query.filter_by(status='selected').count(),
        'rejected': InternshipApplication.query.filter_by(status='rejected').count(),
    }
    
    return render_template('admin/statistics.html',
                         user_stats=user_stats,
                         company_stats=company_stats,
                         internship_stats=internship_stats,
                         application_stats=application_stats)


@admin_bp.route('/api/stats')
@login_required
@admin_required
def api_stats():
    """API endpoint for dashboard statistics (for charts/graphs)"""
    stats = {
        'users': {
            'total': User.query.count(),
            'students': User.query.filter_by(role='student').count(),
            'companies': User.query.filter_by(role='company').count(),
        },
        'companies': {
            'verified': CompanyProfile.query.filter_by(company_verified=True).count(),
            'pending': CompanyProfile.query.filter_by(company_verified=False).count(),
        },
        'internships': {
            'active': Internship.query.filter_by(status='active').count(),
            'closed': Internship.query.filter_by(status='closed').count(),
        }
    }
    return jsonify(stats)