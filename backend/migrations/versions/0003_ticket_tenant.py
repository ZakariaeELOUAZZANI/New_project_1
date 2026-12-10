from alembic import op
import sqlalchemy as sa

revision = "0003"
down_revision = "0002"

def upgrade():
    with op.batch_alter_table("tickets") as batch:
        batch.add_column(sa.Column("tenant_id", sa.String(36), nullable=True))
        batch.create_foreign_key("fk_tickets_tenant", "tenants", ["tenant_id"], ["id"])
        batch.create_index("ix_tickets_tenant_id", ["tenant_id"])

def downgrade():
    with op.batch_alter_table("tickets") as batch:
        batch.drop_index("ix_tickets_tenant_id")
        batch.drop_constraint("fk_tickets_tenant", type_="foreignkey")
        batch.drop_column("tenant_id")
