"""estructura inicial: usuarios, servicios, horarios y citas"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0001_baseline"
down_revision = None
branch_labels = None
depends_on = None

user_role = postgresql.ENUM(
    "ADMIN", "HAIRDRESSER", "CLIENT", name="userrole", create_type=False
)
appointment_status = postgresql.ENUM(
    "CONFIRMED", "CANCELLED", "COMPLETED", name="appointmentstatus", create_type=False
)


def _table_missing(name: str) -> bool:
    return not sa.inspect(op.get_bind()).has_table(name)


def upgrade() -> None:
    bind = op.get_bind()
    user_role.create(bind, checkfirst=True)
    appointment_status.create(bind, checkfirst=True)

    if _table_missing("users"):
        op.create_table(
            "users",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("full_name", sa.String(length=100), nullable=False),
            sa.Column("email", sa.String(length=120), nullable=False),
            sa.Column("phone", sa.String(length=20), nullable=True),
            sa.Column("hashed_password", sa.String(length=255), nullable=False),
            sa.Column("role", user_role, nullable=False),
            sa.Column("is_active", sa.Boolean(), nullable=True),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index(op.f("ix_users_id"), "users", ["id"], unique=False)
        op.create_index(op.f("ix_users_email"), "users", ["email"], unique=True)

    if _table_missing("services"):
        op.create_table(
            "services",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("name", sa.String(length=80), nullable=False),
            sa.Column("description", sa.String(length=255), nullable=True),
            sa.Column("duration_minutes", sa.Integer(), nullable=False),
            sa.Column("price", sa.Float(), nullable=False),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("name"),
        )
        op.create_index(op.f("ix_services_id"), "services", ["id"], unique=False)

    if _table_missing("schedules"):
        op.create_table(
            "schedules",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("hairdresser_id", sa.Integer(), nullable=False),
            sa.Column("day_of_week", sa.Integer(), nullable=False),
            sa.Column("start_time", sa.Time(), nullable=False),
            sa.Column("end_time", sa.Time(), nullable=False),
            sa.Column("is_available", sa.Boolean(), nullable=True),
            sa.ForeignKeyConstraint(["hairdresser_id"], ["users.id"]),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index(op.f("ix_schedules_id"), "schedules", ["id"], unique=False)

    if _table_missing("appointments"):
        op.create_table(
            "appointments",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("hairdresser_id", sa.Integer(), nullable=False),
            sa.Column("service_id", sa.Integer(), nullable=False),
            sa.Column("client_id", sa.Integer(), nullable=True),
            sa.Column("guest_name", sa.String(length=100), nullable=True),
            sa.Column("guest_phone", sa.String(length=20), nullable=True),
            sa.Column("guest_email", sa.String(length=120), nullable=True),
            sa.Column("appointment_date", sa.Date(), nullable=False),
            sa.Column("start_time", sa.Time(), nullable=False),
            sa.Column("end_time", sa.Time(), nullable=False),
            sa.Column("status", appointment_status, nullable=False),
            sa.ForeignKeyConstraint(["client_id"], ["users.id"]),
            sa.ForeignKeyConstraint(["hairdresser_id"], ["users.id"]),
            sa.ForeignKeyConstraint(["service_id"], ["services.id"]),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint(
                "hairdresser_id",
                "appointment_date",
                "start_time",
                name="uq_hairdresser_slot",
            ),
        )
        op.create_index(
            op.f("ix_appointments_id"), "appointments", ["id"], unique=False
        )


def downgrade() -> None:
    bind = op.get_bind()
    op.drop_table("appointments")
    op.drop_table("schedules")
    op.drop_table("services")
    op.drop_table("users")
    appointment_status.drop(bind, checkfirst=True)
    user_role.drop(bind, checkfirst=True)
