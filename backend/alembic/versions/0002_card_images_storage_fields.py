"""card_images: move to S3-compatible storage (add storage/metadata fields, drop generic hash)

Revision ID: 0002_card_images_storage_fields
Revises: 0001_initial_schema
Create Date: 2026-08-06

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0002_card_images_storage_fields"
down_revision: str | None = "0001_initial_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.drop_column("card_images", "hash")

    op.add_column("card_images", sa.Column("storage_key", sa.String(500), nullable=True))
    op.add_column("card_images", sa.Column("thumbnail_url", sa.Text(), nullable=True))
    op.add_column("card_images", sa.Column("width", sa.Integer(), nullable=True))
    op.add_column("card_images", sa.Column("height", sa.Integer(), nullable=True))
    op.add_column("card_images", sa.Column("mime_type", sa.String(100), nullable=True))
    op.add_column("card_images", sa.Column("file_size", sa.Integer(), nullable=True))
    op.add_column("card_images", sa.Column("sha256_hash", sa.String(64), nullable=True))

    op.create_unique_constraint("uq_card_images_storage_key", "card_images", ["storage_key"])
    op.create_unique_constraint("uq_card_images_sha256_hash", "card_images", ["sha256_hash"])


def downgrade() -> None:
    op.drop_constraint("uq_card_images_sha256_hash", "card_images", type_="unique")
    op.drop_constraint("uq_card_images_storage_key", "card_images", type_="unique")

    op.drop_column("card_images", "sha256_hash")
    op.drop_column("card_images", "file_size")
    op.drop_column("card_images", "mime_type")
    op.drop_column("card_images", "height")
    op.drop_column("card_images", "width")
    op.drop_column("card_images", "thumbnail_url")
    op.drop_column("card_images", "storage_key")

    op.add_column("card_images", sa.Column("hash", sa.String(255), nullable=True))
