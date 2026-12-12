from alembic import op
import sqlalchemy as sa
from pgvector.sqlalchemy import Vector

revision = "0005"
down_revision = "0004"

def upgrade():
    column_type = Vector(384) if op.get_bind().dialect.name == "postgresql" else sa.JSON()
    op.add_column("knowledge_chunks", sa.Column("embedding", column_type, nullable=True))

def downgrade():
    op.drop_column("knowledge_chunks", "embedding")
