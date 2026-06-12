from typing import List, Optional

from sqlalchemy.orm import Session

from models import User
from repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    def __init__(self, db: Session) -> None:
        super().__init__(db, User)

    def get_by_email(self, email: str) -> Optional[User]:
        return self.db.query(User).filter(User.email == email).first()

    def get_by_tenant(self, tenant_id: int) -> List[User]:
        return self.db.query(User).filter(User.id == tenant_id).all()
