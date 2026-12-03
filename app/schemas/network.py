"""Define validated request payloads for network API operations."""

from pydantic import BaseModel, Field


class NodeCreate(BaseModel):
    """Node creation request. Names are trimmed and remain case-sensitive."""

    name: str = Field(min_length=1, max_length=255)

    model_config = {"json_schema_extra": {"examples": [{"name": "ServerA"}]}}


class EdgeCreate(BaseModel):
    """Directed edge creation request with a positive latency value."""

    source: str
    destination: str
    latency: float = Field(gt=0, allow_inf_nan=False)

    model_config = {
        "json_schema_extra": {
            "examples": [{"source": "ServerA", "destination": "ServerB", "latency": 12.5}]
        }
    }


class RouteRequest(BaseModel):
    """Shortest-route query between two existing node names."""

    source: str
    destination: str

    model_config = {
        "json_schema_extra": {
            "examples": [{"source": "ServerA", "destination": "ServerD"}]
        }
    }
