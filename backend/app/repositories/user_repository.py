from typing import Optional
from sqlalchemy.orm import Session
from app.models.user import User
from app.repositories.base_repository import BaseRepository

class UserRepository(BaseRepository[User]):
    def __init__(self, db: Session):
        super().__init__(User, db)

    def get_by_email(self, email: str) -> Optional[User]:
        """Get user by email"""
        return self.db.query(User).filter(User.email == email).first()

    def get_by_google_id(self, google_id: str) -> Optional[User]:
        """Get user by Google ID"""
        return self.db.query(User).filter(User.google_id == google_id).first()

    def create_or_update_from_google(self, google_id: str, email: str, display_name: str, avatar_url: str) -> User:
        """Create or update user from Google OAuth data"""
        user = self.get_by_google_id(google_id)
        if user:
            user.display_name = display_name
            user.avatar_url = avatar_url
            self.db.commit()
            self.db.refresh(user)
        else:
            user = self.create(
                google_id=google_id,
                email=email,
                display_name=display_name,
                avatar_url=avatar_url
            )
        return user