"""citas con varios servicios y totales"""
import sqlalchemy as sa
from alembic import op

revision = "0003_citas_multiservicio"
down_revision = "0002_servicios_catalogo"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "appointment_services",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "appointment_id",
            sa.Integer(),
            sa.ForeignKey("appointments.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("service_id", sa.Integer(), sa.ForeignKey("services.id"), nullable=False),
        sa.Column("category", sa.String(length=20), nullable=False),
        sa.Column("service_name", sa.String(length=80), nullable=False),
        sa.Column("price", sa.Float(), nullable=False),
        sa.Column("duration_minutes", sa.Integer(), nullable=False),
        sa.UniqueConstraint("appointment_id", "category", name="uq_appointment_category"),
    )
    op.create_index("ix_appointment_services_id", "appointment_services", ["id"])
    op.add_column(
        "appointments",
        sa.Column("total_price", sa.Float(), nullable=False, server_default="0"),
    )
    op.add_column(
        "appointments",
        sa.Column("total_duration_minutes", sa.Integer(), nullable=False, server_default="0"),
    )
    op.execute(
        """
        INSERT INTO appointment_services
            (appointment_id, service_id, category, service_name, price, duration_minutes)
        SELECT a.id, s.id, s.category, s.name, s.price, s.duration_minutes
        FROM appointments a JOIN services s ON s.id = a.service_id
        """
    )
    op.execute(
        """
        UPDATE appointments a
        SET total_price = s.price, total_duration_minutes = s.duration_minutes
        FROM services s WHERE s.id = a.service_id
        """
    )


def downgrade() -> None:
    op.drop_column("appointments", "total_duration_minutes")
    op.drop_column("appointments", "total_price")
    op.drop_index("ix_appointment_services_id", table_name="appointment_services")
    op.drop_table("appointment_services")
