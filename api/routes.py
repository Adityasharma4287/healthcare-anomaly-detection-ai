"""
api/routes.py
Flask REST API endpoints for the healthcare anomaly detection system.
Extended with: patient risk scores, trend analysis, system metrics, notifications.
"""

import os
import json
import logging
import random
import math
from datetime import datetime, timedelta
from flask import Blueprint, jsonify, request, session

logger = logging.getLogger(__name__)
api_bp = Blueprint("api", __name__, url_prefix="/api")

# ─── Mock data ────────────────────────────────────────────────────────────────

MOCK_PATIENTS = [
    {"id": "P001", "name": "Alice Johnson",  "age": 67, "ward": "ICU",       "condition": "Cardiac"},
    {"id": "P002", "name": "Bob Martinez",   "age": 54, "ward": "Ward A",    "condition": "Respiratory"},
    {"id": "P003", "name": "Carol Williams", "age": 72, "ward": "ICU",       "condition": "Sepsis"},
    {"id": "P004", "name": "David Chen",     "age": 45, "ward": "Ward B",    "condition": "Diabetes"},
    {"id": "P005", "name": "Emma Thompson",  "age": 61, "ward": "Ward A",    "condition": "Hypertension"},
    {"id": "P006", "name": "Frank Nguyen",   "age": 78, "ward": "ICU",       "condition": "Renal"},
    {"id": "P007", "name": "Grace Lee",      "age": 39, "ward": "Ward C",    "condition": "Post-Op"},
    {"id": "P008", "name": "Henry Davis",    "age": 83, "ward": "Ward B",    "condition": "COPD"},
]

WARD_COLORS = {"ICU": "#ff4757", "Ward A": "#00d4ff", "Ward B": "#ffa502", "Ward C": "#2ed573"}

# In-memory notification store
_notifications = []
_notif_id_seq = [0]

def _gen_notif(patient, severity, score):
    _notif_id_seq[0] += 1
    _notifications.insert(0, {
        "id": _notif_id_seq[0],
        "patient_id": patient["id"],
        "patient_name": patient["name"],
        "severity": severity,
        "score": score,
        "message": f"Anomaly detected: {severity} risk score {score:.3f}",
        "time": datetime.utcnow().isoformat(),
        "read": False,
    })
    if len(_notifications) > 50:
        _notifications.pop()

def _mock_vital(patient=None):
    p = patient or random.choice(MOCK_PATIENTS)
    severity = random.choices(["LOW", "MEDIUM", "HIGH"], weights=[72, 20, 8])[0]
    score = {
        "LOW":    round(random.uniform(0.05, 0.39), 4),
        "MEDIUM": round(random.uniform(0.40, 0.69), 4),
        "HIGH":   round(random.uniform(0.70, 0.98), 4),
    }[severity]
    return {
        "id":                str(random.randint(100000, 999999)),
        "patient_id":        p["id"],
        "patient_name":      p["name"],
        "age":               p.get("age", 55),
        "ward":              p.get("ward", "Ward A"),
        "condition":         p.get("condition", "General"),
        "heart_rate":        round(random.gauss(78, 18), 1),
        "spo2":              round(random.gauss(97.5, 2), 1),
        "temperature":       round(random.gauss(36.7, 0.5), 2),
        "systolic_bp":       round(random.gauss(118, 15), 1),
        "diastolic_bp":      round(random.gauss(76, 10), 1),
        "respiratory_rate":  round(random.gauss(16, 3), 1),
        "autoencoder_score": round(score * random.uniform(0.8, 1.1), 4),
        "isolation_score":   round(score * random.uniform(0.7, 1.2), 4),
        "combined_score":    score,
        "severity":          severity,
        "detected_at":       (datetime.utcnow() - timedelta(seconds=random.randint(0, 3600))).isoformat(),
    }


def _try_db(fn, fallback):
    try:
        from database.db_connection import get_db
        with get_db() as db:
            return fn(db)
    except Exception as e:
        logger.warning(f"DB unavailable ({e}), using mock data.")
        return fallback()


# ─── Core endpoints ────────────────────────────────────────────────────────────

@api_bp.route("/health")
def health():
    return jsonify({
        "status": "ok",
        "timestamp": datetime.utcnow().isoformat(),
        "service": "Healthcare Anomaly Detection API",
        "version": "2.0.0",
        "db_connected": False,
        "mode": "demo",
    })


@api_bp.route("/stats")
def stats():
    def from_db(db):
        from database.db_connection import get_dashboard_stats
        return get_dashboard_stats(db)
    def mock():
        return {
            "active_patients":   len(MOCK_PATIENTS),
            "anomalies_24h":     random.randint(18, 72),
            "critical_alerts":   random.randint(1, 9),
            "avg_anomaly_score": round(random.uniform(0.18, 0.42), 4),
            "system_uptime":     "99.98%",
            "ml_accuracy":       "94.6%",
        }
    return jsonify({"success": True, "data": _try_db(from_db, mock)})


@api_bp.route("/anomalies/recent")
def recent_anomalies():
    limit = min(int(request.args.get("limit", 50)), 200)
    def from_db(db):
        from database.db_connection import get_recent_anomalies
        rows = get_recent_anomalies(db, limit=limit)
        return [{**r, "detected_at": str(r["detected_at"])} for r in rows]
    def mock():
        return [_mock_vital() for _ in range(min(limit, 20))]
    data = _try_db(from_db, mock)
    return jsonify({"success": True, "count": len(data), "data": data})


@api_bp.route("/anomalies/live")
def live_anomalies():
    def from_db(db):
        from sqlalchemy import text
        result = db.execute(text("""
            SELECT * FROM recent_anomalies
            WHERE severity IN ('HIGH', 'MEDIUM')
              AND detected_at >= NOW() - INTERVAL '1 hour'
            LIMIT 30
        """))
        rows = result.fetchall()
        return [{**dict(r._mapping), "detected_at": str(dict(r._mapping)["detected_at"])} for r in rows]
    def mock():
        items = [_mock_vital() for _ in range(10)]
        return [v for v in items if v["severity"] in ("HIGH", "MEDIUM")]
    data = _try_db(from_db, mock)
    return jsonify({"success": True, "count": len(data), "data": data})


@api_bp.route("/patients")
def list_patients():
    def from_db(db):
        from sqlalchemy import text
        result = db.execute(text("""
            SELECT DISTINCT patient_id, patient_name, MAX(recorded_at) AS last_seen
            FROM patient_vitals GROUP BY patient_id, patient_name ORDER BY last_seen DESC
        """))
        return [dict(r._mapping) for r in result.fetchall()]
    def mock():
        return [{
            "patient_id":   p["id"],
            "patient_name": p["name"],
            "age":          p["age"],
            "ward":         p["ward"],
            "condition":    p["condition"],
            "last_seen":    (datetime.utcnow() - timedelta(minutes=random.randint(0, 30))).isoformat(),
            "risk_level":   random.choices(["LOW", "MEDIUM", "HIGH"], weights=[60, 28, 12])[0],
            "risk_score":   round(random.uniform(0.1, 0.9), 4),
        } for p in MOCK_PATIENTS]
    data = _try_db(from_db, mock)
    return jsonify({"success": True, "count": len(data), "data": data})


@api_bp.route("/patients/<patient_id>/vitals")
def patient_vitals(patient_id: str):
    limit = min(int(request.args.get("limit", 100)), 500)
    def from_db(db):
        from database.db_connection import get_patient_vitals_history
        rows = get_patient_vitals_history(db, patient_id, limit)
        return [{**r, "recorded_at": str(r["recorded_at"])} for r in rows]
    def mock():
        p = next((x for x in MOCK_PATIENTS if x["id"] == patient_id), MOCK_PATIENTS[0])
        base = datetime.utcnow()
        return [{
            "patient_id":        patient_id,
            "patient_name":      p["name"],
            "heart_rate":        round(random.gauss(76, 10), 1),
            "spo2":              round(random.gauss(97.8, 1.5), 1),
            "temperature":       round(random.gauss(36.6, 0.3), 2),
            "systolic_bp":       round(random.gauss(118, 12), 1),
            "diastolic_bp":      round(random.gauss(75, 8), 1),
            "respiratory_rate":  round(random.gauss(15, 2.5), 1),
            "recorded_at":       (base - timedelta(seconds=i * 30)).isoformat(),
        } for i in range(min(limit, 50))]
    data = _try_db(from_db, mock)
    return jsonify({"success": True, "patient_id": patient_id, "count": len(data), "data": data})


@api_bp.route("/patients/<patient_id>/risk")
def patient_risk(patient_id: str):
    """Return a detailed risk profile for a specific patient."""
    p = next((x for x in MOCK_PATIENTS if x["id"] == patient_id), MOCK_PATIENTS[0])
    risk_score = round(random.uniform(0.1, 0.9), 4)
    severity = "HIGH" if risk_score >= 0.70 else "MEDIUM" if risk_score >= 0.40 else "LOW"
    return jsonify({
        "success": True,
        "data": {
            "patient_id":     patient_id,
            "patient_name":   p["name"],
            "age":            p["age"],
            "ward":           p["ward"],
            "condition":      p["condition"],
            "risk_score":     risk_score,
            "severity":       severity,
            "autoencoder":    round(risk_score * random.uniform(0.85, 1.1), 4),
            "isolation":      round(risk_score * random.uniform(0.80, 1.15), 4),
            "trend":          random.choice(["improving", "stable", "worsening"]),
            "last_alert":     (datetime.utcnow() - timedelta(minutes=random.randint(5, 120))).isoformat(),
        }
    })


@api_bp.route("/alerts")
def alerts():
    limit = min(int(request.args.get("limit", 50)), 200)
    def from_db(db):
        from sqlalchemy import text
        rows = db.execute(text("""
            SELECT * FROM alert_log ORDER BY notified_at DESC LIMIT :limit
        """), {"limit": limit}).fetchall()
        return [{**dict(r._mapping), "notified_at": str(dict(r._mapping)["notified_at"])} for r in rows]
    def mock():
        base = datetime.utcnow()
        result = []
        for i in range(min(limit, 12)):
            p = random.choice(MOCK_PATIENTS)
            result.append({
                "id":            str(i),
                "patient_id":    p["id"],
                "patient_name":  p["name"],
                "ward":          p["ward"],
                "severity":      random.choices(["HIGH", "MEDIUM"], weights=[55, 45])[0],
                "combined_score":round(random.uniform(0.40, 0.97), 4),
                "email_sent":    random.choice([True, False]),
                "notified_at":   (base - timedelta(minutes=i * 12)).isoformat(),
            })
        return result
    data = _try_db(from_db, mock)
    return jsonify({"success": True, "count": len(data), "data": data})


@api_bp.route("/alerts/stats")
def alert_stats():
    def from_db(db):
        from database.db_connection import get_alert_stats
        return get_alert_stats(db)
    def mock():
        h = random.randint(2, 12)
        m = random.randint(8, 30)
        l = random.randint(25, 90)
        return {"high_count": h, "medium_count": m, "low_count": l, "total_count": h+m+l}
    return jsonify({"success": True, "data": _try_db(from_db, mock)})


@api_bp.route("/vitals/stream")
def vitals_stream():
    def mock():
        return [_mock_vital(p) for p in MOCK_PATIENTS]
    def from_db(db):
        from sqlalchemy import text
        result = db.execute(text("""
            SELECT DISTINCT ON (patient_id) * FROM patient_vitals
            ORDER BY patient_id, recorded_at DESC
        """))
        return [{**dict(r._mapping), "recorded_at": str(dict(r._mapping)["recorded_at"])} for r in result.fetchall()]
    return jsonify({"success": True, "data": _try_db(from_db, mock)})


# ──────────────────────────────────────────────────────────────────────────────
# NEW FEATURES
# ──────────────────────────────────────────────────────────────────────────────

@api_bp.route("/analytics/trend")
def analytics_trend():
    """Return hourly anomaly trend data for the last 24 hours."""
    hours = int(request.args.get("hours", 24))
    now = datetime.utcnow()
    data = []
    for i in range(hours, -1, -1):
        t = now - timedelta(hours=i)
        total = random.randint(2, 25)
        high  = random.randint(0, max(1, total // 5))
        medium= random.randint(0, max(2, total // 3))
        low   = max(0, total - high - medium)
        data.append({
            "hour":    t.strftime("%H:00"),
            "label":   t.strftime("%b %d %H:00"),
            "high":    high,
            "medium":  medium,
            "low":     low,
            "total":   total,
            "avg_score": round(random.uniform(0.15, 0.55), 4),
        })
    return jsonify({"success": True, "count": len(data), "data": data})


@api_bp.route("/analytics/heatmap")
def analytics_heatmap():
    """Return patient risk heatmap data."""
    data = []
    for p in MOCK_PATIENTS:
        for hour in range(24):
            score = abs(math.sin((hour + random.randint(0, 5)) * 0.4) * random.uniform(0.3, 0.9))
            data.append({
                "patient_id":   p["id"],
                "patient_name": p["name"],
                "hour":         hour,
                "score":        round(min(score, 1.0), 4),
                "severity":     "HIGH" if score >= 0.7 else "MEDIUM" if score >= 0.4 else "LOW",
            })
    return jsonify({"success": True, "data": data})


@api_bp.route("/analytics/model-performance")
def model_performance():
    """Return ML model performance metrics."""
    return jsonify({
        "success": True,
        "data": {
            "autoencoder": {
                "name":      "Autoencoder Neural Network",
                "accuracy":  round(random.uniform(91, 96), 2),
                "precision": round(random.uniform(88, 95), 2),
                "recall":    round(random.uniform(90, 97), 2),
                "f1_score":  round(random.uniform(89, 95), 2),
                "auc_roc":   round(random.uniform(0.95, 0.99), 4),
                "latency_ms":round(random.uniform(2, 8), 1),
                "status":    "active",
            },
            "isolation_forest": {
                "name":      "Isolation Forest",
                "accuracy":  round(random.uniform(89, 94), 2),
                "precision": round(random.uniform(85, 93), 2),
                "recall":    round(random.uniform(87, 95), 2),
                "f1_score":  round(random.uniform(86, 93), 2),
                "auc_roc":   round(random.uniform(0.93, 0.98), 4),
                "latency_ms":round(random.uniform(0.5, 2), 1),
                "status":    "active",
            },
            "ensemble": {
                "name":      "Ensemble (Combined)",
                "accuracy":  round(random.uniform(93, 97), 2),
                "precision": round(random.uniform(91, 96), 2),
                "recall":    round(random.uniform(92, 98), 2),
                "f1_score":  round(random.uniform(91, 97), 2),
                "auc_roc":   round(random.uniform(0.96, 0.995), 4),
                "latency_ms":round(random.uniform(3, 10), 1),
                "status":    "active",
            },
        }
    })


@api_bp.route("/analytics/ward-summary")
def ward_summary():
    """Return summary statistics per ward."""
    wards = {}
    for p in MOCK_PATIENTS:
        w = p["ward"]
        if w not in wards:
            wards[w] = {"ward": w, "patients": 0, "high": 0, "medium": 0, "low": 0, "avg_score": []}
        wards[w]["patients"] += 1
        sev = random.choices(["LOW", "MEDIUM", "HIGH"], weights=[65, 25, 10])[0]
        wards[w][sev.lower()] += 1
        wards[w]["avg_score"].append(round(random.uniform(0.1, 0.8), 4))
    result = []
    for w, d in wards.items():
        scores = d.pop("avg_score")
        d["avg_score"] = round(sum(scores)/len(scores), 4) if scores else 0
        d["color"] = WARD_COLORS.get(w, "#64748b")
        result.append(d)
    return jsonify({"success": True, "data": result})


@api_bp.route("/notifications")
def get_notifications():
    """Return recent system notifications."""
    # Generate some if empty
    if not _notifications:
        for _ in range(6):
            p = random.choice(MOCK_PATIENTS)
            sev = random.choices(["HIGH", "MEDIUM"], weights=[40, 60])[0]
            score = round(random.uniform(0.4, 0.95), 4)
            _gen_notif(p, sev, score)
    unread = sum(1 for n in _notifications if not n["read"])
    return jsonify({
        "success": True,
        "unread":  unread,
        "count":   len(_notifications),
        "data":    _notifications[:20],
    })


@api_bp.route("/notifications/<int:notif_id>/read", methods=["POST"])
def mark_notification_read(notif_id: int):
    for n in _notifications:
        if n["id"] == notif_id:
            n["read"] = True
            break
    return jsonify({"success": True})


@api_bp.route("/notifications/read-all", methods=["POST"])
def mark_all_read():
    for n in _notifications:
        n["read"] = True
    return jsonify({"success": True})


@api_bp.route("/system/status")
def system_status():
    """Return detailed system health and component status."""
    return jsonify({
        "success": True,
        "data": {
            "api":            {"status": "healthy", "latency_ms": round(random.uniform(1, 5), 1)},
            "database":       {"status": "offline", "latency_ms": None, "note": "Using mock data"},
            "kafka":          {"status": "offline", "note": "Kafka not configured"},
            "autoencoder":    {"status": "loaded",  "note": "Mock scoring mode"},
            "isolation_forest":{"status":"loaded",  "note": "Mock scoring mode"},
            "uptime_seconds": random.randint(3600, 86400),
            "memory_mb":      round(random.uniform(120, 280), 1),
            "cpu_percent":    round(random.uniform(5, 35), 1),
            "requests_total": random.randint(1000, 9999),
        }
    })


@api_bp.route("/analytics/vitals-distribution")
def vitals_distribution():
    """Return vital signs distribution stats for charts."""
    return jsonify({
        "success": True,
        "data": {
            "heart_rate":     {"mean": 78.4, "std": 17.2, "min": 42, "max": 148, "p95": 112},
            "spo2":           {"mean": 97.5, "std": 2.1,  "min": 78, "max": 100, "p95": 99.5},
            "temperature":    {"mean": 36.7, "std": 0.52, "min": 35.1, "max": 39.8, "p95": 37.9},
            "systolic_bp":    {"mean": 118,  "std": 16,   "min": 72, "max": 192, "p95": 148},
            "diastolic_bp":   {"mean": 76,   "std": 11,   "min": 44, "max": 118, "p95": 96},
            "respiratory_rate": {"mean": 16.2, "std": 3.1, "min": 8, "max": 30, "p95": 22},
        }
    })
