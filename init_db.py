#!/usr/bin/env python3
"""
Database initialization script for the recruitment bot.
Run this to create all database tables.
"""

from app import create_app
from app.models import Base
from app.db import engine
import os

def init_database():
    """Initialize the database with all tables"""
    app = create_app()
    
    with app.app_context():
        print("🚀 Initializing database...")
        print(f"Database URL: {app.config.get('DATABASE_URL', 'sqlite:///recruitment_bot.db')}")
        
        try:
            # Create all tables
            Base.metadata.create_all(engine)
            print("✅ Database tables created successfully!")
            
            # Create data directory if it doesn't exist
            os.makedirs('data', exist_ok=True)
            print("✅ Data directory created")
            
            print("\n🎯 Next steps:")
            print("1. Run: python run.py")
            print("2. Test: curl http://localhost:8000/health")
            print("3. Add sample data: curl -X POST http://localhost:8000/api/v1/batch/add_sample")
            
        except Exception as e:
            print(f"❌ Error creating database: {str(e)}")
            return False
    
    return True

if __name__ == "__main__":
    success = init_database()
    if success:
        print("\n🎉 Database initialization complete!")
    else:
        print("\n💥 Database initialization failed!")
        exit(1)
