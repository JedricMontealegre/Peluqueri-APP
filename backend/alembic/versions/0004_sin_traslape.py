"""restriccion de exclusion para que las citas de un peluquero no se traslapen"""
from alembic import op

revision = "0004_sin_traslape"
down_revision = "0003_citas_multiservicio"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS btree_gist")
    op.execute(
        """
        ALTER TABLE appointments
        ADD CONSTRAINT ex_no_overlap_per_hairdresser
        EXCLUDE USING gist (
            hairdresser_id WITH =,
            tsrange(appointment_date + start_time, appointment_date + end_time, '[)') WITH &&
        )
        WHERE (status <> 'CANCELLED')
        """
    )


def downgrade() -> None:
    op.execute(
        "ALTER TABLE appointments DROP CONSTRAINT IF EXISTS ex_no_overlap_per_hairdresser"
    )
