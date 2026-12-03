"""Create the initial graph and route-history database schema."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None

def upgrade():
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis")
    op.execute("CREATE EXTENSION IF NOT EXISTS pgrouting")
    op.create_table("nodes", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("name", sa.String(255), nullable=False, unique=True))
    op.create_table("edges", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("source_id", sa.Integer(), sa.ForeignKey("nodes.id", ondelete="CASCADE"), nullable=False), sa.Column("destination_id", sa.Integer(), sa.ForeignKey("nodes.id", ondelete="CASCADE"), nullable=False), sa.Column("latency", sa.Float(), nullable=False), sa.UniqueConstraint("source_id", "destination_id"))
    op.create_index("ix_edges_source_id", "edges", ["source_id"])
    op.create_index("ix_edges_destination_id", "edges", ["destination_id"])
    op.create_table("route_history", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("source", sa.String(255), nullable=False), sa.Column("destination", sa.String(255), nullable=False), sa.Column("status", sa.String(16), nullable=False), sa.Column("total_latency", sa.Float()), sa.Column("path", postgresql.JSONB()), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()))
    for column in ("source", "destination", "created_at"):
        op.create_index(f"ix_route_history_{column}", "route_history", [column])

def downgrade():
    op.drop_table("route_history")
    op.drop_table("edges")
    op.drop_table("nodes")
