from abc import ABC, abstractmethod
from copy import deepcopy
from uuid import UUID

from backend.backend2.db import DatabaseConnection
from backend.backend2.models import User


class UserDAO(ABC):
    """Interface for User persistence (single-user lookup/authentication only)."""

    @abstractmethod
    def findById(self, user_id: UUID) -> User | None:
        raise NotImplementedError

    @abstractmethod
    def findByLogin(self, identifier: str) -> User | None:
        raise NotImplementedError

    @abstractmethod
    def save(self, user: User) -> None:
        raise NotImplementedError


class UserDAOImpl(UserDAO):
    """Neon PostgreSQL implementation of UserDAO."""

    def __init__(self, connection: DatabaseConnection, readOnly: bool = False):
        self.connection = connection
        self.readOnly = readOnly
        if not self.readOnly:
            self._ensure_schema()

    def _ensure_schema(self) -> None:
        def _create() -> None:
            self.connection.executeUpdate(
                """
                CREATE TABLE IF NOT EXISTS users (
                    user_id UUID PRIMARY KEY,
                    username VARCHAR(64) NOT NULL,
                    email VARCHAR(120) NOT NULL,
                    password_hash TEXT NOT NULL,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                );
                """
            )
            self.connection.executeUpdate(
                """
                CREATE UNIQUE INDEX IF NOT EXISTS idx_users_username_lower
                ON users (LOWER(username));
                """
            )
            self.connection.executeUpdate(
                """
                CREATE UNIQUE INDEX IF NOT EXISTS idx_users_email_lower
                ON users (LOWER(email));
                """
            )

        self.connection.inTransaction(_create)

    def _hydrate(self, row: dict) -> User:
        uid = row["user_id"] if isinstance(row["user_id"], UUID) else UUID(str(row["user_id"]))
        return User(
            user_id=uid,
            username=row["username"],
            email=row["email"],
            password_hash=row["password_hash"],
        )

    def findById(self, user_id: UUID) -> User | None:
        rows = self.connection.query(
            """
            SELECT user_id, username, email, password_hash
            FROM users
            WHERE user_id = %s;
            """,
            (user_id,),
        )
        return self._hydrate(rows[0]) if rows else None

    def findByLogin(self, identifier: str) -> User | None:
        cleaned = (identifier or "").strip()
        if not cleaned:
            return None
        rows = self.connection.query(
            """
            SELECT user_id, username, email, password_hash
            FROM users
            WHERE LOWER(username) = LOWER(%s) OR LOWER(email) = LOWER(%s)
            LIMIT 1;
            """,
            (cleaned, cleaned),
        )
        return self._hydrate(rows[0]) if rows else None

    def save(self, user: User) -> None:
        if self.readOnly:
            raise PermissionError("UserDAOImpl is in read-only mode.")
        self.connection.executeUpdate(
            """
            INSERT INTO users (user_id, username, email, password_hash)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (user_id) DO UPDATE
            SET username = EXCLUDED.username,
                email = EXCLUDED.email,
                password_hash = EXCLUDED.password_hash;
            """,
            (user.user_id, user.username, user.email, user.password_hash),
        )


class InMemoryUserDAO(UserDAO):
    def __init__(self) -> None:
        self._store: dict[UUID, User] = {}

    def findById(self, user_id: UUID) -> User | None:
        found = self._store.get(user_id)
        return deepcopy(found) if found else None

    def findByLogin(self, identifier: str) -> User | None:
        target = (identifier or "").strip().lower()
        for user in self._store.values():
            if user.username.lower() == target or user.email.lower() == target:
                return deepcopy(user)
        return None

    def save(self, user: User) -> None:
        self._store[user.user_id] = deepcopy(user)