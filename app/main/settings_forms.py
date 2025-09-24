from flask_wtf import FlaskForm
from wtforms import BooleanField, SelectField, SubmitField


class SettingsForm(FlaskForm):
    theme = SelectField(
        "Theme",
        choices=[("light", "Light"), ("dark", "Dark"), ("system", "System")],
        default="light",
    )
    recommendation_frequency = SelectField(
        "Recommendation Frequency",
        choices=[
            ("instant", "Instant"),
            ("daily", "Daily"),
            ("weekly", "Weekly"),
        ],
        default="weekly",
    )
    notify_recommendations = BooleanField("Email Internship Recommendations")
    notify_product_updates = BooleanField("Email Product Updates / Announcements")
    submit = SubmitField("Save Settings")
