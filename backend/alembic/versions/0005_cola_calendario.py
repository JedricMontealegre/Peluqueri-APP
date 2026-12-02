"""cola de sincronizacion con Google Calendar en PostgreSQL"""
import sqlalchemy as sa
from alembic import op

revision = "0005_cola_calendario"
down_revision = "0004_sin_traslape"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "appointments", sa.Column("google_event_id", sa.String(length=255), nullable=True)
    )
    op.create_table(
        "calendar_sync_tasks",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "appointment_id",
            sa.Integer(),
            sa.ForeignKey("appointments.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("action", sa.String(length=20), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="PENDING"),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column(
            "next_attempt_at", sa.DateTime(), nullable=False, server_default=sa.text("now()")
        ),
        sa.Column("last_error", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.text("now()")),
        sa.Column("processed_at", sa.DateTime(), nullable=True),
    )
    op.create_index("ix_calendar_sync_tasks_id", "calendar_sync_tasks", ["id"])
    op.create_index(
        "ix_calendar_tasks_pending", "calendar_sync_tasks", ["status", "next_attempt_at"]
    )


def downgrade() -> None:
    op.drop_index("ix_calendar_tasks_pending", table_name="calendar_sync_tasks")
    op.drop_index("ix_calendar_sync_tasks_id", table_name="calendar_sync_tasks")
    op.drop_table("calendar_sync_tasks")
    op.drop_column("appointments", "google_event_id")
