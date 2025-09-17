#!/usr/bin/env python3
"""
Database Creation Script
Creates all database tables from SQLAlchemy models.
"""

from app import create_app
from models.database import db

def create_database():
    """Create all database tables."""
    print("🔧 Creating database tables...")

    # Create Flask app
    app = create_app()

    with app.app_context():
        # Create all tables
        db.create_all()
        print("✅ All database tables created successfully!")

        # Verify tables were created
        from sqlalchemy import inspect
        inspector = inspect(db.engine)

        tables = inspector.get_table_names()
        print(f"📊 Created {len(tables)} tables:")
        for table in sorted(tables):
            print(f"   - {table}")

if __name__ == "__main__":
    create_database()
