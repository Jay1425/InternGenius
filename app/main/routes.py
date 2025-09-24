from flask import render_template, redirect, url_for, flash, request, jsonify, abort, send_from_directory, current_app
from flask_login import login_required, current_user
import os
import json
from pathlib import Path
from datetime import datetime
from sqlalchemy.orm import joinedload

from . import main_bp
from .forms import ProfileEditForm, UploadPhotoForm, UploadResumeForm, UploadCertificateForm, ExperienceForm, EducationForm, AchievementForm
from .profile_forms import PersonalInfoForm, AcademicInfoForm, DocumentsForm, SkillsAboutForm
from .settings_forms import SettingsForm
from ..extensions import db
from ..models import Experience, Education, Achievement
from ..utils.files import (
    allowed_file, save_image, save_generic, delete_existing, file_url, 
    append_certificate, remove_certificate, build_storage_paths,
    validate_file_size
)
from ..utils.decorators import require_profile_complete


@main_bp.route("/")
def landing():
	return render_template("main/landing.html")


@main_bp.route("/dashboard")
@login_required
@require_profile_complete
def dashboard():
	return render_template("main/dashboard.html", user=current_user)


@main_bp.route("/profile")
@login_required
@require_profile_complete
def profile():
	# Ensure a profile exists (backfill for pre-profile users)
	if not current_user.profile:
		from ..extensions import db
		from ..models import UserProfile
		p = UserProfile(user_id=current_user.id)
		db.session.add(p)
		db.session.commit()
	return render_template("main/profile.html", user=current_user, profile=current_user.profile)


# ===== PROFILE SETUP WIZARD ROUTES =====

@main_bp.route("/profile/setup/step1", methods=["GET", "POST"])
@login_required
def profile_setup_step1():
	"""Step 1: Personal Information"""
	# Ensure profile exists
	if not current_user.profile:
		from ..models import UserProfile
		current_user.profile = UserProfile(user_id=current_user.id)
		db.session.add(current_user.profile)
		db.session.commit()
	
	profile = current_user.profile
	form = PersonalInfoForm()
	
	if form.validate_on_submit():
		# Save personal info
		profile.first_name = form.first_name.data.strip()
		profile.middle_name = form.middle_name.data.strip() if form.middle_name.data else ""
		profile.last_name = form.last_name.data.strip()
		profile.date_of_birth = form.date_of_birth.data
		profile.gender = form.gender.data
		profile.phone = form.phone.data.strip()
		
		# Advance to next step
		profile.current_step = 2
		db.session.commit()
		
		flash("Personal information saved successfully!", "success")
		return redirect(url_for('main.profile_setup_step2'))
	
	# Pre-populate form with existing data
	if request.method == 'GET' and profile:
		form.first_name.data = profile.first_name
		form.middle_name.data = profile.middle_name
		form.last_name.data = profile.last_name
		form.date_of_birth.data = profile.date_of_birth
		form.gender.data = profile.gender
		form.phone.data = profile.phone
	
	return render_template('main/profile_step1.html', form=form, user=current_user, current_step=1)


@main_bp.route("/profile/setup/step2", methods=["GET", "POST"])
@login_required
def profile_setup_step2():
	"""Step 2: Academic Information"""
	profile = current_user.profile
	if not profile or profile.current_step < 2:
		flash("Please complete the previous steps first.", "warning")
		return redirect(url_for('main.profile_setup_step1'))
	
	form = AcademicInfoForm()
	
	if form.validate_on_submit():
		# Save academic info
		profile.college = form.college.data.strip()
		profile.degree = form.degree.data.strip()
		profile.year = form.year.data
		profile.cgpa = form.cgpa.data.strip()
		
		# Advance to next step
		profile.current_step = 3
		db.session.commit()
		
		flash("Academic information saved successfully!", "success")
		return redirect(url_for('main.profile_setup_step3'))
	
	# Pre-populate form
	if request.method == 'GET' and profile:
		form.college.data = profile.college
		form.degree.data = profile.degree
		form.year.data = profile.year
		form.cgpa.data = profile.cgpa
	
	return render_template('main/profile_step2.html', form=form, user=current_user, current_step=2)


@main_bp.route("/profile/setup/step3", methods=["GET", "POST"])
@login_required
def profile_setup_step3():
	"""Step 3: Document Upload"""
	profile = current_user.profile
	if not profile or profile.current_step < 3:
		flash("Please complete the previous steps first.", "warning")
		return redirect(url_for('main.profile_setup_step' + str(profile.current_step if profile else 1)))
	
	form = DocumentsForm()
	
	if form.validate_on_submit():
		errors = []
		
		# Handle photo upload
		if form.photo.data:
			if not validate_file_size(form.photo.data, 'photo'):
				errors.append("Photo file size exceeds 2MB limit.")
			else:
				try:
					# Delete old photo if exists
					if profile.photo_filename:
						delete_existing(profile.photo_filename, 'photo')
					
					filename, _ = save_image(form.photo.data, current_user.id, make_thumbnail=True)
					profile.photo_filename = filename
				except Exception as e:
					errors.append(f"Error uploading photo: {str(e)}")
		
		# Handle ID document upload
		if form.id_document.data:
			if not validate_file_size(form.id_document.data, 'id_document'):
				errors.append("ID document file size exceeds 5MB limit.")
			else:
				try:
					# Delete old ID document if exists
					if profile.id_document_filename:
						delete_existing(profile.id_document_filename, 'id_document')
					
					filename = save_generic(form.id_document.data, current_user.id, 'id_document')
					profile.id_document_filename = filename
				except Exception as e:
					errors.append(f"Error uploading ID document: {str(e)}")
		
		# Handle resume upload
		if form.resume.data:
			if not validate_file_size(form.resume.data, 'resume'):
				errors.append("Resume file size exceeds 10MB limit.")
			else:
				try:
					# Delete old resume if exists
					if profile.resume_filename:
						delete_existing(profile.resume_filename, 'resume')
					
					filename = save_generic(form.resume.data, current_user.id, 'resume')
					profile.resume_filename = filename
					profile.resume_uploaded_at = datetime.utcnow()
				except Exception as e:
					errors.append(f"Error uploading resume: {str(e)}")
		
		if errors:
			for error in errors:
				flash(error, "error")
		else:
			# Advance to next step
			profile.current_step = 4
			db.session.commit()
			
			flash("Documents uploaded successfully!", "success")
			return redirect(url_for('main.profile_setup_step4'))
	
	return render_template('main/profile_step3.html', form=form, user=current_user, profile=profile, current_step=3)


@main_bp.route("/profile/setup/step4", methods=["GET", "POST"])
@login_required
def profile_setup_step4():
	"""Step 4: Skills and About - Final Step"""
	profile = current_user.profile
	if not profile or profile.current_step < 4:
		flash("Please complete the previous steps first.", "warning")
		return redirect(url_for('main.profile_setup_step' + str(profile.current_step if profile else 1)))
	
	form = SkillsAboutForm()
	
	if form.validate_on_submit():
		# Process skills as JSON array
		skills_text = form.skills.data.strip()
		skills_list = [skill.strip() for skill in skills_text.split(',') if skill.strip()]
		profile.skills = json.dumps(skills_list)
		
		# Save about text
		profile.about = form.about.data.strip()
		
		# Mark profile as complete
		profile.profile_complete = True
		db.session.commit()
		
		flash("Congratulations! Your profile is now complete.", "success")
		return redirect(url_for('main.dashboard'))
	
	# Pre-populate form
	if request.method == 'GET' and profile:
		# Convert skills from JSON back to comma-separated
		try:
			skills_list = json.loads(profile.skills) if profile.skills else []
			form.skills.data = ', '.join(skills_list)
		except:
			form.skills.data = profile.skills
		form.about.data = profile.about
	
	return render_template('main/profile_step4.html', form=form, user=current_user, current_step=4)


# Utility route to redirect to current step
@main_bp.route("/profile/setup")
@login_required
def profile_setup():
	"""Redirect to the appropriate step based on profile completion"""
	if not current_user.profile:
		return redirect(url_for('main.profile_setup_step1'))
	
	profile = current_user.profile
	if profile.profile_complete:
		return redirect(url_for('main.dashboard'))
	
	# Redirect to current step
	step = max(1, min(4, profile.current_step))
	return redirect(url_for(f'main.profile_setup_step{step}'))


# ===== END PROFILE SETUP WIZARD ROUTES =====


@main_bp.route("/profile/upload-photo", methods=["POST"])
@login_required
def upload_photo():
	if 'photo' not in request.files:
		return _upload_error("No photo part provided." )
	file = request.files['photo']
	if file.filename == '':
		return _upload_error("Empty filename.")
	if not allowed_file(file.filename, 'photo'):
		return _upload_error("Unsupported image format.")
	# Delete old photo
	old = current_user.profile.photo_filename or current_user.profile.avatar
	if old:
		delete_existing(old, 'photo')
	filename, thumb = save_image(file, current_user.id, make_thumbnail=True)
	current_user.profile.photo_filename = filename
	current_user.profile.avatar = filename  # keep legacy field in sync
	db.session.commit()
	url = file_url('photo', filename)
	payload = {"success": True, "filename": filename, "url": url, "thumb": file_url('photo', thumb) if thumb else None}
	if _wants_json():
		return jsonify(payload)
	flash("Photo uploaded.", "success")
	return redirect(url_for('main.profile'))


@main_bp.route("/profile/upload-resume", methods=["POST"])
@login_required
def upload_resume():
	if 'resume' not in request.files:
		return _upload_error("No resume part provided.")
	file = request.files['resume']
	if file.filename == '':
		return _upload_error("Empty filename.")
	if not allowed_file(file.filename, 'resume'):
		return _upload_error("Unsupported resume format.")
	# Delete old resume if present
	if current_user.profile.resume_filename:
		delete_existing(current_user.profile.resume_filename, 'resume')
	new_name = save_generic(file, current_user.id, 'resume')
	current_user.profile.resume_filename = new_name
	current_user.profile.resume = new_name  # legacy
	from datetime import datetime
	current_user.profile.resume_uploaded_at = datetime.utcnow()
	db.session.commit()
	url = file_url('resume', new_name)
	meta = {"success": True, "filename": new_name, "url": url, "uploaded_at": current_user.profile.resume_uploaded_at.isoformat()}
	if _wants_json():
		return jsonify(meta)
	flash("Resume uploaded.", "success")
	return redirect(url_for('main.profile'))


@main_bp.route("/profile/upload-certificate", methods=["POST"])
@login_required
def upload_certificate():
	# Support multiple files
	files = request.files.getlist('certificates') or request.files.getlist('certificate')
	if not files:
		return _upload_error("No certificate files provided.")
	stored = []
	for f in files:
		if not f or f.filename == '':
			continue
		if not allowed_file(f.filename, 'certificate'):
			continue
		new_name = save_generic(f, current_user.id, 'certificate')
		append_certificate(current_user.profile, new_name)
		stored.append(new_name)
	db.session.commit()
	if not stored:
		return _upload_error("No valid certificates uploaded.")
	payload = {"success": True, "filenames": stored, "urls": [file_url('certificate', s) for s in stored]}
	if _wants_json():
		return jsonify(payload)
	flash(f"Uploaded {len(stored)} certificate(s).", "success")
	return redirect(url_for('main.profile'))


@main_bp.route('/profile/certificate/<filename>', methods=['DELETE'])
@login_required
def delete_certificate(filename):
	# Ownership enforced by current_user only referencing own profile
	if filename not in current_user.profile.certificates:
		abort(404)
	remove_certificate(current_user.profile, filename)
	delete_existing(filename, 'certificate')
	db.session.commit()
	return jsonify({"success": True, "removed": filename})


@main_bp.route('/uploads/photos/<filename>')
def serve_photo(filename):  # public access acceptable for avatars
	photos_dir, _, _, _ = build_storage_paths()
	return send_from_directory(photos_dir, filename)


@main_bp.route('/uploads/resumes/<filename>')
@login_required
def serve_resume(filename):
	# Only owner can download their resume (simple policy) - iterate to find if belongs to user
	profile = current_user.profile
	if not profile or profile.resume_filename != filename:
		abort(403)
	_, resumes_dir, _, _ = build_storage_paths()
	return send_from_directory(resumes_dir, filename, as_attachment=True)


@main_bp.route('/uploads/certificates/<filename>')
@login_required
def serve_certificate(filename):
	profile = current_user.profile
	if not profile or filename not in profile.certificates:
		abort(403)
	_, _, certs_dir, _ = build_storage_paths()
	return send_from_directory(certs_dir, filename)


@main_bp.route('/uploads/id_documents/<filename>')
@login_required
def serve_id_document(filename):
	"""Serve ID documents - only owner can access"""
	profile = current_user.profile
	if not profile or profile.id_document_filename != filename:
		abort(403)
	_, _, _, ids_dir = build_storage_paths()
	return send_from_directory(ids_dir, filename)
	_, _, certs_dir = build_storage_paths()
	return send_from_directory(certs_dir, filename)


def _wants_json():
	return request.accept_mimetypes.best == 'application/json' or request.is_json or request.headers.get('X-Requested-With') == 'XMLHttpRequest'


def _upload_error(message: str):
	if _wants_json():
		return jsonify({"success": False, "error": message}), 400
	flash(message, 'error')
	return redirect(url_for('main.profile'))


@main_bp.route("/profile/edit", methods=["GET", "POST"])
@login_required
def edit_profile():
	# Ensure profile exists
	if not current_user.profile:
		from ..models import UserProfile
		p = UserProfile(user_id=current_user.id)
		db.session.add(p)
		db.session.commit()

	profile = current_user.profile
	form = ProfileEditForm(obj=profile)

	if form.validate_on_submit():
		# Update user basic info
		if form.name.data:
			current_user.name = form.name.data.strip()
		if form.email.data:
			current_user.email = form.email.data.strip()
		
		# Update new personal information fields
		if form.first_name.data:
			profile.first_name = form.first_name.data.strip()
		if form.middle_name.data:
			profile.middle_name = form.middle_name.data.strip()
		if form.last_name.data:
			profile.last_name = form.last_name.data.strip()
		if form.date_of_birth.data:
			profile.date_of_birth = form.date_of_birth.data
		if form.gender.data:
			profile.gender = form.gender.data
		if form.phone.data:
			profile.phone = form.phone.data.strip()
			
		# Update academic information
		if form.college.data:
			profile.college = form.college.data.strip()
		if form.degree.data:
			profile.degree = form.degree.data.strip()
		if form.year.data:
			profile.year = form.year.data
		if form.cgpa.data:
			profile.cgpa = form.cgpa.data.strip()
		
		# Update legacy profile fields
		profile.bio = form.bio.data.strip() if form.bio.data else ""
		profile.location = form.location.data.strip() if form.location.data else ""
		profile.linkedin_url = form.linkedin_url.data.strip() if form.linkedin_url.data else ""
		profile.github_url = form.github_url.data.strip() if form.github_url.data else ""

		# Normalize comma separated lists
		def normalize_list(raw):
			if not raw:
				return ""
			parts = [p.strip() for p in raw.split(",") if p.strip()]
			# Deduplicate preserving order
			seen = set()
			ordered = []
			for item in parts:
				if item.lower() not in seen:
					seen.add(item.lower())
					ordered.append(item)
			return ", ".join(ordered)

		profile.skills = normalize_list(form.skills.data) if form.skills.data else ""
		profile.interests = normalize_list(form.interests.data) if form.interests.data else ""

		db.session.commit()
		flash("Profile updated successfully.", "success")
		return redirect(url_for("main.profile"))

	# Pre-populate form fields for GET request
	if request.method == "GET":
		form.name.data = current_user.name
		form.email.data = current_user.email
		form.first_name.data = profile.first_name
		form.middle_name.data = profile.middle_name
		form.last_name.data = profile.last_name
		form.date_of_birth.data = profile.date_of_birth
		form.gender.data = profile.gender
		form.phone.data = profile.phone
		form.college.data = profile.college
		form.degree.data = profile.degree
		form.year.data = profile.year
		form.cgpa.data = profile.cgpa
		form.skills.data = profile.skills
		form.interests.data = profile.interests
		form.bio.data = profile.bio
		form.location.data = profile.location
		form.linkedin_url.data = profile.linkedin_url
		form.github_url.data = profile.github_url

	return render_template("main/profile_edit.html", form=form, profile=profile, user=current_user)


@main_bp.route("/internships")
@login_required
@require_profile_complete
def internships():
	"""Student internships listing with filtering and search"""
	from ..models import Internship, CompanyProfile, InternshipApplication
	from sqlalchemy import or_, and_, func
	from datetime import date
	
	# Get query parameters
	page = request.args.get('page', 1, type=int)
	q = request.args.get('q', '').strip()
	location = request.args.get('location', '').strip()
	duration = request.args.get('duration', '').strip()
	stipend = request.args.get('stipend', '').strip()
	sort = request.args.get('sort', 'latest').strip()
	per_page = 12
	
	# Base query - only active internships with future deadlines.
	# Explicit joins to avoid AmbiguousForeignKeysError (User has multiple FKs to CompanyProfile through user_id relationships elsewhere)
	from ..models import User
	query = Internship.query.join(
		User, Internship.company_id == User.id
	).join(
		CompanyProfile, CompanyProfile.user_id == User.id
	).filter(
		Internship.status == 'active',
		Internship.application_deadline >= date.today(),
		CompanyProfile.company_verified == True
	)
	
	# Apply search filter
	if q:
		query = query.filter(
			or_(
				Internship.title.ilike(f'%{q}%'),
				Internship.description.ilike(f'%{q}%'),
				CompanyProfile.company_name.ilike(f'%{q}%')
			)
		)
	
	# Apply location filter
	if location:
		query = query.filter(Internship.location.ilike(f'%{location}%'))
	
	# Apply duration filter
	if duration:
		query = query.filter(Internship.duration.ilike(f'%{duration}%'))
	
	# Apply stipend filter (rough categorization)
	if stipend in ['low', 'mid', 'high']:
		stipend_conditions = []
		if stipend == 'low':
			# Look for numbers < 10000 or "unpaid"
			stipend_conditions.append(Internship.stipend.ilike('%unpaid%'))
			stipend_conditions.append(and_(
				Internship.stipend.regexp_match(r'[0-9]+'),
				func.cast(func.regexp_replace(Internship.stipend, r'[^0-9]', '', 'g'), db.Integer) < 10000
			))
		elif stipend == 'mid':
			# 10k-25k range
			stipend_conditions.append(and_(
				Internship.stipend.regexp_match(r'[0-9]+'),
				func.cast(func.regexp_replace(Internship.stipend, r'[^0-9]', '', 'g'), db.Integer) >= 10000,
				func.cast(func.regexp_replace(Internship.stipend, r'[^0-9]', '', 'g'), db.Integer) <= 25000
			))
		elif stipend == 'high':
			# >25k
			stipend_conditions.append(and_(
				Internship.stipend.regexp_match(r'[0-9]+'),
				func.cast(func.regexp_replace(Internship.stipend, r'[^0-9]', '', 'g'), db.Integer) > 25000
			))
		if stipend_conditions:
			query = query.filter(or_(*stipend_conditions))
	
	# Apply sorting
	if sort == 'deadline':
		query = query.order_by(Internship.application_deadline.asc())
	elif sort == 'stipend':
		# Sort by stipend (put unpaid last, then by numeric value desc)
		query = query.order_by(
			Internship.stipend.ilike('%unpaid%').asc(),
			func.cast(func.regexp_replace(Internship.stipend, r'[^0-9]', '', 'g'), db.Integer).desc().nullslast()
		)
	else:  # latest
		query = query.order_by(Internship.created_at.desc())
	
	# Paginate results
	pagination = query.paginate(page=page, per_page=per_page, error_out=False)
	internships = pagination.items
	
	# Get list of internship IDs this student has already applied to
	applied_ids = set()
	if current_user.role == 'student':
		applied_applications = InternshipApplication.query.filter_by(
			student_id=current_user.id
		).all()
		applied_ids = {app.internship_id for app in applied_applications}
	
	return render_template("main/internships.html", 
		user=current_user,
		internships=internships,
		pagination=pagination,
		applied_ids=applied_ids,
		q=q,
		location=location,
		duration=duration,
		stipend=stipend,
		sort=sort
	)


@main_bp.route("/internships/data")
@login_required
@require_profile_complete
def internships_data():
	"""JSON endpoint for dynamic internships updates"""
	from ..models import Internship, CompanyProfile, InternshipApplication
	from sqlalchemy import or_, and_, func
	from datetime import date
	
	# Get query parameters (same as main route)
	q = request.args.get('q', '').strip()
	location = request.args.get('location', '').strip()
	duration = request.args.get('duration', '').strip()
	stipend = request.args.get('stipend', '').strip()
	sort = request.args.get('sort', 'latest').strip()
	limit = request.args.get('limit', 50, type=int)
	
	# Same query logic as main route but return JSON
	from ..models import User
	query = Internship.query.join(
		User, Internship.company_id == User.id
	).join(
		CompanyProfile, CompanyProfile.user_id == User.id
	).filter(
		Internship.status == 'active',
		Internship.application_deadline >= date.today(),
		CompanyProfile.company_verified == True
	)
	
	# Apply filters (same logic)
	if q:
		query = query.filter(
			or_(
				Internship.title.ilike(f'%{q}%'),
				Internship.description.ilike(f'%{q}%'),
				CompanyProfile.company_name.ilike(f'%{q}%')
			)
		)
	if location:
		query = query.filter(Internship.location.ilike(f'%{location}%'))
	if duration:
		query = query.filter(Internship.duration.ilike(f'%{duration}%'))
	
	# Apply sorting
	if sort == 'deadline':
		query = query.order_by(Internship.application_deadline.asc())
	elif sort == 'stipend':
		query = query.order_by(
			Internship.stipend.ilike('%unpaid%').asc(),
			func.cast(func.regexp_replace(Internship.stipend, r'[^0-9]', '', 'g'), db.Integer).desc().nullslast()
		)
	else:
		query = query.order_by(Internship.created_at.desc())
	
	internships = query.limit(limit).all()
	
	# Convert to JSON
	data = []
	for it in internships:
		data.append({
			'id': it.id,
			'title': it.title,
			'company_name': it.company.company_profile.company_name if it.company and it.company.company_profile else it.company.name,
			'location': it.location,
			'duration': it.duration,
			'stipend': it.stipend or '—',
			'deadline': it.application_deadline.strftime('%b %d, %Y'),
			'work_type': it.work_type.capitalize(),
			'description_preview': it.description[:220] + ('...' if len(it.description) > 220 else ''),
			'skills': it.skills_list[:8],
			'created_at': it.created_at.isoformat()
		})
	
	return jsonify({
		'success': True,
		'internships': data,
		'total': len(data)
	})


@main_bp.route("/internships/<int:id>")
@login_required  
@require_profile_complete
def internship_detail(id):
	"""View detailed internship information"""
	from ..models import Internship, InternshipApplication
	
	internship = Internship.query.get_or_404(id)
	
	# Check if internship is accessible (active, verified company)
	if internship.status != 'active' or not internship.company.company_profile.company_verified:
		flash("This internship is no longer available.", "info")
		return redirect(url_for('main.internships'))
	
	# Check if current user has already applied
	existing_application = None
	if current_user.role == 'student':
		existing_application = InternshipApplication.query.filter_by(
			internship_id=id,
			student_id=current_user.id
		).first()
	
	# Get company profile for display
	company = internship.company.company_profile
	company_user = internship.company
	
	return render_template("main/internship_detail.html",
		user=current_user,
		internship=internship,
		company=company,
		company_user=company_user,
		existing_application=existing_application
	)


@main_bp.route("/internships/<int:id>/apply", methods=["POST"])
@login_required
@require_profile_complete  
def apply_internship(id):
	"""Apply to an internship"""
	from ..models import Internship, InternshipApplication
	from datetime import date
	
	# Only students can apply
	if current_user.role != 'student':
		flash("Only students can apply to internships.", "error")
		return redirect(url_for('main.internship_detail', id=id))
	
	internship = Internship.query.get_or_404(id)
	
	# Check if internship is still accepting applications
	if internship.status != 'active':
		flash("This internship is no longer active.", "error")
		return redirect(url_for('main.internship_detail', id=id))
	
	if internship.application_deadline < date.today():
		flash("The application deadline has passed.", "error")
		return redirect(url_for('main.internship_detail', id=id))
	
	# Check if company is verified
	if not internship.company.company_profile.company_verified:
		flash("This company is not yet verified.", "error")
		return redirect(url_for('main.internship_detail', id=id))
	
	# Check if user has already applied
	existing_application = InternshipApplication.query.filter_by(
		internship_id=id,
		student_id=current_user.id
	).first()
	
	if existing_application:
		flash("You have already applied to this internship.", "info")
		return redirect(url_for('main.internship_detail', id=id))
	
	# Create application
	try:
		application = InternshipApplication(
			internship_id=id,
			student_id=current_user.id,
			cover_letter="",  # Can be extended later
			status='pending'
		)
		db.session.add(application)
		db.session.commit()
		
		flash(f"Successfully applied to {internship.title}! You can track your application status in the Applications section.", "success")
		return redirect(url_for('main.applications'))
		
	except Exception as e:
		db.session.rollback()
		current_app.logger.error(f"Application error: {str(e)}")
		flash("There was an error submitting your application. Please try again.", "error")
		return redirect(url_for('main.internship_detail', id=id))


@main_bp.route("/applications")
@login_required
@require_profile_complete
def applications():
	"""View student's internship applications"""
	from ..models import InternshipApplication, Internship, User, CompanyProfile
	
	# Only students can view applications
	if current_user.role != 'student':
		flash("Access denied.", "error") 
		return redirect(url_for('main.dashboard'))
	
	page = request.args.get('page', 1, type=int)
	per_page = 20
	search = request.args.get('q', '', type=str).strip()
	status_filter = request.args.get('status', '', type=str).strip().lower()
	sort = request.args.get('sort', 'applied_desc', type=str)

	# Base query: applications for this student
	applications_query = InternshipApplication.query.filter_by(student_id=current_user.id).join(
		Internship, Internship.id == InternshipApplication.internship_id
	).join(
		User, User.id == Internship.company_id
	).join(
		CompanyProfile, CompanyProfile.user_id == User.id
	).options(
		joinedload(InternshipApplication.internship)
			.joinedload(Internship.company)
			.joinedload(User.company_profile)
	).order_by(InternshipApplication.applied_at.desc())

	if search:
		# Filter by internship title or company name (case-insensitive)
		search_like = f"%{search.lower()}%"
		from sqlalchemy import or_, func
		applications_query = applications_query.filter(
			or_(
				func.lower(Internship.title).like(search_like),
				func.lower(CompanyProfile.company_name).like(search_like)
			)
		)

	valid_statuses = {'pending','reviewed','shortlisted','selected','rejected'}
	if status_filter and status_filter in valid_statuses:
		applications_query = applications_query.filter(InternshipApplication.status == status_filter)

		# Sorting logic
		if sort == 'applied_asc':
			applications_query = applications_query.order_by(InternshipApplication.applied_at.asc())
		elif sort == 'applied_desc':
			applications_query = applications_query.order_by(InternshipApplication.applied_at.desc())
		elif sort == 'status':
			applications_query = applications_query.order_by(InternshipApplication.status.asc(), InternshipApplication.applied_at.desc())
		elif sort in ('stipend_desc','stipend_asc'):
			# Attempt to sort by numeric stipend if pattern matches (extract digits)
			from sqlalchemy import func, cast, Integer
			stipend_numeric = func.nullif(func.regexp_replace(Internship.stipend, '[^0-9]', '', 'g'), '') if hasattr(func, 'regexp_replace') else None
			if stipend_numeric is not None:
				if sort == 'stipend_desc':
					applications_query = applications_query.order_by(cast(stipend_numeric, Integer).desc().nullslast(), InternshipApplication.applied_at.desc())
				else:
					applications_query = applications_query.order_by(cast(stipend_numeric, Integer).asc().nullsfirst(), InternshipApplication.applied_at.desc())
			else:
				# Fallback alphabetical stipend string ordering
				if sort == 'stipend_desc':
					applications_query = applications_query.order_by(Internship.stipend.desc().nullslast())
				else:
					applications_query = applications_query.order_by(Internship.stipend.asc().nullsfirst())
		else:
			applications_query = applications_query.order_by(InternshipApplication.applied_at.desc())

	applications_pagination = applications_query.paginate(page=page, per_page=per_page, error_out=False)
	
	applications = applications_pagination.items
	
	# Calculate stats for display
	stats = {
		'total': InternshipApplication.query.filter_by(student_id=current_user.id).count(),
		'pending': InternshipApplication.query.filter_by(student_id=current_user.id, status='pending').count(),
		'reviewed': InternshipApplication.query.filter_by(student_id=current_user.id, status='reviewed').count(),
		'shortlisted': InternshipApplication.query.filter_by(student_id=current_user.id, status='shortlisted').count(),
		'selected': InternshipApplication.query.filter_by(student_id=current_user.id, status='selected').count(),
		'rejected': InternshipApplication.query.filter_by(student_id=current_user.id, status='rejected').count(),
	}
	
	return render_template("main/applications.html",
		user=current_user,
		applications=applications,
		pagination=applications_pagination,
		stats=stats
	)


@main_bp.route("/applications/data")
@login_required
@require_profile_complete
def applications_data():
	"""JSON feed for student's internship applications (for dynamic updates)"""
	if current_user.role != 'student':
		return jsonify({'error': 'forbidden'}), 403
	from ..models import InternshipApplication, Internship, User, CompanyProfile
	page = request.args.get('page', 1, type=int)
	per_page = request.args.get('per_page', 20, type=int)
	search = request.args.get('q', '', type=str).strip()
	status_filter = request.args.get('status', '', type=str).strip().lower()
	sort = request.args.get('sort', 'applied_desc', type=str)

	query = InternshipApplication.query.filter_by(student_id=current_user.id).join(
		Internship, Internship.id == InternshipApplication.internship_id
	).join(
		User, User.id == Internship.company_id
	).join(
		CompanyProfile, CompanyProfile.user_id == User.id
	)

	from sqlalchemy import or_, func, cast, Integer
	if search:
		like = f"%{search.lower()}%"
		query = query.filter(or_(func.lower(Internship.title).like(like), func.lower(CompanyProfile.company_name).like(like)))

	if status_filter in {'pending','reviewed','shortlisted','selected','rejected'}:
		query = query.filter(InternshipApplication.status == status_filter)

	# Sorting
	if sort == 'applied_asc':
		query = query.order_by(InternshipApplication.applied_at.asc())
	elif sort == 'applied_desc':
		query = query.order_by(InternshipApplication.applied_at.desc())
	elif sort == 'status':
		query = query.order_by(InternshipApplication.status.asc(), InternshipApplication.applied_at.desc())
	elif sort in ('stipend_desc','stipend_asc'):
		stipend_numeric = func.nullif(func.regexp_replace(Internship.stipend, '[^0-9]', '', 'g'), '') if hasattr(func, 'regexp_replace') else None
		if stipend_numeric is not None:
			if sort == 'stipend_desc':
				query = query.order_by(cast(stipend_numeric, Integer).desc().nullslast())
			else:
				query = query.order_by(cast(stipend_numeric, Integer).asc().nullsfirst())
		else:
			query = query.order_by(Internship.stipend.desc() if sort=='stipend_desc' else Internship.stipend.asc())
	else:
		query = query.order_by(InternshipApplication.applied_at.desc())

	pagination = query.paginate(page=page, per_page=per_page, error_out=False)

	items = []
	for app in pagination.items:
		internship = app.internship
		company_profile = internship.company.company_profile if internship and internship.company else None
		items.append({
			'id': app.id,
			'internship_id': internship.id if internship else None,
			'internship_title': internship.title if internship else None,
			'company_name': company_profile.company_name if company_profile else None,
			'logo_url': url_for('company.uploaded_logo', filename=company_profile.logo_url) if company_profile and company_profile.logo_url else None,
			'applied_at': app.applied_at.isoformat() if app.applied_at else None,
			'status': app.status,
			'stipend': internship.stipend if internship else None
		})

	# Stats (respecting filters except status for granular counts?) keep overall + status breakdown
	base = InternshipApplication.query.filter_by(student_id=current_user.id)
	stats = {
		'total': base.count(),
		'pending': base.filter_by(status='pending').count(),
		'reviewed': base.filter_by(status='reviewed').count(),
		'shortlisted': base.filter_by(status='shortlisted').count(),
		'selected': base.filter_by(status='selected').count(),
		'rejected': base.filter_by(status='rejected').count(),
	}

	return jsonify({
		'applications': items,
		'pagination': {
			'page': pagination.page,
			'pages': pagination.pages,
			'per_page': pagination.per_page,
			'total': pagination.total
		},
		'stats': stats,
		'filters': {
			'q': search,
			'status': status_filter,
			'sort': sort
		}
	})


@main_bp.route("/recommendations")
@login_required
@require_profile_complete
def recommendations():
	"""AI-powered internship recommendations for students"""
	from ..models import Internship, CompanyProfile
	from datetime import date
	
	# Get active internships that match user's profile/interests
	# This is a placeholder - can be enhanced with ML recommendations
	from ..models import User
	suggestions = Internship.query.join(
		User, Internship.company_id == User.id
	).join(
		CompanyProfile, CompanyProfile.user_id == User.id
	).filter(
		Internship.status == 'active',
		Internship.application_deadline >= date.today(),
		CompanyProfile.company_verified == True
	).order_by(Internship.created_at.desc()).limit(6).all()
	
	return render_template("main/recommendations.html", 
		user=current_user,
		suggestions=suggestions
	)


@main_bp.route("/settings", methods=["GET", "POST"])
@login_required
@require_profile_complete
def settings():
	# Ensure settings exist
	if not current_user.settings:
		from ..models import UserSettings
		s = UserSettings(user_id=current_user.id)
		db.session.add(s)
		db.session.commit()
	settings_obj = current_user.settings
	form = SettingsForm(obj=settings_obj)
	if form.validate_on_submit():
		settings_obj.theme = form.theme.data
		settings_obj.recommendation_frequency = form.recommendation_frequency.data
		settings_obj.notify_recommendations = bool(form.notify_recommendations.data)
		settings_obj.notify_product_updates = bool(form.notify_product_updates.data)
		db.session.commit()
		flash("Settings saved.", "success")
		return redirect(url_for("main.settings"))
	return render_template("main/settings.html", form=form, settings=settings_obj, user=current_user)


# ===== EXPERIENCE MANAGEMENT ROUTES =====

@main_bp.route("/experience/add", methods=["GET", "POST"])
@login_required
def add_experience():
	form = ExperienceForm()
	if form.validate_on_submit():
		experience = Experience(
			user_id=current_user.id,
			title=form.title.data.strip(),
			company=form.company.data.strip(),
			location=form.location.data.strip() if form.location.data else "",
			experience_type=form.experience_type.data,
			start_date=form.start_date.data,
			end_date=form.end_date.data if not form.is_current.data else None,
			is_current=form.is_current.data,
			description=form.description.data.strip() if form.description.data else ""
		)
		db.session.add(experience)
		db.session.commit()
		flash("Experience added successfully!", "success")
		return redirect(url_for('main.profile'))
	
	return render_template("main/add_experience.html", form=form, user=current_user)


@main_bp.route("/experience/<int:id>/edit", methods=["GET", "POST"])
@login_required
def edit_experience(id):
	experience = Experience.query.filter_by(id=id, user_id=current_user.id).first_or_404()
	form = ExperienceForm(obj=experience)
	
	if form.validate_on_submit():
		experience.title = form.title.data.strip()
		experience.company = form.company.data.strip()
		experience.location = form.location.data.strip() if form.location.data else ""
		experience.experience_type = form.experience_type.data
		experience.start_date = form.start_date.data
		experience.end_date = form.end_date.data if not form.is_current.data else None
		experience.is_current = form.is_current.data
		experience.description = form.description.data.strip() if form.description.data else ""
		db.session.commit()
		flash("Experience updated successfully!", "success")
		return redirect(url_for('main.profile'))
	
	return render_template("main/edit_experience.html", form=form, experience=experience, user=current_user)


@main_bp.route("/experience/<int:id>/delete", methods=["POST"])
@login_required
def delete_experience(id):
	experience = Experience.query.filter_by(id=id, user_id=current_user.id).first_or_404()
	db.session.delete(experience)
	db.session.commit()
	flash("Experience deleted successfully!", "success")
	return redirect(url_for('main.profile'))


# ===== EDUCATION MANAGEMENT ROUTES =====

@main_bp.route("/education/add", methods=["GET", "POST"])
@login_required
def add_education():
	form = EducationForm()
	if form.validate_on_submit():
		education = Education(
			user_id=current_user.id,
			institution=form.institution.data.strip(),
			degree=form.degree.data.strip(),
			field_of_study=form.field_of_study.data.strip() if form.field_of_study.data else "",
			start_year=form.start_year.data,
			end_year=form.end_year.data if not form.is_current.data else None,
			is_current=form.is_current.data,
			grade=form.grade.data.strip() if form.grade.data else ""
		)
		db.session.add(education)
		db.session.commit()
		flash("Education added successfully!", "success")
		return redirect(url_for('main.profile'))
	
	return render_template("main/add_education.html", form=form, user=current_user)


@main_bp.route("/education/<int:id>/edit", methods=["GET", "POST"])
@login_required
def edit_education(id):
	education = Education.query.filter_by(id=id, user_id=current_user.id).first_or_404()
	form = EducationForm(obj=education)
	
	if form.validate_on_submit():
		education.institution = form.institution.data.strip()
		education.degree = form.degree.data.strip()
		education.field_of_study = form.field_of_study.data.strip() if form.field_of_study.data else ""
		education.start_year = form.start_year.data
		education.end_year = form.end_year.data if not form.is_current.data else None
		education.is_current = form.is_current.data
		education.grade = form.grade.data.strip() if form.grade.data else ""
		db.session.commit()
		flash("Education updated successfully!", "success")
		return redirect(url_for('main.profile'))
	
	return render_template("main/edit_education.html", form=form, education=education, user=current_user)


@main_bp.route("/education/<int:id>/delete", methods=["POST"])
@login_required
def delete_education(id):
	education = Education.query.filter_by(id=id, user_id=current_user.id).first_or_404()
	db.session.delete(education)
	db.session.commit()
	flash("Education deleted successfully!", "success")
	return redirect(url_for('main.profile'))


# ===== ACHIEVEMENT MANAGEMENT ROUTES =====

@main_bp.route("/achievement/add", methods=["GET", "POST"])
@login_required
def add_achievement():
	form = AchievementForm()
	if form.validate_on_submit():
		achievement = Achievement(
			user_id=current_user.id,
			title=form.title.data.strip(),
			description=form.description.data.strip() if form.description.data else "",
			issuer=form.issuer.data.strip() if form.issuer.data else "",
			date_received=form.date_received.data
		)
		db.session.add(achievement)
		db.session.commit()
		flash("Achievement added successfully!", "success")
		return redirect(url_for('main.profile'))
	
	return render_template("main/add_achievement.html", form=form, user=current_user)


@main_bp.route("/achievement/<int:id>/edit", methods=["GET", "POST"])
@login_required
def edit_achievement(id):
	achievement = Achievement.query.filter_by(id=id, user_id=current_user.id).first_or_404()
	form = AchievementForm(obj=achievement)
	
	if form.validate_on_submit():
		achievement.title = form.title.data.strip()
		achievement.description = form.description.data.strip() if form.description.data else ""
		achievement.issuer = form.issuer.data.strip() if form.issuer.data else ""
		achievement.date_received = form.date_received.data
		db.session.commit()
		flash("Achievement updated successfully!", "success")
		return redirect(url_for('main.profile'))
	
	return render_template("main/edit_achievement.html", form=form, achievement=achievement, user=current_user)


@main_bp.route("/achievement/<int:id>/delete", methods=["POST"])
@login_required  
def delete_achievement(id):
	achievement = Achievement.query.filter_by(id=id, user_id=current_user.id).first_or_404()
	db.session.delete(achievement)
	db.session.commit()
	flash("Achievement deleted successfully!", "success")
	return redirect(url_for('main.profile'))
