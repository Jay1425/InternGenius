# InternGenius

**AI-based Internship Recommendation Engine**  
*Smart India Hackathon 2025 – Problem Statement ID: SIH25034*

A comprehensive web platform that connects students with internship opportunities through intelligent matching and personalized recommendations.

## 🚀 Current Status

**Phase 2 Complete** - Full-featured platform with mandatory profile completion, dynamic profile management, and comprehensive user experience.

## ✨ Features

### 🔐 Authentication & Security
* Complete user authentication system (Signup, Login, Logout)
* Flask-Login integration with session management
* CSRF protection across all forms
* Secure password hashing with Werkzeug
* Protected routes with login requirements

### 👤 Mandatory Profile Completion Wizard
* **4-Step Onboarding Process** - New users must complete all steps before accessing the platform
* **Step 1: Personal Information** - Name, date of birth, gender, phone
* **Step 2: Academic Information** - University, degree, year, CGPA
* **Step 3: Document Upload** - Photo, resume, and ID document verification
* **Step 4: Skills & About** - Skills selection and personal description
* **Progressive Completion** - Users can resume where they left off
* **Validation & Security** - Each step validates required fields and file uploads

### 📋 Dynamic Profile Management
* **Real-time Data Display** - Profile shows actual user data from completion wizard
* **Comprehensive Profile Editing** - Edit personal, academic, and contact information
* **Experience Management** - Add/edit/delete work experience, internships, projects
* **Education Tracking** - Manage educational background with institutions and grades
* **Achievement System** - Track awards, certifications, and accomplishments
* **File Management** - Upload and manage photos, resumes, certificates, and ID documents

### 🗄️ Database Architecture
* **User Model** - Core user authentication and account data
* **UserProfile Model** - Detailed profile information from wizard completion
* **Experience Model** - Work history, internships, projects, volunteer work
* **Education Model** - Educational background and qualifications
* **Achievement Model** - Awards, certifications, and accomplishments
* **UserSettings Model** - User preferences and notification settings

### 🎨 User Interface
* **Responsive Design** - Built with Tailwind CSS for all device sizes
* **Modern UI Components** - Clean, professional interface design
* **Interactive Elements** - Dynamic forms, progress indicators, file upload previews
* **Flash Messaging** - Real-time feedback for user actions
* **Navigation** - Intuitive sidebar navigation with current page indicators

### 📁 File Upload System
* **Secure File Handling** - Size limits, type validation, ownership protection
* **Multiple File Types** - Support for photos (PNG, JPG), resumes (PDF, DOC), certificates
* **File Organization** - Automatic folder structure and file naming
* **Access Control** - Users can only access their own uploaded files
* **Preview & Download** - View and download capabilities for uploaded documents

## 🛠️ Tech Stack

| Component | Technology |
|-----------|------------|
| **Backend** | Flask (Python) with application factory pattern |
| **Frontend** | Jinja2 templates + Tailwind CSS |
| **Database** | SQLite (development) / PostgreSQL (production-ready) |
| **Authentication** | Flask-Login, Flask-WTF |
| **File Handling** | Werkzeug secure filename, Pillow for image processing |
| **Database Migrations** | Flask-Migrate (Alembic) |
| **Deployment** | Docker with Gunicorn WSGI server |

## 📁 Project Structure

```
InternGenius/
├── app/
│   ├── __init__.py                 # Application factory
│   ├── models.py                   # Database models (User, UserProfile, Experience, etc.)
│   ├── extensions.py               # Flask extensions
│   ├── auth/                       # Authentication blueprint
│   │   ├── __init__.py
│   │   ├── forms.py               # Login/Signup forms
│   │   └── routes.py              # Auth routes with profile completion redirect
│   ├── main/                      # Main application blueprint
│   │   ├── __init__.py
│   │   ├── forms.py               # Profile edit and management forms
│   │   ├── profile_forms.py       # 4-step wizard forms
│   │   ├── settings_forms.py      # User settings forms
│   │   └── routes.py              # All main routes including CRUD operations
│   ├── utils/                     # Utility modules
│   │   ├── decorators.py          # Profile completion enforcement
│   │   └── files.py               # File upload and management utilities
│   └── templates/                 # Jinja2 templates
│       ├── macros/                # Template macros
│       ├── partials/              # Reusable template parts
│       ├── auth/                  # Authentication templates
│       └── main/                  # Main application templates
│           ├── profile_step*.html # 4-step wizard templates
│           ├── add_*.html         # Add forms (experience, education, achievement)
│           ├── edit_*.html        # Edit forms
│           └── profile.html       # Dynamic profile display
├── migrations/                    # Database migration files
├── static/                        # Static assets
│   ├── custom.css                 # Custom styles
│   └── uploads/                   # User uploaded files
├── instance/                      # Instance-specific files (gitignored)
├── tests/                         # Test files
├── run.py                         # Development entry point
├── wsgi.py                        # Production entry point
├── requirements.txt               # Python dependencies
├── Dockerfile                     # Container configuration
├── .env.example                   # Environment variables template
├── .gitignore                     # Git ignore rules
└── README.md                      # This file
```

## ⚙️ Environment Variables

Copy `.env.example` to `.env` and configure:

```env
# Flask Configuration
FLASK_ENV=development
SECRET_KEY=your-secret-key-change-this-in-production

# Database Configuration
DATABASE_URL=sqlite:///intern_genius.db
# For PostgreSQL: postgresql+psycopg2://user:password@host:5432/intern_genius

# File Upload Configuration
UPLOAD_FOLDER=static/uploads
MAX_CONTENT_LENGTH=10485760  # 10MB limit

# Application Settings
AUTO_CREATE_DB=True  # Set to False in production
```

## 🚀 Quick Start

### Local Development Setup

1. **Clone and Setup Environment**
```bash
git clone <repository-url>
cd InternGenius
python -m venv .venv
./.venv/Scripts/activate  # Windows PowerShell
# source ./.venv/bin/activate  # Linux/Mac
```

2. **Install Dependencies**
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

3. **Configure Environment**
```bash
cp .env.example .env  # Copy and edit as needed
```

4. **Initialize Database**
```bash
flask db upgrade  # Apply migrations
# Or for fresh setup:
# flask db init
# flask db migrate -m "Initial migration"
# flask db upgrade
```

5. **Run the Application**
```bash
python run.py
# Or: flask --app run.py --debug run
```

6. **Access the Application**
   - Open your browser to: `http://127.0.0.1:5000/`
   - Sign up for a new account
   - Complete the mandatory 4-step profile wizard
   - Explore the full platform features

### 🐳 Docker Deployment

1. **Build the Image**
```bash
docker build -t interngenius:latest .
```

2. **Run the Container**
```bash
docker run -p 5000:5000 --env-file .env interngenius:latest
```

## 🔑 Key User Flows

### New User Onboarding
1. **Sign Up** - Create account with email/password
2. **Profile Step 1** - Enter personal information (name, DOB, gender, phone)
3. **Profile Step 2** - Add academic details (university, degree, year, CGPA)
4. **Profile Step 3** - Upload documents (photo, resume, ID verification)
5. **Profile Step 4** - Add skills and personal description
6. **Dashboard Access** - Full platform access after completion

### Profile Management
1. **View Profile** - See comprehensive profile with all information
2. **Edit Personal Info** - Update personal and academic details
3. **Manage Experience** - Add/edit work experience, internships, projects
4. **Track Education** - Maintain educational background records
5. **Record Achievements** - Document awards, certifications, accomplishments
6. **File Management** - Upload/update photos, resumes, certificates

## 🛡️ Security Features

* **Profile Completion Enforcement** - Users cannot access main features until profile is complete
* **File Security** - Size limits, type validation, ownership-based access control
* **CSRF Protection** - All forms protected against cross-site request forgery
* **Session Management** - Secure session handling with Flask-Login
* **Data Validation** - Comprehensive form validation with error handling
* **Access Control** - Route-level protection for authenticated and completed profiles

## 🧪 Testing

Run the test suite:
```bash
pytest -v
# Or for quick testing:
pytest -q
```

Test coverage includes:
* Authentication flows
* Profile completion wizard
* File upload security
* Database operations
* Form validation

## 📊 Database Schema

### Core Models
* **User** - Authentication data and basic account info
* **UserProfile** - Extended profile data from completion wizard
* **UserSettings** - User preferences and notification settings

### Profile Data Models
* **Experience** - Work history, internships, projects, volunteer work
* **Education** - Educational background with institutions and grades
* **Achievement** - Awards, certifications, publications, accomplishments

## 🔄 Database Migrations

Generate new migration after model changes:
```bash
flask db migrate -m "Description of changes"
flask db upgrade
```

Reset database (development only):
```bash
# Windows
del instance\intern_genius.db
# Linux/Mac
rm instance/intern_genius.db

flask db upgrade
```

## 🌐 API Endpoints

### Authentication
* `POST /auth/signup` - User registration
* `POST /auth/login` - User login
* `GET /auth/logout` - User logout

### Profile Completion Wizard
* `GET/POST /profile/setup/step1` - Personal information
* `GET/POST /profile/setup/step2` - Academic information
* `GET/POST /profile/setup/step3` - Document uploads
* `GET/POST /profile/setup/step4` - Skills and about

### Profile Management
* `GET /profile` - View profile
* `GET/POST /profile/edit` - Edit profile
* File uploads: `/profile/upload-photo`, `/profile/upload-resume`
* File serving: `/uploads/{type}/{filename}` (with access control)

### Experience Management
* `GET/POST /experience/add` - Add new experience
* `GET/POST /experience/<id>/edit` - Edit experience
* `POST /experience/<id>/delete` - Delete experience

### Education Management
* `GET/POST /education/add` - Add education record
* `GET/POST /education/<id>/edit` - Edit education
* `POST /education/<id>/delete` - Delete education

### Achievement Management
* `GET/POST /achievement/add` - Add achievement
* `GET/POST /achievement/<id>/edit` - Edit achievement
* `POST /achievement/<id>/delete` - Delete achievement

## 🚧 Future Roadmap

### Phase 3 - AI Recommendation Engine
* Internship data ingestion and processing
* Machine learning-based matching algorithm
* Personalized recommendation system
* Advanced search and filtering

### Phase 4 - Advanced Features
* Real-time notifications
* Application tracking system
* Company profiles and interactions
* Analytics dashboard
* Mobile app development

### Phase 5 - Scale & Integration
* API for external integrations
* Advanced admin panel
* Performance optimization
* Multi-language support
* Advanced security features

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/new-feature`)
3. Commit your changes (`git commit -am 'Add new feature'`)
4. Push to the branch (`git push origin feature/new-feature`)
5. Create a Pull Request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 👥 Team

**Smart India Hackathon 2025 Team**  
Problem Statement ID: SIH25034

## 📞 Support

For support, please open an issue in the GitHub repository or contact the development team.

---

*Built with ❤️ for Smart India Hackathon 2025*