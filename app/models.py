from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin

from .extensions import db, login_manager


class User(UserMixin, db.Model):
	id = db.Column(db.Integer, primary_key=True)
	name = db.Column(db.String(120), nullable=False)
	email = db.Column(db.String(255), unique=True, nullable=False, index=True)
	password_hash = db.Column(db.String(255), nullable=False)
	created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

	# One-to-one relationship
	profile = db.relationship(
		"UserProfile", back_populates="user", uselist=False, cascade="all, delete-orphan"
	)
	settings = db.relationship(
		"UserSettings", back_populates="user", uselist=False, cascade="all, delete-orphan"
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


@login_manager.user_loader
def load_user(user_id):
	return User.query.get(int(user_id))
