import os
import sys

# Add current directory to Python path to fix import issues
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app

def run_startup_checks():
    """Perform essential startup checks before running the application."""
    print("🔍 Performing startup sanity checks...")

    checks_passed = 0
    total_checks = 0

    # Check 1: .env file exists
    total_checks += 1
    env_file = os.path.join(os.getcwd(), '.env')
    if os.path.exists(env_file):
        print("✅ .env file found")
        checks_passed += 1
    else:
        print("❌ .env file not found")
        print("   Please create a .env file with your configuration")

    # Check 2: Essential environment variables
    total_checks += 1
    essential_vars = ['SECRET_KEY', 'DATABASE_URL']
    missing_vars = []

    for var in essential_vars:
        if not os.getenv(var):
            missing_vars.append(var)

    if not missing_vars:
        print("✅ Essential environment variables are set")
        checks_passed += 1
    else:
        print(f"❌ Missing essential environment variables: {', '.join(missing_vars)}")

    # Check 3: Database connectivity
    total_checks += 1
    try:
        from models.database import db
        app = create_app()
        with app.app_context():
            # Use text() for SQLAlchemy 1.4+ compatibility
            from sqlalchemy import text
            db.session.execute(text("SELECT 1"))
        print("✅ Database connection successful")
        checks_passed += 1
    except Exception as e:
        print(f"❌ Database connection failed: {str(e)}")

    # Check 4: Logs directory
    total_checks += 1
    logs_dir = os.path.join(os.getcwd(), 'logs')
    if os.path.exists(logs_dir):
        print("✅ Logs directory exists")
        checks_passed += 1
    else:
        try:
            os.makedirs(logs_dir, exist_ok=True)
            print("✅ Logs directory created")
            checks_passed += 1
        except Exception as e:
            print(f"❌ Failed to create logs directory: {str(e)}")

    # Check 5: Static files directory
    total_checks += 1
    static_dir = os.path.join(os.getcwd(), 'app', 'static')
    if os.path.exists(static_dir):
        print("✅ Static files directory exists")
        checks_passed += 1
    else:
        print("❌ Static files directory not found")

    # Summary
    print(f"\n📊 Startup Check Results: {checks_passed}/{total_checks} checks passed")

    if checks_passed < total_checks:
        print("\n⚠️  Some checks failed. The application may not work correctly.")
        print("   Please address the issues above before proceeding.")
        return False

    print("🎉 All startup checks passed! Starting application...\n")
    return True

# Run startup checks
if not run_startup_checks():
    print("❌ Startup checks failed. Exiting...")
    sys.exit(1)

# Create and run the application
app = create_app()

if __name__ == '__main__':
    # Restarting the application to apply database migrations
    print("🚀 Starting AI Music Empire...")
    app.run(debug=True, port=5000)
