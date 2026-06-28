"""Initialize all database tables."""

from app.database.base import Base
from app.database.db import engine

# Import all models so SQLAlchemy registers them
import app.database.models  # noqa: F401


def main():
    if engine is None:
        raise RuntimeError("Database engine is not initialized. Check DATABASE_URL.")

    print("Creating database tables...")
    Base.metadata.create_all(bind=engine)
    print("Database initialized successfully!")


if __name__ == "__main__":
    main()