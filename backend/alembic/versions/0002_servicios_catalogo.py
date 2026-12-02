"""servicios con categoria, imagen y estado activo"""
import sqlalchemy as sa
from alembic import op

revision = "0002_servicios_catalogo"
down_revision = "0001_baseline"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "services",
        sa.Column("category", sa.String(length=20), nullable=False, server_default="CORTE"),
    )
    op.add_column("services", sa.Column("image_url", sa.String(length=255), nullable=True))
    op.add_column(
        "services",
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
    )
    op.execute("UPDATE services SET category = 'COLOR' WHERE name = 'Tinte Completo'")
    op.execute(
        "UPDATE services SET category = 'TRATAMIENTO' WHERE name = 'Tratamiento Capilar'"
    )
    op.alter_column("services", "category", server_default=None)


def downgrade() -> None:
    op.drop_column("services", "is_active")
    op.drop_column("services", "image_url")
    op.drop_column("services", "category")
