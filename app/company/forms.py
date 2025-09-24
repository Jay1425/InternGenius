"""Company forms for authentication and internship management"""

from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed, FileRequired
from wtforms import StringField, TextAreaField, SelectField, DateField, IntegerField, BooleanField
from wtforms.fields import EmailField, PasswordField
from wtforms.validators import DataRequired, Email, Length, EqualTo, URL, Optional, ValidationError
from wtforms.widgets import TextArea
import re


class CompanySignupForm(FlaskForm):
    """Company registration form"""
    # Basic Information
    company_name = StringField(
        'Company Name', 
        validators=[DataRequired(), Length(min=2, max=255)],
        render_kw={"placeholder": "Enter your company name"}
    )
    email = EmailField(
        'Official Company Email', 
        validators=[DataRequired(), Email()],
        render_kw={"placeholder": "hr@yourcompany.com"}
    )
    password = PasswordField(
        'Password', 
        validators=[DataRequired(), Length(min=6)],
        render_kw={"placeholder": "Enter password"}
    )
    confirm_password = PasswordField(
        'Confirm Password',
        validators=[DataRequired(), EqualTo('password', message='Passwords must match')],
        render_kw={"placeholder": "Confirm password"}
    )
    
    # Contact Information
    contact_person = StringField(
        'Contact Person Name', 
        validators=[DataRequired(), Length(min=2, max=120)],
        render_kw={"placeholder": "Full name of HR/Contact person"}
    )
    designation = StringField(
        'Designation', 
        validators=[DataRequired(), Length(min=2, max=120)],
        render_kw={"placeholder": "HR Manager, Recruiter, etc."}
    )
    phone = StringField(
        'Phone Number', 
        validators=[DataRequired(), Length(min=10, max=20)],
        render_kw={"placeholder": "+91 98765 43210"}
    )
    
    # Company Details
    website = StringField(
        'Company Website', 
        validators=[Optional(), URL()],
        render_kw={"placeholder": "https://yourcompany.com"}
    )
    address = TextAreaField(
        'Company Address', 
        validators=[DataRequired(), Length(min=10, max=500)],
        render_kw={"placeholder": "Complete office address", "rows": 3}
    )
    registration_number = StringField(
        'Registration Number', 
        validators=[DataRequired(), Length(min=5, max=100)],
        render_kw={"placeholder": "CIN/GST/Registration Number"}
    )
    
    # File Uploads
    logo = FileField(
        'Company Logo',
        validators=[
            FileRequired(),
            FileAllowed(['png', 'jpg', 'jpeg'], 'Only PNG and JPG images allowed')
        ]
    )
    registration_document = FileField(
        'Registration Document',
        validators=[
            FileRequired(),
            FileAllowed(['pdf', 'png', 'jpg', 'jpeg'], 'Only PDF and image files allowed')
        ]
    )
    
    def validate_email(self, field):
        """Validate company email domain"""
        from app.models import User
        
        # Check if email already exists
        if User.query.filter_by(email=field.data.lower()).first():
            raise ValidationError('Email already registered. Please use a different email.')
        
        # Optional: Validate professional email domains (uncomment if needed)
        # restricted_domains = ['gmail.com', 'yahoo.com', 'hotmail.com', 'outlook.com']
        # domain = field.data.lower().split('@')[1]
        # if domain in restricted_domains:
        #     raise ValidationError('Please use your company email address.')
    
    def validate_phone(self, field):
        """Validate phone number format"""
        phone = re.sub(r'\D', '', field.data)  # Remove non-digits
        if len(phone) < 10:
            raise ValidationError('Please enter a valid phone number.')


class CompanyLoginForm(FlaskForm):
    """Company login form"""
    email = EmailField(
        'Email', 
        validators=[DataRequired(), Email()],
        render_kw={"placeholder": "Enter your company email"}
    )
    password = PasswordField(
        'Password', 
        validators=[DataRequired()],
        render_kw={"placeholder": "Enter your password"}
    )


class InternshipForm(FlaskForm):
    """Form for posting/editing internships"""
    # Basic Information
    title = StringField(
        'Internship Title', 
        validators=[DataRequired(), Length(min=5, max=255)],
        render_kw={"placeholder": "e.g., Frontend Developer Intern"}
    )
    description = TextAreaField(
        'Job Description', 
        validators=[DataRequired(), Length(min=50, max=5000)],
        render_kw={"placeholder": "Detailed description of the role and responsibilities", "rows": 8}
    )
    
    # Location & Work Type
    location = StringField(
        'Location', 
        validators=[DataRequired(), Length(min=2, max=255)],
        render_kw={"placeholder": "Mumbai, India"}
    )
    work_type = SelectField(
        'Work Type',
        choices=[('onsite', 'On-site'), ('remote', 'Remote'), ('hybrid', 'Hybrid')],
        default='onsite',
        validators=[DataRequired()]
    )
    
    # Financial & Duration
    stipend = StringField(
        'Stipend', 
        validators=[DataRequired(), Length(min=3, max=100)],
        render_kw={"placeholder": "₹15,000/month or Unpaid"}
    )
    duration = StringField(
        'Duration', 
        validators=[DataRequired(), Length(min=3, max=100)],
        render_kw={"placeholder": "3 months, 6 months"}
    )
    start_date = DateField(
        'Expected Start Date',
        validators=[Optional()],
        render_kw={"placeholder": "YYYY-MM-DD"}
    )
    end_date = DateField(
        'Expected End Date',
        validators=[Optional()],
        render_kw={"placeholder": "YYYY-MM-DD"}
    )
    
    # Requirements
    eligibility = TextAreaField(
        'Eligibility Criteria', 
        validators=[DataRequired(), Length(min=20, max=1000)],
        render_kw={"placeholder": "Educational qualifications, year of study, etc.", "rows": 4}
    )
    skills_required = TextAreaField(
        'Skills Required', 
        validators=[DataRequired(), Length(min=10, max=1000)],
        render_kw={"placeholder": "Python, JavaScript, React, Communication Skills (comma-separated)", "rows": 3}
    )
    qualifications = TextAreaField(
        'Additional Qualifications', 
        validators=[Optional(), Length(max=1000)],
        render_kw={"placeholder": "Any additional requirements or preferred qualifications", "rows": 3}
    )
    
    # Application Details
    application_deadline = DateField(
        'Application Deadline', 
        validators=[DataRequired()],
        render_kw={"placeholder": "YYYY-MM-DD"}
    )
    positions_available = IntegerField(
        'Number of Positions', 
        validators=[DataRequired()],
        default=1,
        render_kw={"placeholder": "1", "min": "1", "max": "100"}
    )
    application_instructions = TextAreaField(
        'Application Instructions', 
        validators=[Optional(), Length(max=1000)],
        render_kw={"placeholder": "Special instructions for applicants", "rows": 3}
    )
    
    # Status
    status = SelectField(
        'Status',
        choices=[('draft', 'Draft'), ('active', 'Active'), ('closed', 'Closed')],
        default='active',
        validators=[DataRequired()]
    )
    featured = BooleanField('Featured Listing')
    
    def validate_application_deadline(self, field):
        """Validate application deadline is in the future"""
        from datetime import date
        if field.data and field.data <= date.today():
            raise ValidationError('Application deadline must be in the future.')
    
    def validate_end_date(self, field):
        """Validate end date is after start date"""
        if field.data and self.start_date.data and field.data <= self.start_date.data:
            raise ValidationError('End date must be after start date.')


class ApplicationReviewForm(FlaskForm):
    """Form for reviewing internship applications"""
    status = SelectField(
        'Application Status',
        choices=[
            ('pending', 'Pending Review'),
            ('reviewed', 'Reviewed'),
            ('shortlisted', 'Shortlisted'),
            ('rejected', 'Rejected'),
            ('selected', 'Selected')
        ],
        validators=[DataRequired()]
    )
    company_notes = TextAreaField(
        'Internal Notes',
        validators=[Optional(), Length(max=1000)],
        render_kw={"placeholder": "Internal notes about this candidate", "rows": 4}
    )