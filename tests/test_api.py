"""Exercise every public API endpoint and its primary validation paths."""

from datetime import datetime, timedelta, timezone


def make_node(client, name):
    response = client.post("/nodes", json={"name": name})
    assert response.status_code == 201
    return response.json()


def test_health_endpoints(client):
    assert client.get("/health/live").json() == {"status": "ok"}
    assert client.get("/health/ready").status_code == 200


def test_create_and_list_nodes(client):
    node = client.post("/nodes", json={"name": " ServerA "})
    assert node.status_code == 201
    assert node.json()["name"] == "ServerA"
    assert client.get("/nodes").json() == [node.json()]
    assert client.post("/nodes", json={"name": "ServerA"}).status_code == 400
    assert client.post("/nodes", json={"name": "  "}).status_code == 400


def test_create_and_list_edges(client):
    make_node(client, "A")
    make_node(client, "B")
    created = client.post("/edges", json={"source": "A", "destination": "B", "latency": 3.5})
    assert created.status_code == 201
    assert created.json()["latency"] == 3.5
    assert client.get("/edges").json() == [created.json()]
    assert client.post("/edges", json={"source": "A", "destination": "B", "latency": 3}).status_code == 400
    assert client.post("/edges", json={"source": "A", "destination": "missing", "latency": 3}).status_code == 400
    assert client.post("/edges", json={"source": "A", "destination": "B", "latency": 0}).status_code == 422


def test_shortest_directed_route_and_same_node(client):
    for name in ("A", "B", "C"):
        make_node(client, name)
    for source, destination, latency in (("A", "B", 2), ("B", "C", 3), ("A", "C", 9)):
        assert client.post("/edges", json={"source": source, "destination": destination, "latency": latency}).status_code == 201
    response = client.post("/routes/shortest", json={"source": "A", "destination": "C"})
    assert response.status_code == 200
    assert response.json() == {"total_latency": 5, "path": ["A", "B", "C"]}
    assert client.post("/routes/shortest", json={"source": "C", "destination": "A"}).status_code == 404
    assert client.post("/routes/shortest", json={"source": "A", "destination": "A"}).json() == {"total_latency": 0, "path": ["A"]}
    assert client.post("/routes/shortest", json={"source": "missing", "destination": "A"}).status_code == 400


def test_history_filters_and_records_no_path(client):
    make_node(client, "A")
    make_node(client, "B")
    client.post("/routes/shortest", json={"source": "A", "destination": "B"})
    response = client.get("/routes/history", params={"source": "A", "destination": "B", "limit": 5})
    assert response.status_code == 200
    record = response.json()[0]
    assert record["status"] == "no_path"
    assert record["path"] is None and record["total_latency"] is None
    assert client.get("/routes/history", params={"date_from": (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()}).json() == []
    assert client.get("/routes/history", params={"limit": 0}).status_code == 422


def test_delete_edge_and_node_cascades(client):
    a, b = make_node(client, "A"), make_node(client, "B")
    edge = client.post("/edges", json={"source": "A", "destination": "B", "latency": 1}).json()
    assert client.delete(f"/edges/{edge['id']}").status_code == 204
    edge = client.post("/edges", json={"source": "A", "destination": "B", "latency": 1}).json()
    assert client.delete(f"/nodes/{a['id']}").status_code == 204
    assert client.get("/edges").json() == []
    assert client.delete(f"/edges/{edge['id']}").status_code == 404
    assert client.delete(f"/nodes/{b['id'] + 100}").status_code == 404
