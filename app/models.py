from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin

from .extensions import db, login_manager


class User(UserMixin, db.Model):
	id = db.Column(db.Integer, primary_key=True)
	name = db.Column(db.String(120), nullable=False)
	email = db.Column(db.String(255), unique=True, nullable=False, index=True)
	password_hash = db.Column(db.String(255), nullable=False)
	role = db.Column(db.String(20), default="student", nullable=False)  # student, company, admin
	created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

	# One-to-one relationship
	profile = db.relationship(
		"UserProfile", back_populates="user", uselist=False, cascade="all, delete-orphan"
	)
	settings = db.relationship(
		"UserSettings", back_populates="user", uselist=False, cascade="all, delete-orphan"
	)
	company_profile = db.relationship(
		"CompanyProfile", back_populates="user", uselist=False, cascade="all, delete-orphan",
		foreign_keys="CompanyProfile.user_id"
	)
	
	# One-to-many relationships for profile data
	experiences = db.relationship(
		"Experience", back_populates="user", cascade="all, delete-orphan"
	)
	education = db.relationship(
		"Education", back_populates="user", cascade="all, delete-orphan"
	)
	achievements = db.relationship(
		"Achievement", back_populates="user", cascade="all, delete-orphan"
	)
	internships = db.relationship(
		"Internship", back_populates="company", cascade="all, delete-orphan"
	)

	def set_password(self, password: str):
		self.password_hash = generate_password_hash(password)

	def check_password(self, password: str) -> bool:
		return check_password_hash(self.password_hash, password)

	def __repr__(self):
		return f"<User {self.email}>"


class Experience(db.Model):
	"""User work experience and projects"""
	id = db.Column(db.Integer, primary_key=True)
	user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
	
	title = db.Column(db.String(255), nullable=False)
	company = db.Column(db.String(255), nullable=False)
	location = db.Column(db.String(255), default="", nullable=False)
	start_date = db.Column(db.Date, nullable=False)
	end_date = db.Column(db.Date, nullable=True)  # Null for current positions
	is_current = db.Column(db.Boolean, default=False, nullable=False)
	description = db.Column(db.Text, default="", nullable=False)
	experience_type = db.Column(db.String(50), default="work", nullable=False)  # work, internship, project, volunteer
	
	created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
	updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
	
	user = db.relationship("User", back_populates="experiences")
	
	def __repr__(self):
		return f"<Experience {self.title} at {self.company}>"


class Education(db.Model):
	"""User education details"""
	id = db.Column(db.Integer, primary_key=True)
	user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
	
	institution = db.Column(db.String(255), nullable=False)
	degree = db.Column(db.String(255), nullable=False)
	field_of_study = db.Column(db.String(255), default="", nullable=False)
	start_year = db.Column(db.Integer, nullable=False)
	end_year = db.Column(db.Integer, nullable=True)  # Null for ongoing
	is_current = db.Column(db.Boolean, default=False, nullable=False)
	grade = db.Column(db.String(50), default="", nullable=False)  # CGPA, percentage, etc.
	
	created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
	updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
	
	user = db.relationship("User", back_populates="education")
	
	def __repr__(self):
		return f"<Education {self.degree} from {self.institution}>"


class Achievement(db.Model):
	"""User achievements and awards"""
	id = db.Column(db.Integer, primary_key=True)
	user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
	
	title = db.Column(db.String(255), nullable=False)
	description = db.Column(db.Text, default="", nullable=False)
	issuer = db.Column(db.String(255), default="", nullable=False)
	date_received = db.Column(db.Date, nullable=True)
	
	created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
	updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
	
	user = db.relationship("User", back_populates="achievements")
	
	def __repr__(self):
		return f"<Achievement {self.title}>"


class UserProfile(db.Model):
	id = db.Column(db.Integer, primary_key=True)
	user_id = db.Column(db.Integer, db.ForeignKey("user.id"), unique=True, nullable=False)
	
	# Profile completion tracking
	profile_complete = db.Column(db.Boolean, default=False, nullable=False)
	current_step = db.Column(db.Integer, default=1, nullable=False)  # 1-4 for wizard steps
	
	# Step 1: Personal Information
	first_name = db.Column(db.String(120), default="", nullable=False)
	middle_name = db.Column(db.String(120), default="", nullable=False)
	last_name = db.Column(db.String(120), default="", nullable=False)
	date_of_birth = db.Column(db.Date, nullable=True)
	gender = db.Column(db.String(20), default="", nullable=False)
	phone = db.Column(db.String(20), default="", nullable=False)
	
	# Step 2: Academic Information
	college = db.Column(db.String(255), default="", nullable=False)
	degree = db.Column(db.String(255), default="", nullable=False)
	year = db.Column(db.String(50), default="", nullable=False)
	cgpa = db.Column(db.String(50), default="", nullable=False)
	
	# Step 3: Documents
	photo_filename = db.Column(db.String(255), default="", nullable=False)
	id_document_filename = db.Column(db.String(255), default="", nullable=False)
	resume_filename = db.Column(db.String(255), default="", nullable=False)
	
	# Step 4: Skills & About
	skills = db.Column(db.Text, default="", nullable=False)  # JSON array for better structure
	about = db.Column(db.Text, default="", nullable=False)
	
	# Legacy fields (keep for backward compatibility)
	bio = db.Column(db.Text, default="", nullable=False)
	interests = db.Column(db.String(500), default="", nullable=False)
	location = db.Column(db.String(120), default="", nullable=False)
	linkedin_url = db.Column(db.String(255), default="", nullable=False)
	github_url = db.Column(db.String(255), default="", nullable=False)
	avatar = db.Column(db.String(255), default="", nullable=False)  # legacy
	resume = db.Column(db.String(255), default="", nullable=False)  # legacy
	resume_uploaded_at = db.Column(db.DateTime, nullable=True)
	certificates_json = db.Column(db.Text, default="[]", nullable=False)
	
	updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

	user = db.relationship("User", back_populates="profile")

	@property
	def full_name(self):
		"""Get full name combining first, middle, last"""
		names = [self.first_name, self.middle_name, self.last_name]
		return " ".join(name.strip() for name in names if name.strip())
	
	@property
	def skills_list(self):
		"""Convert skills JSON to list"""
		import json
		try:
			return json.loads(self.skills) if self.skills else []
		except:
			# Fallback for comma-separated format
			return [s.strip() for s in self.skills.split(",") if s.strip()]
	
	@skills_list.setter
	def skills_list(self, value):
		"""Set skills as JSON list"""
		import json
		self.skills = json.dumps(value) if isinstance(value, list) else "[]"
	
	@property
	def is_step_complete(self):
		"""Check if current step has required data"""
		if self.current_step == 1:
			return bool(self.first_name and self.last_name and self.date_of_birth and self.gender and self.phone)
		elif self.current_step == 2:
			return bool(self.college and self.degree and self.year and self.cgpa)
		elif self.current_step == 3:
			return bool(self.photo_filename and self.id_document_filename and self.resume_filename)
		elif self.current_step == 4:
			return bool(self.skills and self.about)
		return False
	
	def advance_step(self):
		"""Move to next step if current is complete"""
		if self.is_step_complete and self.current_step < 4:
			self.current_step += 1
		elif self.current_step == 4 and self.is_step_complete:
			self.profile_complete = True

	def skill_list(self):
		return [s.strip() for s in self.skills.split(",") if s.strip()] if self.skills else []

	def interest_list(self):
		return [s.strip() for s in self.interests.split(",") if s.strip()] if self.interests else []

	def __repr__(self):
		return f"<UserProfile user_id={self.user_id}>"

	# Helper properties for new certificate storage
	@property
	def certificates(self):
		import json
		try:
			return json.loads(self.certificates_json) if self.certificates_json else []
		except Exception:
			return []

	@certificates.setter
	def certificates(self, value):
		import json
		if not isinstance(value, list):
			value = []
		self.certificates_json = json.dumps(value)


class UserSettings(db.Model):
	id = db.Column(db.Integer, primary_key=True)
	user_id = db.Column(db.Integer, db.ForeignKey("user.id"), unique=True, nullable=False)
	theme = db.Column(db.String(20), default="light", nullable=False)  # light | dark | system
	notify_recommendations = db.Column(db.Boolean, default=True, nullable=False)
	notify_product_updates = db.Column(db.Boolean, default=True, nullable=False)
	recommendation_frequency = db.Column(
		db.String(20), default="weekly", nullable=False
	)  # instant|daily|weekly
	updated_at = db.Column(
		db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
	)

	user = db.relationship("User", back_populates="settings")

	def __repr__(self):
		return f"<UserSettings user_id={self.user_id} theme={self.theme}>"


class CompanyProfile(db.Model):
	"""Company profile for organizations posting internships"""
	id = db.Column(db.Integer, primary_key=True)
	user_id = db.Column(db.Integer, db.ForeignKey("user.id"), unique=True, nullable=False)
	
	# Company Information
	company_name = db.Column(db.String(255), nullable=False)
	contact_person = db.Column(db.String(120), nullable=False)
	designation = db.Column(db.String(120), default="", nullable=False)
	phone = db.Column(db.String(20), nullable=False)
	website = db.Column(db.String(255), default="", nullable=False)
	address = db.Column(db.Text, default="", nullable=False)
	registration_number = db.Column(db.String(100), default="", nullable=False)  # CIN/GST/Registration
	
	# Verification Documents
	logo_filename = db.Column(db.String(255), default="", nullable=False)
	document_filename = db.Column(db.String(255), default="", nullable=False)  # Registration document
	
	# Verification Status
	company_verified = db.Column(db.Boolean, default=False, nullable=False)
	verification_notes = db.Column(db.Text, default="", nullable=False)  # Admin notes
	verified_at = db.Column(db.DateTime, nullable=True)
	verified_by = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=True)  # Admin who verified
	
	created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
	updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
	
	user = db.relationship("User", back_populates="company_profile", foreign_keys=[user_id])
	verifying_admin = db.relationship("User", foreign_keys=[verified_by], post_update=True)
	# Note: Internships are accessed through user.internships
	
	def __repr__(self):
		return f"<CompanyProfile {self.company_name}>"

	# ---- Helper/virtual properties to align with templates without DB migration ----
	@property
	def email(self):  # Allow template to use company.email
		return self.user.email if self.user else ""

	@property
	def logo_url(self):  # Template expects logo_url
		return self.logo_filename

	@property
	def verification_status(self):
		"""Derived status: verified | rejected | pending.
		We treat any verification_notes starting with 'rejected' as rejection marker.
		"""
		if self.company_verified:
			return 'verified'
		notes = (self.verification_notes or '').strip().lower()
		if notes.startswith('rejected'):
			return 'rejected'
		return 'pending'

	@property
	def admin_notes(self):  # Alias used by template
		return self.verification_notes

	@admin_notes.setter
	def admin_notes(self, value):
		self.verification_notes = value or ''

	@property
	def internships(self):  # Allow company.internships in templates
		return self.user.internships if self.user else []

	# Placeholder properties for optional template fields
	@property
	def industry(self):
		return ''  # Not yet modeled

	@property
	def location(self):
		# Use address as a stand-in
		return self.address

	@property
	def size(self):
		return ''  # Not yet modeled

	@property
	def verification_documents(self):
		# Combine logo/doc if present (simple stand-in so template loops don't break)
		docs = []
		if self.document_filename:
			docs.append(self.document_filename)
		return ','.join(docs)

	@property
	def description(self):
		return ''  # Not yet modeled


class Internship(db.Model):
	"""Internship postings by companies"""
	id = db.Column(db.Integer, primary_key=True)
	company_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
	
	# Basic Information
	title = db.Column(db.String(255), nullable=False)
	description = db.Column(db.Text, nullable=False)
	location = db.Column(db.String(255), nullable=False)
	work_type = db.Column(db.String(50), default="onsite", nullable=False)  # onsite, remote, hybrid
	
	# Financial & Duration
	stipend = db.Column(db.String(100), default="", nullable=False)  # "10000/month" or "Unpaid"
	duration = db.Column(db.String(100), nullable=False)  # "3 months", "6 months"
	start_date = db.Column(db.Date, nullable=True)
	end_date = db.Column(db.Date, nullable=True)
	
	# Requirements & Eligibility
	eligibility = db.Column(db.Text, default="", nullable=False)
	skills_required = db.Column(db.Text, default="", nullable=False)  # JSON array
	qualifications = db.Column(db.Text, default="", nullable=False)
	
	# Application Details
	application_deadline = db.Column(db.Date, nullable=False)
	positions_available = db.Column(db.Integer, default=1, nullable=False)
	application_instructions = db.Column(db.Text, default="", nullable=False)
	
	# Status & Visibility
	status = db.Column(db.String(20), default="active", nullable=False)  # active, closed, draft
	featured = db.Column(db.Boolean, default=False, nullable=False)  # For premium/featured listings
	
	created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
	updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
	
	company = db.relationship("User", back_populates="internships")
	applications = db.relationship("InternshipApplication", back_populates="internship", cascade="all, delete-orphan")
	
	@property
	def skills_list(self):
		"""Convert skills JSON to list"""
		import json
		try:
			return json.loads(self.skills_required) if self.skills_required else []
		except:
			return [s.strip() for s in self.skills_required.split(",") if s.strip()]
	
	@skills_list.setter
	def skills_list(self, value):
		"""Set skills as JSON list"""
		import json
		self.skills_required = json.dumps(value) if isinstance(value, list) else "[]"
	
	@property
	def is_active(self):
		"""Check if internship is still accepting applications"""
		from datetime import date
		return (self.status == "active" and 
				self.application_deadline >= date.today())
	
	@property
	def days_remaining(self):
		"""Days until application deadline"""
		from datetime import date
		if self.application_deadline:
			delta = self.application_deadline - date.today()
			return delta.days if delta.days >= 0 else 0
		return 0
	
	def __repr__(self):
		return f"<Internship {self.title} by {self.company.name}>"


class InternshipApplication(db.Model):
	"""Student applications to internships"""
	id = db.Column(db.Integer, primary_key=True)
	internship_id = db.Column(db.Integer, db.ForeignKey("internship.id"), nullable=False)
	student_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
	
	# Application Data
	cover_letter = db.Column(db.Text, default="", nullable=False)
	resume_filename = db.Column(db.String(255), default="", nullable=False)  # Specific resume for this application
	portfolio_url = db.Column(db.String(255), default="", nullable=False)
	additional_documents = db.Column(db.Text, default="[]", nullable=False)  # JSON array of filenames
	
	# Status Tracking
	status = db.Column(db.String(20), default="pending", nullable=False)  # pending, reviewed, shortlisted, rejected, selected
	company_notes = db.Column(db.Text, default="", nullable=False)  # Internal company notes
	
	# Timeline
	applied_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
	reviewed_at = db.Column(db.DateTime, nullable=True)
	updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
	
	internship = db.relationship("Internship", back_populates="applications")
	student = db.relationship("User", foreign_keys=[student_id])
	
	@property
	def additional_docs_list(self):
		"""Convert additional documents JSON to list"""
		import json
		try:
			return json.loads(self.additional_documents) if self.additional_documents else []
		except:
			return []
	
	@additional_docs_list.setter
	def additional_docs_list(self, value):
		"""Set additional documents as JSON list"""
		import json
		self.additional_documents = json.dumps(value) if isinstance(value, list) else "[]"
	
	def __repr__(self):
		return f"<Application by {self.student.name} for {self.internship.title}>"


@login_manager.user_loader
def load_user(user_id):
	return User.query.get(int(user_id))
