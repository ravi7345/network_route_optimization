"""Define the network API endpoints and connect them to service operations."""

from datetime import datetime

from fastapi import APIRouter, HTTPException, Query, Response
from sqlalchemy import select, text

from app.db.session import SessionLocal, engine
from app.models import Edge, Node, RouteHistory
from app.schemas.network import EdgeCreate, NodeCreate, RouteRequest
from app.services.network_service import add_edge, add_node, list_edges, list_nodes, shortest_route

router = APIRouter()


@router.get("/health/live", tags=["Health"], summary="Check API liveness")
def live():
    return {"status": "ok"}


@router.get("/health/ready", tags=["Health"], summary="Check database readiness")
def ready():
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT extversion FROM pg_extension WHERE extname='pgrouting'")).scalar_one()
        return {"status": "ready"}
    except Exception as exc:
        raise HTTPException(503, detail={"error": "Database or pgRouting unavailable"}) from exc


@router.post("/nodes", status_code=201, tags=["Nodes"], summary="Create a node")
def create_node(body: NodeCreate):
    db = SessionLocal()
    try:
        result = add_node(db, body.name)
        db.commit()
        return result
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


@router.post("/edges", status_code=201, tags=["Edges"], summary="Create a directed edge")
def create_edge(body: EdgeCreate):
    db = SessionLocal()
    try:
        result = add_edge(db, body.source, body.destination, body.latency)
        db.commit()
        return result
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


@router.post("/routes/shortest", tags=["Routes"], summary="Find the shortest route")
def route(body: RouteRequest):
    db = SessionLocal()
    try:
        result = shortest_route(db, body.source, body.destination)
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
    if result["path"] is None:
        raise HTTPException(404, detail={"error": f"No path exists between {body.source} and {body.destination}"})
    return result


@router.get("/routes/history", tags=["Routes"], summary="List route query history")
def history(
    source: str | None = None,
    destination: str | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    limit: int = Query(100, ge=1, le=1000),
):
    db = SessionLocal()
    try:
        stmt = select(RouteHistory)
        if source is not None:
            stmt = stmt.where(RouteHistory.source == source)
        if destination is not None:
            stmt = stmt.where(RouteHistory.destination == destination)
        if date_from is not None:
            stmt = stmt.where(RouteHistory.created_at >= date_from)
        if date_to is not None:
            stmt = stmt.where(RouteHistory.created_at <= date_to)
        items = db.scalars(
            stmt.order_by(RouteHistory.created_at.desc(), RouteHistory.id.desc()).limit(limit)
        ).all()
        return [
            {
                "id": item.id,
                "source": item.source,
                "destination": item.destination,
                "status": item.status,
                "total_latency": item.total_latency,
                "path": item.path,
                "created_at": item.created_at,
            }
            for item in items
        ]
    finally:
        db.close()


@router.get("/nodes", tags=["Nodes"], summary="List nodes")
def get_nodes():
    db = SessionLocal()
    try:
        return list_nodes(db)
    finally:
        db.close()


@router.get("/edges", tags=["Edges"], summary="List directed edges")
def get_edges():
    db = SessionLocal()
    try:
        return list_edges(db)
    finally:
        db.close()


@router.delete("/edges/{edge_id}", status_code=204, tags=["Edges"], summary="Delete an edge")
def remove_edge(edge_id: int):
    db = SessionLocal()
    try:
        edge = db.get(Edge, edge_id)
        if edge is None:
            raise HTTPException(404, detail={"error": "Edge not found"})
        db.delete(edge)
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
    return Response(status_code=204)


@router.delete("/nodes/{node_id}", status_code=204, tags=["Nodes"], summary="Delete a node and its edges")
def remove_node(node_id: int):
    db = SessionLocal()
    try:
        node = db.get(Node, node_id)
        if node is None:
            raise HTTPException(404, detail={"error": "Node not found"})
        db.delete(node)
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
    return Response(status_code=204)
