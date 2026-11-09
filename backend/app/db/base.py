"""The project's SQLAlchemy declarative base.

This is the one thing in this module: no models, no columns, no table metadata beyond what
DeclarativeBase itself provides. Domain models (SecurityEvent, Alert, Incident, ...) are later work —
they will subclass Base to get ORM table mapping, but none exist yet.
"""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base class for all future ORM-mapped domain models."""
