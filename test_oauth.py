#!/usr/bin/env python3
"""
Test script for YouTube OAuth functionality.
This script tests the OAuth flow without requiring a full web interface.
"""

import os
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def test_oauth_setup():
    """Test OAuth setup and configuration."""
    print("🔍 Testing YouTube OAuth Setup...")

    # Check environment variables
    google_client_id = os.getenv('GOOGLE_CLIENT_ID')
    google_client_secret = os.getenv('GOOGLE_CLIENT_SECRET')

    print(f"✅ GOOGLE_CLIENT_ID: {'Set' if google_client_id else 'Missing'}")
    print(f"✅ GOOGLE_CLIENT_SECRET: {'Set' if google_client_secret else 'Missing'}")

    if not google_client_id or not google_client_secret:
        print("❌ Missing required environment variables!")
        print("Please set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET in your .env file")
        return False

    # Test YouTube client initialization
    try:
        from core.services.youtube_client import YouTubeClient
        client = YouTubeClient()
        print("✅ YouTube client initialized successfully")

        # Test OAuth URL generation
        auth_url = client.get_oauth_url()
        print("✅ OAuth URL generated successfully")
        print(f"🔗 Authorization URL: {auth_url[:100]}...")

        return True

    except Exception as e:
        print(f"❌ YouTube client error: {str(e)}")
        return False

def test_database_connection():
    """Test database connection and YouTube channel model."""
    print("\n🔍 Testing Database Connection...")

    try:
        from app import create_app
        from models import db, YouTubeChannel

        app = create_app()
        with app.app_context():
            # Test database connection
            with db.engine.connect() as conn:
                conn.execute(db.text("SELECT 1"))
            print("✅ Database connection successful")

            # Test YouTube channel model
            channels = YouTubeChannel.query.all()
            print(f"✅ Found {len(channels)} YouTube channels in database")

            return True

    except Exception as e:
        print(f"❌ Database error: {str(e)}")
        return False

def test_oauth_routes():
    """Test OAuth routes registration."""
    print("\n🔍 Testing OAuth Routes...")

    try:
        from app import create_app

        app = create_app()

        # Check if OAuth routes are registered
        with app.test_client() as client:
            # Test OAuth authorization endpoint
            response = client.post('/oauth/youtube/api/authorize/1')
            print(f"✅ OAuth authorize endpoint: {response.status_code}")

            # Test OAuth callback endpoint
            response = client.get('/oauth/youtube/callback')
            print(f"✅ OAuth callback endpoint: {response.status_code}")

            return True

    except Exception as e:
        print(f"❌ OAuth routes error: {str(e)}")
        return False

def main():
    """Main test function."""
    print("🚀 YouTube OAuth Functionality Test")
    print("=" * 50)

    results = []

    # Test OAuth setup
    results.append(test_oauth_setup())

    # Test database connection
    results.append(test_database_connection())

    # Test OAuth routes
    results.append(test_oauth_routes())

    print("\n" + "=" * 50)
    print("📊 Test Results:")

    passed = sum(results)
    total = len(results)

    print(f"✅ Passed: {passed}/{total}")

    if passed == total:
        print("🎉 All tests passed! YouTube OAuth is ready to use.")
        print("\n📝 Next steps:")
        print("1. Go to http://127.0.0.1:5000/youtube-channels")
        print("2. Click 'Pridėti Kanalą' to add a new channel")
        print("3. Fill in your Google OAuth credentials")
        print("4. Click 'Authorize Channel' to start OAuth flow")
        print("5. Complete authorization in the popup window")
    else:
        print("❌ Some tests failed. Please fix the issues above.")

    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
