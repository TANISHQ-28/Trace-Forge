"""Deterministic layered React Flow graph builder for TRACEFORGE investigations."""

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.entities import AnomalyRecord, EvidenceLink, Investigation
from app.services.correlation.correlator import build_batch_timeline

LAYER_X = {
    "batch": 0.0,
    "stage": 280.0,
    "anomaly": 580.0,
    "candidate": 880.0,
    "evidence": 1180.0,
}
ROW_SPACING = 130.0

STAGE_LABELS = {
    "raw_material": "RM · Raw Material",
    "furnace": "FN · Furnace",
    "assembly": "AS · Assembly",
    "quality_control": "QC · Inspection",
}


def build_investigation_graph(db: Session, investigation_id: str) -> dict[str, object] | None:
    """Build deterministic React Flow nodes and edges for an investigation."""
    inv = (
        db.scalars(
            select(Investigation)
            .options(
                joinedload(Investigation.candidates),
                joinedload(Investigation.evidence_links),
            )
            .where(Investigation.id == investigation_id)
        )
        .unique()
        .first()
    )
    if inv is None:
        return None

    timeline_data = build_batch_timeline(db, inv.batch_id)
    timeline_events = timeline_data["timeline"] if timeline_data else []
    missing_stages = list(timeline_data["missing_stages"]) if timeline_data else []

    anomalies = db.scalars(
        select(AnomalyRecord)
        .where(AnomalyRecord.batch_id == inv.batch_id)
        .order_by(AnomalyRecord.id.asc())
    ).all()

    nodes: list[dict[str, object]] = []
    edges: list[dict[str, object]] = []

    # Layer 0: Batch root node
    batch_node_id = f"batch:{inv.batch_id}"
    nodes.append(
        {
            "id": batch_node_id,
            "type": "batch",
            "position": {"x": LAYER_X["batch"], "y": 195.0},
            "data": {
                "label": inv.batch_id,
                "investigation_id": inv.id,
                "priority_tier": inv.priority_tier,
                "status": inv.status,
                "top_score": inv.top_candidate_score,
            },
            "style": {
                "background": "#181C19",
                "border": "1px solid #C7F36B" if inv.priority_tier != "insufficient_evidence" else "1px dashed #F59E0B",
                "color": "#E6ECE7",
            },
        }
    )

    # Layer 1: Stage records (RM, FN, AS, QC) including explicit dashed missing nodes
    stage_node_by_name: dict[str, str] = {}
    for idx, evt in enumerate(timeline_events):
        stage_name = str(evt["stage"])
        is_missing = evt["status"] == "missing"
        node_id = f"stage:{inv.batch_id}:{stage_name}"
        stage_node_by_name[stage_name] = node_id
        nodes.append(
            {
                "id": node_id,
                "type": "missing_stage" if is_missing else "stage_record",
                "position": {"x": LAYER_X["stage"], "y": idx * ROW_SPACING},
                "data": {
                    "label": STAGE_LABELS.get(stage_name, stage_name),
                    "stage": stage_name,
                    "status": evt["status"],
                    "entity_id": evt.get("entity_id"),
                    "metrics": evt.get("metrics", {}),
                    "source_record_id": evt.get("source_record_id"),
                },
                "style": (
                    {
                        "background": "#181C19",
                        "border": "1px dashed #F59E0B",
                        "color": "#FCD34D",
                    }
                    if is_missing
                    else {
                        "background": "#181C19",
                        "border": "1px solid #202622",
                        "color": "#E6ECE7",
                    }
                ),
            }
        )
        edges.append(
            {
                "id": f"e:{batch_node_id}->{node_id}",
                "source": batch_node_id,
                "target": node_id,
                "label": "missing" if is_missing else "stage",
                "animated": False,
                "style": {"stroke": "#F59E0B", "strokeDasharray": "5,5"} if is_missing else {"stroke": "#4B564E"},
                "data": {"relation": "missing_stage" if is_missing else "has_stage"},
            }
        )

    # Layer 2: Anomalies
    anomaly_node_by_id: dict[int, str] = {}
    for idx, a in enumerate(anomalies):
        node_id = f"anomaly:{a.id}"
        anomaly_node_by_id[a.id] = node_id
        nodes.append(
            {
                "id": node_id,
                "type": "anomaly",
                "position": {"x": LAYER_X["anomaly"], "y": idx * ROW_SPACING},
                "data": {
                    "label": a.anomaly_code,
                    "stage": a.stage,
                    "entity_id": a.entity_id,
                    "severity": a.severity,
                    "detection_method": a.detection_method,
                    "actual_value": a.actual_value,
                    "z_score": a.z_score,
                },
                "style": {
                    "background": "#202622",
                    "border": "1px solid #F59E0B" if a.detection_method == "missing_stage" else "1px solid #EF4444",
                    "color": "#E6ECE7",
                },
            }
        )
        src_stage = stage_node_by_name.get(a.stage, batch_node_id)
        edges.append(
            {
                "id": f"e:{src_stage}->{node_id}",
                "source": src_stage,
                "target": node_id,
                "label": a.detection_method,
                "animated": a.severity in ("critical", "high"),
                "style": {"stroke": "#EF4444" if a.severity in ("critical", "high") else "#F59E0B"},
                "data": {"relation": "triggers_anomaly"},
            }
        )

    # Layer 3: Candidates
    cand_node_by_id: dict[int, str] = {}
    ordered_candidates = sorted(inv.candidates, key=lambda c: c.rank)
    for idx, cand in enumerate(ordered_candidates):
        node_id = f"candidate:{cand.id}"
        cand_node_by_id[cand.id] = node_id
        nodes.append(
            {
                "id": node_id,
                "type": "candidate",
                "position": {"x": LAYER_X["candidate"], "y": idx * ROW_SPACING},
                "data": {
                    "label": f"#{cand.rank} {cand.entity_id}",
                    "score": cand.score,
                    "priority_tier": cand.priority_tier,
                    "stage": cand.stage,
                    "anomaly_code": cand.anomaly_code,
                    "score_breakdown": cand.score_breakdown,
                },
                "style": {
                    "background": "#181C19",
                    "border": "2px solid #C7F36B" if cand.rank == 1 else "1px solid #202622",
                    "color": "#E6ECE7",
                },
            }
        )
        src_anomaly = anomaly_node_by_id.get(cand.anomaly_id or -1) or stage_node_by_name.get(cand.stage, batch_node_id)
        edges.append(
            {
                "id": f"e:{src_anomaly}->{node_id}",
                "source": src_anomaly,
                "target": node_id,
                "label": f"{cand.score:.1f}/100",
                "animated": cand.rank == 1,
                "style": {"stroke": "#C7F36B" if cand.rank == 1 else "#6B786F"},
                "data": {"relation": "ranked_candidate"},
            }
        )

    # Layer 4: Evidence links (supporting, contradictory, missing)
    ordered_evidence: list[EvidenceLink] = sorted(inv.evidence_links, key=lambda e: e.id)
    for idx, ev in enumerate(ordered_evidence):
        node_id = f"evidence:{ev.id}"
        is_contra = ev.evidence_type == "contradictory"
        is_missing = ev.evidence_type == "missing"
        nodes.append(
            {
                "id": node_id,
                "type": "evidence_link",
                "position": {"x": LAYER_X["evidence"], "y": idx * (ROW_SPACING * 0.85)},
                "data": {
                    "label": f"{ev.evidence_type.upper()}: {ev.entity_id or ev.stage}",
                    "evidence_type": ev.evidence_type,
                    "stage": ev.stage,
                    "reference_batch_id": ev.reference_batch_id,
                    "summary": ev.summary,
                },
                "style": {
                    "background": "#101211",
                    "border": (
                        "1px dashed #F59E0B"
                        if is_missing
                        else "1px solid #38BDF8"
                        if is_contra
                        else "1px solid #C7F36B"
                    ),
                    "color": "#E6ECE7",
                },
            }
        )
        src_id = (
            cand_node_by_id.get(ev.candidate_id)
            if ev.candidate_id is not None
            else stage_node_by_name.get(ev.stage, batch_node_id)
        ) or batch_node_id
        edges.append(
            {
                "id": f"e:{src_id}->{node_id}",
                "source": src_id,
                "target": node_id,
                "label": ev.evidence_type,
                "animated": False,
                "style": (
                    {"stroke": "#F59E0B", "strokeDasharray": "4,4"}
                    if is_missing
                    else {"stroke": "#38BDF8", "strokeDasharray": "3,3"}
                    if is_contra
                    else {"stroke": "#C7F36B"}
                ),
                "data": {"relation": f"evidence_{ev.evidence_type}"},
            }
        )

    return {
        "investigation_id": inv.id,
        "batch_id": inv.batch_id,
        "priority_tier": inv.priority_tier,
        "missing_stages": missing_stages,
        "nodes": nodes,
        "edges": edges,
    }
