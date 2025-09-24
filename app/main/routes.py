from flask import render_template, redirect, url_for, flash, request, jsonify, abort, send_from_directory, current_app
from flask_login import login_required, current_user
import os
import json
from pathlib import Path
from datetime import datetime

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
	return render_template("main/internships.html", user=current_user)


@main_bp.route("/recommendations")
@login_required
@require_profile_complete
def recommendations():
	return render_template("main/recommendations.html", user=current_user)


@main_bp.route("/applications")
@login_required
@require_profile_complete
def applications():
	return render_template("main/applications.html", user=current_user)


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
