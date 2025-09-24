from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed, FileRequired
from wtforms import StringField, TextAreaField, SubmitField, SelectField, DateField, HiddenField
from wtforms.validators import DataRequired, Length, Optional, Email, Regexp
from datetime import date


class PersonalInfoForm(FlaskForm):
    """Step 1: Personal Information"""
    first_name = StringField(
        'First Name', 
        validators=[DataRequired(), Length(min=2, max=120)]
    )
    middle_name = StringField(
        'Middle Name', 
        validators=[Optional(), Length(max=120)]
    )
    last_name = StringField(
        'Last Name', 
        validators=[DataRequired(), Length(min=2, max=120)]
    )
    date_of_birth = DateField(
        'Date of Birth',
        validators=[DataRequired()],
        format='%Y-%m-%d'
    )
    gender = SelectField(
        'Gender',
        choices=[
            ('', 'Select Gender'),
            ('Male', 'Male'),
            ('Female', 'Female'),
            ('Non-binary', 'Non-binary'),
            ('Prefer not to say', 'Prefer not to say')
        ],
        validators=[DataRequired()]
    )
    phone = StringField(
        'Phone Number',
        validators=[
            DataRequired(),
            Length(min=10, max=15),
            Regexp(r'^\+?[\d\s\-\(\)]+$', message="Enter a valid phone number")
        ]
    )
    submit = SubmitField('Save & Continue')


class AcademicInfoForm(FlaskForm):
    """Step 2: Academic Information"""
    college = StringField(
        'College/University',
        validators=[DataRequired(), Length(min=2, max=255)]
    )
    degree = StringField(
        'Degree/Program',
        validators=[DataRequired(), Length(min=2, max=255)]
    )
    year = SelectField(
        'Year of Study',
        choices=[
            ('', 'Select Year'),
            ('1st Year', '1st Year'),
            ('2nd Year', '2nd Year'),
            ('3rd Year', '3rd Year'),
            ('4th Year', '4th Year'),
            ('Final Year', 'Final Year'),
            ('Graduate', 'Graduate'),
            ('Postgraduate', 'Postgraduate')
        ],
        validators=[DataRequired()]
    )
    cgpa = StringField(
        'CGPA/Percentage',
        validators=[
            DataRequired(),
            Length(min=1, max=50),
            Regexp(r'^[\d\.\/\%\s]+$', message="Enter valid CGPA/Percentage (e.g., 8.5, 85%, 8.5/10)")
        ]
    )
    submit = SubmitField('Save & Continue')


class DocumentsForm(FlaskForm):
    """Step 3: Document Upload"""
    photo = FileField(
        'Profile Photo',
        validators=[
            FileRequired(),
            FileAllowed(['jpg', 'jpeg', 'png', 'webp'], 'Images only (jpg, png, webp)!')
        ]
    )
    id_document = FileField(
        'Government ID',
        validators=[
            FileRequired(),
            FileAllowed(['pdf', 'jpg', 'jpeg', 'png'], 'PDF or Image files only!')
        ]
    )
    resume = FileField(
        'Resume',
        validators=[
            FileRequired(),
            FileAllowed(['pdf', 'doc', 'docx'], 'PDF or Word documents only!')
        ]
    )
    submit = SubmitField('Save & Continue')


class SkillsAboutForm(FlaskForm):
    """Step 4: Skills and About"""
    skills = TextAreaField(
        'Skills',
        validators=[DataRequired(), Length(min=10, max=1000)],
        description='Enter your skills separated by commas (e.g., Python, React, Data Analysis, Machine Learning)'
    )
    about = TextAreaField(
        'About You',
        validators=[DataRequired(), Length(min=50, max=2000)],
        description='Tell us about yourself, your interests, and career goals (minimum 50 characters)'
    )
    submit = SubmitField('Complete Profile')


# Navigation forms for wizard steps
class StepNavigationForm(FlaskForm):
    """Base form for step navigation"""
    current_step = HiddenField()
    back = SubmitField('Back')
    next = SubmitField('Next')