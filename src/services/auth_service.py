
from typing import Optional

from src.database.database import (
    get_connection,
    DEFAULT_DB_PATH,
    verify_password,
)
from src.models.models import User


class AuthService:
    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or DEFAULT_DB_PATH

    def authenticate(self, username_or_email: str, password: str) -> Optional[User]:
        if not username_or_email or not password:
            return None

        clean_login = username_or_email.strip().lower()
        conn = get_connection(self.db_path)

        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT * FROM users
                WHERE LOWER(email) = ? OR LOWER(username) = ?
                """,
                (clean_login, clean_login),
            )

            row = cursor.fetchone()

            if not row:
                return None

            if not verify_password(password, row["password_hash"]):
                return None

            return User(
                id=row["id"],
                username=row["username"],
                email=row["email"],
                password_hash=row["password_hash"],
                full_name=row["full_name"],
                avatar_url=row["avatar_url"] or "",
                created_at=str(row["created_at"]),
            )
        finally:
            conn.close()
