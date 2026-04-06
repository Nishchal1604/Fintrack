"""
Create database tables (if missing) and an initial admin user.
Usage: from project root, with DATABASE_URL / admin env set:

  PYTHONPATH=. python -m app.seed
"""
import asyncio
import os

from sqlalchemy import select

from app.core.security import hash_password
from app.database import AsyncSessionLocal, Base, engine
from app.models.enums import UserRole
from app.models.user import User


async def main() -> None:
    admin_email = os.environ.get("FINTRACK_ADMIN_EMAIL", "admin@example.com")
    admin_password = os.environ.get("FINTRACK_ADMIN_PASSWORD", "change-me-now")

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSessionLocal() as session:
        existing = await session.execute(select(User.id).where(User.email == admin_email))
        if existing.scalar_one_or_none() is not None:
            print("Admin user already exists; skipping.")
            return
        user = User(
            email=admin_email,
            full_name="System Admin",
            role=UserRole.admin,
            is_active=True,
            hashed_password=hash_password(admin_password),
        )
        session.add(user)
        await session.commit()
        print(f"Created admin user: {admin_email}")


if __name__ == "__main__":
    asyncio.run(main())
