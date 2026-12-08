from uuid import UUID

from backend.backend2.models import User
from backend.backend2.security import hash_password, verify_password
from backend.backend2.user_dao import UserDAO


class AuthService:
    """Handles user registration and credential verification."""

    def __init__(self, userDAO: UserDAO):
        self.userDAO = userDAO

    def register(
        self,
        username: str,
        email: str,
        password: str,
        confirm_password: str | None = None,
    ) -> User:
        if confirm_password is not None and password != confirm_password:
            raise ValueError("Passwords do not match.")

        if self.userDAO.findByLogin(username) is not None:
            raise ValueError("That username is already taken.")

        if self.userDAO.findByLogin(email) is not None:
            raise ValueError("An account with that email already exists.")

        user = User(
            username=username,
            email=email,
            password_hash=hash_password(password),
        )
        self.userDAO.save(user)
        return user

    def login(self, identifier: str, password: str) -> User:
        user = self.userDAO.findByLogin(identifier)
        if user is None or not verify_password(password, user.password_hash):
            raise ValueError("Invalid username/email or password.")
        return user

    def getUser(self, user_id: str) -> User | None:
        try:
            uid = UUID(str(user_id))
        except ValueError:
            return None
        return self.userDAO.findById(uid)