from flask import render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user

from . import auth_bp
from .forms import SignupForm, LoginForm
from ..extensions import db
from ..models import User, UserProfile, UserSettings


@auth_bp.route("/signup", methods=["GET", "POST"])
def signup():
	if current_user.is_authenticated:
		# Check if profile is complete
		if current_user.profile and current_user.profile.profile_complete:
			return redirect(url_for("main.dashboard"))
		else:
			return redirect(url_for("main.profile_setup"))
	
	form = SignupForm()
	if form.validate_on_submit():
		user = User(name=form.name.data.strip(), email=form.email.data.lower().strip())
		user.set_password(form.password.data)
		db.session.add(user)
		db.session.flush()  # Get user.id before commit
		
		# Create empty profile & default settings with profile_complete=False
		profile = UserProfile(user_id=user.id, profile_complete=False, current_step=1)
		settings = UserSettings(user_id=user.id)
		db.session.add(profile)
		db.session.add(settings)
		db.session.commit()
		
		# Log the user in immediately
		login_user(user)
		flash("Welcome! Please complete your profile to get started.", "info")
		return redirect(url_for("main.profile_setup_step1"))
	
	return render_template("auth/signup.html", form=form)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
	if current_user.is_authenticated:
		# Check profile completion status
		if current_user.profile and current_user.profile.profile_complete:
			return redirect(url_for("main.dashboard"))
		else:
			return redirect(url_for("main.profile_setup"))
	
	form = LoginForm()
	if form.validate_on_submit():
		user = User.query.filter_by(email=form.email.data.lower().strip()).first()
		if user and user.check_password(form.password.data):
			login_user(user)
			flash("Logged in successfully.", "success")
			
			# Check profile completion and redirect accordingly
			if user.profile and user.profile.profile_complete:
				next_page = request.args.get("next")
				return redirect(next_page or url_for("main.dashboard"))
			else:
				flash("Please complete your profile to continue.", "info")
				return redirect(url_for("main.profile_setup"))
		
		flash("Invalid email or password.", "error")
	return render_template("auth/login.html", form=form)


@auth_bp.route("/logout")
@login_required
def logout():
	logout_user()
	flash("You have been logged out.", "info")
	return redirect(url_for("main.landing"))
