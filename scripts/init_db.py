"""Initialize all database tables."""

import logging

from app.database.base import Base
from app.database.db import engine

# Import all models so SQLAlchemy registers them
import app.database.models  # noqa: F401

logger = logging.getLogger(__name__)


def main():
    if engine is None:
        raise RuntimeError("Database engine is not initialized. Check DATABASE_URL.")

    logger.info("Creating database tables...")
    Base.metadata.create_all(bind=engine)
    logger.info("Database initialized successfully!")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
