from sqlalchemy.orm import Session
from typing import Optional, List
from app.models.user import User, UserRole
from app.utils.password import hash_password
import uuid


class UserRepository:
    def __init__(self, db: Session):
        self.db = db
    
    def create(
        self,
        username: str,
        email: str,
        password_hash: str,
        role: UserRole = UserRole.viewer
    ) -> User:
        """Create a new user with password hash."""
        user = User(
            id=uuid.uuid4(),
            username=username,
            email=email,
            password_hash=password_hash,
            role=role
        )
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user
    
    def get_by_id(self, user_id: uuid.UUID) -> Optional[User]:
        """Get user by ID."""
        return self.db.query(User).filter(User.id == user_id).first()
    
    def get_by_username(self, username: str) -> Optional[User]:
        """Get user by username."""
        return self.db.query(User).filter(User.username == username).first()
    
    def get_by_email(self, email: str) -> Optional[User]:
        """Get user by email."""
        return self.db.query(User).filter(User.email == email).first()
    
    def get_all(self, skip: int = 0, limit: int = 100) -> List[User]:
        """Get all users with pagination."""
        return self.db.query(User).offset(skip).limit(limit).all()
    
    def update(
        self,
        user_id: uuid.UUID,
        username: Optional[str] = None,
        email: Optional[str] = None,
        password: Optional[str] = None,
        role: Optional[UserRole] = None
    ) -> Optional[User]:
        """Update user information."""
        user = self.get_by_id(user_id)
        if not user:
            return None
        
        if username is not None:
            user.username = username
        if email is not None:
            user.email = email
        if password is not None:
            user.password_hash = hash_password(password)
        if role is not None:
            user.role = role
        
        self.db.commit()
        self.db.refresh(user)
        return user
    
    def delete(self, user_id: uuid.UUID) -> bool:
        """Delete a user."""
        user = self.get_by_id(user_id)
        if not user:
            return False
        
        self.db.delete(user)
        self.db.commit()
        return True
