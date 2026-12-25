from alembic import op
import sqlalchemy as sa

revision = "0008"
down_revision = "0007"


def upgrade():
    op.add_column("knowledge_chunks", sa.Column("embedding_model", sa.String(100), nullable=True))
    op.execute("UPDATE knowledge_chunks SET embedding_model = 'hashed-token-v1' WHERE embedding IS NOT NULL")


def downgrade():
    op.drop_column("knowledge_chunks", "embedding_model")
