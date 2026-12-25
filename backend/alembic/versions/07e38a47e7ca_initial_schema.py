"""Initial schema

Revision ID: 07e38a47e7ca
Revises: 
Create Date: 2026-10-08 01:44:54.473569

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '07e38a47e7ca'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # This is the initial schema migration. SQLAlchemy model metadata is the
    # source of truth for the MVP's tables and constraints.
    from app.db.database import Base
    import app.models  # noqa: F401 - register all ORM models

    Base.metadata.create_all(bind=op.get_bind())


def downgrade() -> None:
    from app.db.database import Base
    import app.models  # noqa: F401 - register all ORM models

    Base.metadata.drop_all(bind=op.get_bind())
