"""
Declarative base for all SQLAlchemy models.
Import Base here and use it in every model so that
create_all() can discover all tables automatically.
"""
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass
