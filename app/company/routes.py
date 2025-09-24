"""Company routes for authentication and management"""

import os
from datetime import datetime, date
from flask import render_template, redirect, url_for, flash, request, current_app, send_file, abort, jsonify
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.utils import secure_filename

from . import company_bp
from .forms import CompanySignupForm, CompanyLoginForm, InternshipForm, ApplicationReviewForm
from app.models import db, User, CompanyProfile, Internship, InternshipApplication
from app.utils.auth import role_required, company_verified_required
from app.utils.files import save_upload_file


@company_bp.route('/signup', methods=['GET', 'POST'])
def signup():
    """Company registration"""
    if current_user.is_authenticated and current_user.role == 'company':
        if current_user.company_profile and current_user.company_profile.company_verified:
            return redirect(url_for('company.dashboard'))
        else:
            return redirect(url_for('company.verification_pending'))
    
    form = CompanySignupForm()
    if form.validate_on_submit():
        try:
            # Create User account
            user = User(
                name=form.contact_person.data,
                email=form.email.data.lower(),
                role='company'
            )
            user.set_password(form.password.data)
            db.session.add(user)
            db.session.flush()  # Get user.id for file naming
            
            # Handle file uploads
            logo_filename = ""
            document_filename = ""
            
            if form.logo.data:
                logo_filename = save_upload_file(
                    form.logo.data, 
                    'company_logos', 
                    f"company_{user.id}_logo"
                )
            
            if form.registration_document.data:
                document_filename = save_upload_file(
                    form.registration_document.data,
                    'company_docs',
                    f"company_{user.id}_document"
                )
            
            # Create Company Profile
            company_profile = CompanyProfile(
                user_id=user.id,
                company_name=form.company_name.data,
                contact_person=form.contact_person.data,
                designation=form.designation.data,
                phone=form.phone.data,
                website=form.website.data,
                address=form.address.data,
                registration_number=form.registration_number.data,
                logo_filename=logo_filename,
                document_filename=document_filename
            )
            db.session.add(company_profile)
            db.session.commit()
            
            flash('Registration successful! Your account is pending verification. You will be notified once approved.', 'success')
            
            # Auto-login and redirect to pending page
            login_user(user)
            return redirect(url_for('company.verification_pending'))
            
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Company signup error: {str(e)}")
            flash('Registration failed. Please try again.', 'error')
    
    return render_template('company/signup.html', form=form)


@company_bp.route('/login', methods=['GET', 'POST'])
def login():
    """Company login"""
    if current_user.is_authenticated and current_user.role == 'company':
        if current_user.company_profile and current_user.company_profile.company_verified:
            return redirect(url_for('company.dashboard'))
        else:
            return redirect(url_for('company.verification_pending'))
    
    form = CompanyLoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.lower(), role='company').first()
        
        if user and user.check_password(form.password.data):
            login_user(user)
            
            # Check verification status
            if user.company_profile and user.company_profile.company_verified:
                next_page = request.args.get('next')
                flash(f'Welcome back, {user.company_profile.company_name}!', 'success')
                return redirect(next_page) if next_page else redirect(url_for('company.dashboard'))
            else:
                return redirect(url_for('company.verification_pending'))
        else:
            flash('Invalid email or password.', 'error')
    
    return render_template('company/login.html', form=form)


@company_bp.route('/logout')
@login_required
@role_required('company')
def logout():
    """Company logout"""
    logout_user()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('company.login'))


@company_bp.route('/verification-pending')
@login_required
@role_required('company')
def verification_pending():
    """Verification pending page"""
    if current_user.company_profile and current_user.company_profile.company_verified:
        return redirect(url_for('company.dashboard'))
    
    return render_template('company/verification_pending.html')


@company_bp.route('/dashboard')
@login_required
@company_verified_required
def dashboard():
    """Company dashboard"""
    company = current_user.company_profile
    
    # Get statistics
    total_internships = Internship.query.filter_by(company_id=current_user.id).count()
    active_internships = Internship.query.filter_by(company_id=current_user.id, status='active').count()
    
    # Get total applications across all internships
    total_applications = db.session.query(InternshipApplication).join(Internship).filter(
        Internship.company_id == current_user.id
    ).count()
    
    # Get recent internships
    recent_internships = Internship.query.filter_by(company_id=current_user.id).order_by(
        Internship.created_at.desc()
    ).limit(5).all()
    
    # Get recent applications
    recent_applications = db.session.query(InternshipApplication).join(Internship).filter(
        Internship.company_id == current_user.id
    ).order_by(InternshipApplication.applied_at.desc()).limit(10).all()
    
    stats = {
        'total_internships': total_internships,
        'active_internships': active_internships,
        'total_applications': total_applications,
        'pending_applications': db.session.query(InternshipApplication).join(Internship).filter(
            Internship.company_id == current_user.id,
            InternshipApplication.status == 'pending'
        ).count()
    }
    
    return render_template('company/dashboard.html', 
                         company=company, 
                         stats=stats,
                         recent_internships=recent_internships,
                         recent_applications=recent_applications)


@company_bp.route('/internships')
@login_required
@company_verified_required
def internships():
    """List company's internships"""
    page = request.args.get('page', 1, type=int)
    per_page = 10
    
    internships_pagination = Internship.query.filter_by(company_id=current_user.id).order_by(
        Internship.created_at.desc()
    ).paginate(page=page, per_page=per_page, error_out=False)
    
    return render_template('company/internships.html', 
                         internships=internships_pagination.items,
                         pagination=internships_pagination)


@company_bp.route('/internships/add', methods=['GET', 'POST'])
@login_required
@company_verified_required
def add_internship():
    """Add new internship"""
    form = InternshipForm()
    
    if form.validate_on_submit():
        try:
            # Process skills as JSON
            skills_list = [skill.strip() for skill in form.skills_required.data.split(',') if skill.strip()]
            
            internship = Internship(
                company_id=current_user.id,
                title=form.title.data,
                description=form.description.data,
                location=form.location.data,
                work_type=form.work_type.data,
                stipend=form.stipend.data,
                duration=form.duration.data,
                start_date=form.start_date.data,
                end_date=form.end_date.data,
                eligibility=form.eligibility.data,
                qualifications=form.qualifications.data,
                application_deadline=form.application_deadline.data,
                positions_available=form.positions_available.data,
                application_instructions=form.application_instructions.data,
                status=form.status.data,
                featured=form.featured.data
            )
            internship.skills_list = skills_list
            
            db.session.add(internship)
            db.session.commit()
            
            flash('Internship posted successfully!', 'success')
            return redirect(url_for('company.internships'))
            
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Add internship error: {str(e)}")
            flash('Failed to post internship. Please try again.', 'error')
    
    return render_template('company/add_internship.html', form=form)


@company_bp.route('/internships/<int:id>')
@login_required
@company_verified_required
def internship_detail(id):
    """View internship details"""
    internship = Internship.query.filter_by(id=id, company_id=current_user.id).first_or_404()
    
    # Get applications for this internship
    applications = InternshipApplication.query.filter_by(internship_id=id).order_by(
        InternshipApplication.applied_at.desc()
    ).all()
    
    return render_template('company/internship_detail.html', 
                         internship=internship, 
                         applications=applications)


@company_bp.route('/internships/<int:id>/edit', methods=['GET', 'POST'])
@login_required
@company_verified_required
def edit_internship(id):
    """Edit internship"""
    internship = Internship.query.filter_by(id=id, company_id=current_user.id).first_or_404()
    form = InternshipForm(obj=internship)
    
    # Pre-populate skills field
    if internship.skills_list:
        form.skills_required.data = ', '.join(internship.skills_list)
    
    if form.validate_on_submit():
        try:
            # Process skills as JSON
            skills_list = [skill.strip() for skill in form.skills_required.data.split(',') if skill.strip()]
            
            # Update internship
            form.populate_obj(internship)
            internship.skills_list = skills_list
            internship.updated_at = datetime.utcnow()
            
            db.session.commit()
            flash('Internship updated successfully!', 'success')
            return redirect(url_for('company.internship_detail', id=id))
            
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Edit internship error: {str(e)}")
            flash('Failed to update internship. Please try again.', 'error')
    
    return render_template('company/edit_internship.html', form=form, internship=internship)


@company_bp.route('/internships/<int:id>/applications')
@login_required
@company_verified_required
def internship_applications(id):
    """View applications for an internship"""
    internship = Internship.query.filter_by(id=id, company_id=current_user.id).first_or_404()
    
    page = request.args.get('page', 1, type=int)
    status_filter = request.args.get('status', 'all')
    per_page = 20
    
    # Build query based on filter
    query = InternshipApplication.query.filter_by(internship_id=id)
    if status_filter != 'all':
        query = query.filter_by(status=status_filter)
    
    applications_pagination = query.order_by(
        InternshipApplication.applied_at.desc()
    ).paginate(page=page, per_page=per_page, error_out=False)
    
    return render_template('company/internship_applications.html',
                         internship=internship,
                         applications=applications_pagination.items,
                         pagination=applications_pagination,
                         current_filter=status_filter)


@company_bp.route('/applications/<int:id>/review', methods=['GET', 'POST'])
@login_required
@company_verified_required
def review_application(id):
    """Review an application"""
    application = InternshipApplication.query.get_or_404(id)
    
    # Check if this application belongs to company's internship
    if application.internship.company_id != current_user.id:
        abort(403)
    
    form = ApplicationReviewForm(obj=application)
    
    if form.validate_on_submit():
        try:
            application.status = form.status.data
            application.company_notes = form.company_notes.data
            application.reviewed_at = datetime.utcnow()
            application.updated_at = datetime.utcnow()
            
            db.session.commit()
            flash('Application status updated successfully!', 'success')
            return redirect(url_for('company.internship_applications', id=application.internship_id))
            
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Review application error: {str(e)}")
            flash('Failed to update application status.', 'error')
    
    return render_template('company/review_application.html', 
                         application=application, 
                         form=form)


@company_bp.route('/uploads/logos/<filename>')
def uploaded_logo(filename):
    """Serve company logos"""
    try:
        upload_folder = current_app.config.get('UPLOAD_FOLDER', 'static/uploads')
        file_path = os.path.join(upload_folder, 'company_logos', filename)
        
        if not os.path.exists(file_path):
            abort(404)
        
        return send_file(file_path)
    except Exception:
        abort(404)


@company_bp.route('/uploads/docs/<filename>')
@login_required
def uploaded_document(filename):
    """Serve company documents (restricted access)"""
    try:
        # Only company owners and admins can access their documents
        if current_user.role not in ['company', 'admin']:
            abort(403)
        
        # For company users, check if they own this document
        if current_user.role == 'company':
            if not current_user.company_profile or current_user.company_profile.document_filename != filename:
                abort(403)
        
        upload_folder = current_app.config.get('UPLOAD_FOLDER', 'static/uploads')
        file_path = os.path.join(upload_folder, 'company_docs', filename)
        
        if not os.path.exists(file_path):
            abort(404)
        
        return send_file(file_path, as_attachment=True)
    except Exception:
        abort(404)