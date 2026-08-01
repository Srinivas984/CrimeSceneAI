from sqlmodel import Session, select

from backend.models.user import User


class UserRepository:
    @staticmethod
    def get_by_username(session: Session, username: str) -> User | None:
        return session.exec(select(User).where(User.username == username)).first()

    @staticmethod
    def add(session: Session, user: User) -> None:
        session.add(user)
