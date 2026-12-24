"""A06 & M11 Downstream Lineage Graph Blast-Radius Traversal Service (FR-040, FR-124, UAT-05)."""

from __future__ import annotations

import sqlite3
from typing import Any

from app.core.errors import NotFoundError
from app.db.connection import rows_to_list


def traverse_lineage_impact(conn: sqlite3.Connection, asset_id: str) -> dict[str, Any]:
    """Perform BFS over lineage_edges from root asset to compute downstream change impact / breach blast radius."""
    root = conn.execute("SELECT * FROM assets WHERE id = ?", (asset_id,)).fetchone()
    if not root:
        raise NotFoundError(f"Asset {asset_id} not found")

    edges = rows_to_list(conn.execute("SELECT * FROM lineage_edges").fetchall())
    assets_by_id = {a["id"]: dict(a) for a in conn.execute("SELECT * FROM assets").fetchall()}

    downstream: list[dict[str, Any]] = []
    visited = {asset_id}
    queue: list[tuple[str, int]] = [(asset_id, 0)]
    impacted_edges: list[dict[str, Any]] = []

    while queue:
        curr, depth = queue.pop(0)
        for edge in edges:
            if edge["source_asset_id"] == curr:
                impacted_edges.append(edge)
                tgt = edge["target_asset_id"]
                if tgt not in visited and tgt in assets_by_id:
                    visited.add(tgt)
                    node = dict(assets_by_id[tgt])
                    node["hop_distance"] = depth + 1
                    node["via_pipeline"] = edge["pipeline_name"]
                    downstream.append(node)
                    queue.append((tgt, depth + 1))

    high_risk = any("AI" in a["asset_type"] or "DOE Certification" in a["classification_tags"] for a in downstream)
    return {
        "root_asset": dict(root),
        "downstream_count": len(downstream),
        "downstream_assets": downstream,
        "edges": impacted_edges,
        "breaking_change_risk": "HIGH" if high_risk else ("MEDIUM" if downstream else "LOW"),
    }
