from alembic import op
import sqlalchemy as sa

revision = "0007"
down_revision = "0006"


def upgrade():
    op.create_table("jira_imports",
        sa.Column("ticket_id", sa.String(36), sa.ForeignKey("tickets.id"), primary_key=True),
        sa.Column("tenant_id", sa.String(36), sa.ForeignKey("tenants.id"), nullable=False),
        sa.Column("site", sa.String(253), nullable=False),
        sa.Column("issue_key", sa.String(32), nullable=False),
        sa.UniqueConstraint("tenant_id", "site", "issue_key", name="uq_jira_import"))


def downgrade():
    op.drop_table("jira_imports")
