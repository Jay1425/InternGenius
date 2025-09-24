"""Script to create test admin and company users"""
from app import create_app, db
from app.models import User, CompanyProfile

app = create_app()

with app.app_context():
    # Create admin user
    admin = User.query.filter_by(email='admin@interngenius.com').first()
    if not admin:
        admin = User(
            name='System Administrator', 
            email='admin@interngenius.com',
            role='admin'
        )
        admin.set_password('admin123')
        db.session.add(admin)
        print("✓ Created admin user: admin@interngenius.com / admin123")
    
    # Create test company user (unverified)
    company_user = User.query.filter_by(email='hr@testcompany.com').first()
    if not company_user:
        company_user = User(
            name='HR Manager',
            email='hr@testcompany.com',
            role='company'
        )
        company_user.set_password('company123')
        db.session.add(company_user)
        db.session.flush()  # Get the ID
        
        # Create company profile
        company_profile = CompanyProfile(
            user_id=company_user.id,
            company_name='Test Company Ltd.',
            contact_person='John Doe',
            designation='HR Manager',
            phone='+91 98765 43210',
            website='https://testcompany.com',
            address='123 Business Street, Tech City',
            registration_number='CIN123456789',
            logo_filename='',
            document_filename='',
            company_verified=False  # Not verified initially
        )
        db.session.add(company_profile)
        print("✓ Created test company user: hr@testcompany.com / company123 (pending verification)")
    
    db.session.commit()
    print("\n🚀 Test users created successfully!")
    print("\nAdmin Portal: http://127.0.0.1:5000/admin/login")
    print("Company Portal: http://127.0.0.1:5000/company/login")
    print("Student Portal: http://127.0.0.1:5000/login")