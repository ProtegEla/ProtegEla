"""make_reports_author_id_nullable

Revision ID: 833d1e1a5e21
Revises: 0010_expand_ssp_categories
Create Date: 2026-11-29 20:47:42.584548

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
import geoalchemy2


# revision identifiers, used by Alembic.
revision: str = '833d1e1a5e21'
down_revision: Union[str, None] = '0010_expand_ssp_categories'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.alter_column("reports", "author_id", nullable=True)


def downgrade() -> None:
    op.alter_column("reports", "author_id", nullable=False)
