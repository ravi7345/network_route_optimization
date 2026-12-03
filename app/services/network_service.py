"""Implement node, edge, and shortest-route operations."""

from fastapi import HTTPException
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Edge, Node, RouteHistory


def add_node(db: Session, raw_name: str) -> dict:
    name = raw_name.strip()
    if not name:
        raise HTTPException(400, detail={"error": "Name is required"})
    row = Node(name=name)
    db.add(row)
    try:
        db.flush()
    except IntegrityError as exc:
        raise HTTPException(400, detail={"error": "Duplicate node name"}) from exc
    return {"id": row.id, "name": row.name}


def add_edge(db: Session, source: str, destination: str, latency: float) -> dict:
    nodes = {n.name: n for n in db.scalars(select(Node).where(Node.name.in_([source, destination])))}
    if source not in nodes or destination not in nodes:
        raise HTTPException(400, detail={"error": "Source or destination node not found"})
    edge = Edge(source_id=nodes[source].id, destination_id=nodes[destination].id, latency=latency)
    db.add(edge)
    try:
        db.flush()
    except IntegrityError as exc:
        raise HTTPException(400, detail={"error": "Duplicate edge"}) from exc
    return {"id": edge.id, "source": source, "destination": destination, "latency": latency}


def shortest_route(db: Session, source: str, destination: str) -> dict:
    nodes = {n.name: n for n in db.scalars(select(Node).where(Node.name.in_([source, destination])))}
    if source not in nodes or destination not in nodes:
        raise HTTPException(400, detail={"error": "Invalid or non-existent nodes"})
    src, dst = nodes[source].id, nodes[destination].id
    if src == dst:
        latency, path = 0.0, [source]
    else:
        rows = db.execute(text("""SELECT seq, node, agg_cost FROM pgr_dijkstra(
            'SELECT id, source_id AS source, destination_id AS target, latency AS cost FROM edges', :src, :dst, directed := true) ORDER BY seq"""), {"src": src, "dst": dst}).all()
        ids = [row.node for row in rows]
        if ids:
            names: dict[int, str] = {
                node_id: name
                for node_id, name in db.execute(
                    select(Node.id, Node.name).where(Node.id.in_(ids))
                ).all()
            }
            path, latency = [names[i] for i in ids], float(rows[-1].agg_cost)
        else:
            path, latency = None, None
    db.add(RouteHistory(source=source, destination=destination, status="found" if path is not None else "no_path", total_latency=latency, path=path))
    db.flush()
    return {"total_latency": latency, "path": path}


def list_nodes(db: Session) -> list[dict]:
    return [{"id": n.id, "name": n.name} for n in db.scalars(select(Node).order_by(Node.id))]


def list_edges(db: Session) -> list[dict]:
    rows = db.execute(text("SELECT e.id, s.name AS source, d.name AS destination, e.latency FROM edges e JOIN nodes s ON s.id=e.source_id JOIN nodes d ON d.id=e.destination_id ORDER BY e.id"))
    return [dict(row._mapping) for row in rows]
