"""Compatibility exports for all ORM models.

The concrete model definitions live in ``app.database.models`` as one class per
file. This module keeps older imports such as ``app.database.models`` working.
"""

from app.database.models import *  # noqa: F401,F403
