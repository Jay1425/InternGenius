from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField, SubmitField, SelectField, MultipleFileField, DateField, BooleanField, IntegerField
from wtforms.validators import Length, Optional, URL, Email, DataRequired


class ProfileEditForm(FlaskForm):
    # Personal information from wizard
    first_name = StringField("First Name", validators=[Optional(), Length(max=120)])
    middle_name = StringField("Middle Name", validators=[Optional(), Length(max=120)])
    last_name = StringField("Last Name", validators=[Optional(), Length(max=120)])
    email = StringField("Email", validators=[Optional(), Email(), Length(max=255)])
    phone = StringField("Phone Number", validators=[Optional(), Length(max=20)])
    date_of_birth = DateField("Date of Birth", validators=[Optional()])
    gender = SelectField("Gender", choices=[
        ('', 'Select Gender'),
        ('Male', 'Male'),
        ('Female', 'Female'),
        ('Other', 'Other'),
        ('Prefer not to say', 'Prefer not to say')
    ], validators=[Optional()])
    
    # Academic information from wizard  
    college = StringField("College/University", validators=[Optional(), Length(max=255)])
    degree = StringField("Degree/Branch", validators=[Optional(), Length(max=255)])
    year = SelectField("Year of Study", choices=[
        ('', 'Select Year'),
        ('1st Year', '1st Year'),
        ('2nd Year', '2nd Year'),
        ('3rd Year', '3rd Year'),
        ('4th Year', '4th Year'),
        ('Final Year', 'Final Year'),
        ('Graduate', 'Graduate')
    ], validators=[Optional()])
    cgpa = StringField("CGPA", validators=[Optional(), Length(max=50)])
    
    # Legacy fields for backward compatibility
    name = StringField("Full Name", validators=[Optional(), Length(max=120)])
    bio = TextAreaField("Bio", validators=[Optional(), Length(max=2000)])
    skills = StringField("Skills (comma separated)", validators=[Optional(), Length(max=500)])
    interests = StringField("Interests (comma separated)", validators=[Optional(), Length(max=500)])
    location = StringField("Location (City, State)", validators=[Optional(), Length(max=120)])
    
    # Social links
    linkedin_url = StringField("LinkedIn URL", validators=[Optional(), URL(), Length(max=255)])
    github_url = StringField("GitHub URL", validators=[Optional(), URL(), Length(max=255)])
    
    submit = SubmitField("Save Changes")


class ExperienceForm(FlaskForm):
    title = StringField("Job Title / Project Name", validators=[DataRequired(), Length(max=255)])
    company = StringField("Company / Organization", validators=[DataRequired(), Length(max=255)])
    location = StringField("Location", validators=[Optional(), Length(max=255)])
    experience_type = SelectField("Type", choices=[
        ('work', 'Work Experience'),
        ('internship', 'Internship'),
        ('project', 'Project'),
        ('volunteer', 'Volunteer')
    ], validators=[DataRequired()])
    start_date = DateField("Start Date", validators=[DataRequired()])
    end_date = DateField("End Date", validators=[Optional()])
    is_current = BooleanField("Currently working here")
    description = TextAreaField("Description", validators=[Optional(), Length(max=2000)])
    submit = SubmitField("Save Experience")


class EducationForm(FlaskForm):
    institution = StringField("Institution Name", validators=[DataRequired(), Length(max=255)])
    degree = StringField("Degree", validators=[DataRequired(), Length(max=255)])
    field_of_study = StringField("Field of Study", validators=[Optional(), Length(max=255)])
    start_year = IntegerField("Start Year", validators=[DataRequired()])
    end_year = IntegerField("End Year", validators=[Optional()])
    is_current = BooleanField("Currently studying here")
    grade = StringField("Grade (CGPA/Percentage)", validators=[Optional(), Length(max=50)])
    submit = SubmitField("Save Education")


class AchievementForm(FlaskForm):
    title = StringField("Achievement Title", validators=[DataRequired(), Length(max=255)])
    description = TextAreaField("Description", validators=[Optional(), Length(max=2000)])
    issuer = StringField("Issuer/Organization", validators=[Optional(), Length(max=255)])
    date_received = DateField("Date Received", validators=[Optional()])
    submit = SubmitField("Save Achievement")


class UploadPhotoForm(FlaskForm):
    # Field name 'photo' must match frontend input name
    photo = StringField("Photo Placeholder")  # placeholder if using AJAX JS fetch; use FileField in template directly
    submit = SubmitField("Upload Photo")


class UploadResumeForm(FlaskForm):
    # Similar placeholder pattern; template will include <input type=file name=resume>
    resume = StringField("Resume Placeholder")
    submit = SubmitField("Upload Resume")


class UploadCertificateForm(FlaskForm):
    certificates = MultipleFileField("Certificates", validators=[Optional()])
    submit = SubmitField("Upload Certificates")
