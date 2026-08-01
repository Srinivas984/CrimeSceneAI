"""durable processing job tables"""

from alembic import op
from sqlalchemy import text

revision = "0002_processing_jobs"
down_revision = "0001_production_hardening"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(text("CREATE TABLE IF NOT EXISTS processing_jobs (id VARCHAR PRIMARY KEY, case_id VARCHAR NOT NULL UNIQUE, status VARCHAR NOT NULL, progress INTEGER NOT NULL DEFAULT 0, current_stage VARCHAR, retry_count INTEGER NOT NULL DEFAULT 0, cancel_requested BOOLEAN NOT NULL DEFAULT 0, error VARCHAR, created_at DATETIME NOT NULL, started_at DATETIME, completed_at DATETIME, updated_at DATETIME NOT NULL, FOREIGN KEY(case_id) REFERENCES cases(id))"))
    op.execute(text("CREATE TABLE IF NOT EXISTS job_stages (id VARCHAR PRIMARY KEY, job_id VARCHAR NOT NULL, name VARCHAR NOT NULL, status VARCHAR NOT NULL, percentage INTEGER NOT NULL DEFAULT 0, started_at DATETIME, completed_at DATETIME, duration_seconds FLOAT, error VARCHAR, FOREIGN KEY(job_id) REFERENCES processing_jobs(id))"))
    op.execute(text("CREATE TABLE IF NOT EXISTS job_logs (id VARCHAR PRIMARY KEY, job_id VARCHAR NOT NULL, level VARCHAR NOT NULL, message VARCHAR NOT NULL, created_at DATETIME NOT NULL, FOREIGN KEY(job_id) REFERENCES processing_jobs(id))"))
    for statement in ("CREATE INDEX IF NOT EXISTS ix_processing_jobs_status ON processing_jobs (status)", "CREATE INDEX IF NOT EXISTS ix_processing_jobs_case_id ON processing_jobs (case_id)", "CREATE INDEX IF NOT EXISTS ix_job_stages_job_id ON job_stages (job_id)", "CREATE INDEX IF NOT EXISTS ix_job_logs_job_id ON job_logs (job_id)"):
        op.execute(text(statement))


def downgrade() -> None:
    op.execute(text("DROP TABLE IF EXISTS job_logs")); op.execute(text("DROP TABLE IF EXISTS job_stages")); op.execute(text("DROP TABLE IF EXISTS processing_jobs"))
