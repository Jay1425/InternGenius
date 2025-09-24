from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField
from wtforms.validators import DataRequired, Email, EqualTo, Length, ValidationError

from ..models import User
from ..extensions import db


class SignupForm(FlaskForm):
	name = StringField("Name", validators=[DataRequired(), Length(min=2, max=120)])
	email = StringField("Email", validators=[DataRequired(), Email(), Length(max=255)])
	password = PasswordField("Password", validators=[DataRequired(), Length(min=8)])
	confirm_password = PasswordField(
		"Confirm Password", validators=[DataRequired(), EqualTo("password")] 
	)
	submit = SubmitField("Create Account")

	def validate_email(self, field):
		if User.query.filter_by(email=field.data.lower()).first():
			raise ValidationError("Email is already registered.")


class LoginForm(FlaskForm):
	email = StringField("Email", validators=[DataRequired(), Email(), Length(max=255)])
	password = PasswordField("Password", validators=[DataRequired()])
	submit = SubmitField("Login")
