import os
from flask import Flask
from dotenv import load_dotenv

from .config import get_config
from .extensions import db, login_manager, csrf, migrate


def create_app():
	# Load environment variables from .env if present
	load_dotenv()

	app = Flask(__name__, instance_relative_config=True)
	app.config.from_object(get_config())

	# Ensure instance folder exists
	try:
		os.makedirs(app.instance_path, exist_ok=True)
	except OSError:
		pass

	# Initialize extensions
	db.init_app(app)
	login_manager.init_app(app)
	csrf.init_app(app)
	migrate.init_app(app, db)

	# Optional dev-time automatic table creation safeguard
	with app.app_context():
		# Ensure upload subfolders exist
		upload_root = app.config.get('UPLOAD_FOLDER')
		if upload_root:
			for sub in ("photos", "resumes", "certificates", "company_logos", "company_docs"):
				os.makedirs(os.path.join(upload_root, sub), exist_ok=True)

		if getattr(app.config, 'AUTO_CREATE_DB', False):
			from sqlalchemy import inspect
			inspector = inspect(db.engine)
			# Only trigger if core tables absent (fresh DB or deleted file)
			missing_core = any(t not in inspector.get_table_names() for t in ["user", "user_profile", "user_settings"])
			if missing_core:
				from . import models  # noqa: F401 ensure models are imported
				print("[dev] Auto-creating database tables...")
				db.create_all()
				print("[dev] Tables created.")

	# Register blueprints
	from .auth import auth_bp
	from .main import main_bp
	from .company import company_bp
	from .admin import admin_bp

	app.register_blueprint(auth_bp)
	app.register_blueprint(main_bp)
	app.register_blueprint(company_bp)
	app.register_blueprint(admin_bp)

	# CLI command to create DB
	@app.cli.command("init-db")
	def init_db():
		"""Initialize the database tables."""
		from . import models  # noqa: F401
		db.create_all()
		print("[+] Database initialized.")

	@app.cli.command("upgrade-schema")
	def upgrade_schema():
		"""Create any new tables and backfill user profiles/settings if missing."""
		from . import models  # noqa: F401
		db.create_all()
		from .models import User, UserProfile, UserSettings
		profiles_created = 0
		settings_created = 0
		for u in User.query.all():
			if not u.profile:
				db.session.add(UserProfile(user_id=u.id))
				profiles_created += 1
			if not u.settings:
				db.session.add(UserSettings(user_id=u.id))
				settings_created += 1
		if profiles_created or settings_created:
			db.session.commit()
		print(
			f"[+] Schema upgrade complete. Backfilled profiles: {profiles_created} | settings: {settings_created}"
		)

	return app
