#!/usr/bin/env python3
"""
Script to create an initial admin user for the AI Model Serving System.
"""
import sys
from sqlalchemy.orm import Session
from app.database import SessionLocal
from app.repositories.user_repository import UserRepository
from app.utils.password import hash_password


def create_admin_user(username: str, email: str, password: str):
    """Create an admin user."""
    db: Session = SessionLocal()
    try:
        user_repo = UserRepository(db)
        
        # Check if user already exists
        existing_user = user_repo.get_by_username(username)
        if existing_user:
            print(f"❌ User '{username}' already exists!")
            return False
        
        # Create the admin user
        user = user_repo.create(
            username=username,
            email=email,
            password_hash=hash_password(password),
            role="admin"
        )
        
        print(f"✅ Admin user created successfully!")
        print(f"   Username: {user.username}")
        print(f"   Email: {user.email}")
        print(f"   Role: {user.role}")
        return True
        
    except Exception as e:
        print(f"❌ Error creating user: {e}")
        return False
    finally:
        db.close()


if __name__ == "__main__":
    print("=== Create Admin User ===\n")
    
    # Default credentials
    username = input("Enter username (default: admin): ").strip() or "admin"
    email = input("Enter email (default: admin@example.com): ").strip() or "admin@example.com"
    password = input("Enter password (default: admin123): ").strip() or "admin123"
    
    print()
    create_admin_user(username, email, password)
