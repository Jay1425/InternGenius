"""Admin forms for system management"""

from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField, SelectField, BooleanField
from wtforms.fields import EmailField, PasswordField
from wtforms.validators import DataRequired, Email, Length, Optional


class AdminLoginForm(FlaskForm):
    """Admin login form"""
    email = EmailField(
        'Admin Email', 
        validators=[DataRequired(), Email()],
        render_kw={"placeholder": "admin@interngenius.com"}
    )
    password = PasswordField(
        'Password', 
        validators=[DataRequired()],
        render_kw={"placeholder": "Enter admin password"}
    )


class CompanyVerificationForm(FlaskForm):
    """Form for verifying company registrations"""
    company_verified = BooleanField('Approve Company')
    verification_notes = TextAreaField(
        'Verification Notes',
        validators=[Optional(), Length(max=1000)],
        render_kw={"placeholder": "Add notes about the verification decision", "rows": 4}
    )


class UserManagementForm(FlaskForm):
    """Form for managing user accounts"""
    name = StringField(
        'Full Name', 
        validators=[DataRequired(), Length(min=2, max=120)]
    )
    email = EmailField(
        'Email', 
        validators=[DataRequired(), Email()]
    )
    role = SelectField(
        'User Role',
        choices=[('student', 'Student'), ('company', 'Company'), ('admin', 'Admin')],
        validators=[DataRequired()]
    )
    is_active = BooleanField('Account Active')


class InternshipModerationForm(FlaskForm):
    """Form for moderating internship posts"""
    status = SelectField(
        'Internship Status',
        choices=[
            ('active', 'Active'),
            ('closed', 'Closed'),
            ('suspended', 'Suspended'),
            ('draft', 'Draft')
        ],
        validators=[DataRequired()]
    )
    featured = BooleanField('Featured Listing')
    moderation_notes = TextAreaField(
        'Moderation Notes',
        validators=[Optional(), Length(max=500)],
        render_kw={"placeholder": "Notes about moderation action", "rows": 3}
    )