"""
data_store.py — Persistent file-based record storage for CivicAI
Includes: SLA timers, feedback loops, citizen auth, case sorting
"""
import json
import os
import uuid
import hashlib
from datetime import datetime, timedelta
from typing import Optional

DATA_DIR = os.path.join(os.path.dirname(__file__), "civic_data")
CASES_FILE   = os.path.join(DATA_DIR, "cases.json")
STATS_FILE   = os.path.join(DATA_DIR, "stats.json")
CITIZENS_FILE = os.path.join(DATA_DIR, "citizens.json")

os.makedirs(DATA_DIR, exist_ok=True)

# ── SLA Definitions (minutes) ─────────────────────────────────────────────────
SLA_RULES = {
    "critical": 30,
    "high":     120,
    "medium":   480,
    "low":      1440,
}

# ── Emergency / priority keywords for similarity sort ─────────────────────────
EMERGENCY_KEYWORDS = [
    "gas leak", "fire", "flood", "explosion", "collapse", "dead", "dying",
    "accident", "emergency", "electric shock", "burst pipe", "sewage overflow",
    "injury", "danger", "critical", "urgent",
]
PRIORITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3}


# ── Low-level helpers ─────────────────────────────────────────────────────────
def _load(path: str, default):
    if os.path.exists(path):
        try:
            with open(path, "r") as f:
                return json.load(f)
        except Exception:
            pass
    return default

def _save(path: str, data) -> None:
    with open(path, "w") as f:
        json.dump(data, f, indent=2, default=str)

def _now_iso() -> str:
    return datetime.now().isoformat()

def _now_str() -> str:
    return datetime.now().strftime("%d %b %Y, %H:%M")

def _hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


# ══════════════════════════════════════════════════════════════════════════════
#  CITIZEN AUTH
# ══════════════════════════════════════════════════════════════════════════════
def load_citizens() -> dict:
    return _load(CITIZENS_FILE, {})

def save_citizens(citizens: dict) -> None:
    _save(CITIZENS_FILE, citizens)

def register_citizen(username: str, password: str, full_name: str, phone: str) -> dict:
    """
    Register a new citizen. Returns {"ok": True} or {"ok": False, "error": "..."}.
    """
    citizens = load_citizens()
    uname = username.strip().lower()
    if not uname or not password:
        return {"ok": False, "error": "Username and password are required."}
    if uname in citizens:
        return {"ok": False, "error": "Username already taken. Please choose another."}
    if len(password) < 6:
        return {"ok": False, "error": "Password must be at least 6 characters."}
    citizens[uname] = {
        "username": uname,
        "full_name": full_name.strip() or uname,
        "phone": phone.strip(),
        "password_hash": _hash_password(password),
        "created_at": _now_iso(),
        "case_ids": [],
    }
    save_citizens(citizens)
    return {"ok": True}

def login_citizen(username: str, password: str) -> dict:
    """
    Returns {"ok": True, "citizen": {...}} or {"ok": False, "error": "..."}.
    """
    citizens = load_citizens()
    uname = username.strip().lower()
    citizen = citizens.get(uname)
    if not citizen:
        return {"ok": False, "error": "Username not found."}
    if citizen["password_hash"] != _hash_password(password):
        return {"ok": False, "error": "Incorrect password."}
    return {"ok": True, "citizen": citizen}

def link_case_to_citizen(username: str, case_id: str) -> None:
    """Associate a case_id with a logged-in citizen's history."""
    citizens = load_citizens()
    uname = username.strip().lower()
    if uname not in citizens:
        return
    if case_id not in citizens[uname]["case_ids"]:
        citizens[uname]["case_ids"].append(case_id)
    save_citizens(citizens)

def get_citizen_cases(username: str) -> list:
    """Return all cases for a citizen, newest first."""
    citizens = load_citizens()
    uname = username.strip().lower()
    citizen = citizens.get(uname)
    if not citizen:
        return []
    case_ids = citizen.get("case_ids", [])
    cases = load_cases()
    result = [cases[cid] for cid in case_ids if cid in cases]
    result.sort(key=lambda x: x.get("updated_at", ""), reverse=True)
    return result


# ══════════════════════════════════════════════════════════════════════════════
#  SLA HELPERS
# ══════════════════════════════════════════════════════════════════════════════
def compute_sla_deadline(priority: str, from_time: Optional[str] = None) -> str:
    minutes = SLA_RULES.get(priority, SLA_RULES["medium"])
    base = datetime.fromisoformat(from_time) if from_time else datetime.now()
    return (base + timedelta(minutes=minutes)).isoformat()

def get_sla_status(case: dict) -> dict:
    priority = case.get("priority", "medium")
    deadline_str = case.get("sla_deadline")
    if not deadline_str:
        return {"deadline": None, "minutes_remaining": None, "breached": False,
                "label": "No SLA set", "pct_elapsed": 0, "priority": priority}
    deadline = datetime.fromisoformat(deadline_str)
    now = datetime.now()
    diff_minutes = int((deadline - now).total_seconds() / 60)
    total_minutes = SLA_RULES.get(priority, SLA_RULES["medium"])
    elapsed = total_minutes - diff_minutes
    pct = min(100, max(0, elapsed / total_minutes * 100)) if total_minutes else 0
    breached = diff_minutes < 0
    if breached:
        abs_min = abs(diff_minutes)
        h, m = divmod(abs_min, 60)
        label = f"⛔ BREACHED {h}h {m}m ago" if h else f"⛔ BREACHED {m}m ago"
    else:
        h, m = divmod(diff_minutes, 60)
        label = f"⏱ {h}h {m}m remaining" if h else f"⏱ {m}m remaining"
    return {"deadline": deadline_str, "minutes_remaining": diff_minutes,
            "breached": breached, "label": label, "pct_elapsed": pct, "priority": priority}


# ══════════════════════════════════════════════════════════════════════════════
#  CASES
# ══════════════════════════════════════════════════════════════════════════════
def load_cases() -> dict:
    return _load(CASES_FILE, {})

def save_cases(cases: dict) -> None:
    _save(CASES_FILE, cases)

def create_case(citizen_name: str = "Unknown", citizen_username: str = "") -> str:
    cases = load_cases()
    case_id = "CASE-" + str(uuid.uuid4())[:8].upper()
    cases[case_id] = {
        "case_id": case_id,
        "citizen_name": citizen_name,
        "citizen_username": citizen_username,   # ← link to auth
        "status": "open",
        "priority": "low",
        "escalation_reason": None,
        "escalation_context": {},
        "copilot_suggestions": {},
        "messages": [],
        "officer_notes": [],
        "officer_messages": [],
        "feedback": [],
        "sla_deadline": None,
        "sla_breached": False,
        "sla_breach_notified": False,
        "escalated_at": None,
        "first_response_at": None,
        "created_at": _now_iso(),
        "updated_at": _now_iso(),
        "resolved_at": None,
        "assigned_officer": None,
        "issue_category": "",       # ← populated by AI summary
        "emergency_score": 0,       # ← computed for sorting
    }
    save_cases(cases)
    bump_stat("total_cases")
    # Link to citizen if logged in
    if citizen_username:
        link_case_to_citizen(citizen_username, case_id)
    return case_id

def get_case(case_id: str) -> Optional[dict]:
    return load_cases().get(case_id)

def update_case(case_id: str, **kwargs) -> None:
    cases = load_cases()
    if case_id not in cases:
        return
    for k, v in kwargs.items():
        cases[case_id][k] = v
    cases[case_id]["updated_at"] = _now_iso()
    save_cases(cases)

def add_message(case_id: str, role: str, content: str, sender_label: str = "") -> None:
    cases = load_cases()
    if case_id not in cases:
        return
    cases[case_id]["messages"].append({
        "role": role,
        "content": content,
        "sender_label": sender_label,
        "timestamp": _now_str(),
    })
    if role == "officer" and not cases[case_id].get("first_response_at"):
        cases[case_id]["first_response_at"] = _now_iso()
    # Auto-update citizen name if we detect it
    if role == "user" and cases[case_id].get("citizen_name", "Unknown") == "Unknown":
        _try_extract_name(cases, case_id, content)
    cases[case_id]["updated_at"] = _now_iso()
    save_cases(cases)

def _try_extract_name(cases: dict, case_id: str, text: str) -> None:
    """Very lightweight name extraction from 'my name is X' pattern."""
    import re
    m = re.search(r"my name is ([A-Za-z]+)", text, re.IGNORECASE)
    if m:
        cases[case_id]["citizen_name"] = m.group(1).title()

def add_officer_note(case_id: str, officer_name: str, note: str) -> None:
    cases = load_cases()
    if case_id not in cases:
        return
    cases[case_id]["officer_notes"].append({
        "officer": officer_name,
        "note": note,
        "timestamp": _now_str(),
    })
    cases[case_id]["updated_at"] = _now_iso()
    save_cases(cases)

def escalate_case(case_id: str, reason: str, context: dict, priority: str) -> None:
    now = _now_iso()
    deadline = compute_sla_deadline(priority, from_time=now)
    # Compute emergency score from context summary
    summary_text = (context.get("summary", "") + " " + context.get("reason", "")).lower()
    emergency_score = sum(1 for kw in EMERGENCY_KEYWORDS if kw in summary_text)
    update_case(
        case_id,
        status="escalated",
        priority=priority,
        escalation_reason=reason,
        escalation_context=context,
        escalated_at=now,
        sla_deadline=deadline,
        sla_breached=False,
        sla_breach_notified=False,
        emergency_score=emergency_score,
    )
    bump_stat("escalated")

def resolve_case(case_id: str) -> None:
    cases = load_cases()
    if case_id not in cases:
        return
    cases[case_id]["status"] = "resolved"
    cases[case_id]["resolved_at"] = _now_iso()
    cases[case_id]["updated_at"] = _now_iso()
    cases[case_id]["sla_deadline"] = None
    save_cases(cases)
    bump_stat("resolved")

def check_and_update_sla_breaches() -> list:
    cases = load_cases()
    newly_breached = []
    for cid, case in cases.items():
        if case.get("status") != "escalated":
            continue
        sla = get_sla_status(case)
        if sla["breached"] and not case.get("sla_breached"):
            cases[cid]["sla_breached"] = True
            cases[cid]["updated_at"] = _now_iso()
            if not case.get("sla_breach_notified"):
                newly_breached.append(cid)
                cases[cid]["sla_breach_notified"] = True
                bump_stat("sla_breached")
    save_cases(cases)
    return newly_breached


# ══════════════════════════════════════════════════════════════════════════════
#  CASE SORTING  (3 modes for officer dashboard)
# ══════════════════════════════════════════════════════════════════════════════
def get_all_cases_sorted(sort_by: str = "recent") -> list:
    """
    sort_by options:
      "recent"      — newest updated first (default)
      "citizen"     — alphabetical by citizen_name
      "emergency"   — emergency_score desc, then priority order, then SLA breach
      "similarity"  — group by issue_category, then by priority within group
    """
    cases = load_cases()
    result = list(cases.values())

    if sort_by == "citizen":
        result.sort(key=lambda x: (x.get("citizen_name", "Unknown") or "Unknown").lower())

    elif sort_by == "emergency":
        def emergency_key(c):
            breach = 0 if c.get("sla_breached") else 1
            prio = PRIORITY_ORDER.get(c.get("priority", "low"), 3)
            score = -(c.get("emergency_score", 0))   # higher score = earlier
            return (breach, prio, score)
        result.sort(key=emergency_key)

    elif sort_by == "similarity":
        def similarity_key(c):
            cat = (c.get("issue_category") or c.get("escalation_reason") or "Other").lower()
            prio = PRIORITY_ORDER.get(c.get("priority", "low"), 3)
            return (cat, prio)
        result.sort(key=similarity_key)

    else:  # "recent"
        result.sort(key=lambda x: x.get("updated_at", ""), reverse=True)

    return result

# Backward-compat alias
def get_all_cases_list() -> list:
    return get_all_cases_sorted("recent")


# ══════════════════════════════════════════════════════════════════════════════
#  FEEDBACK
# ══════════════════════════════════════════════════════════════════════════════
def add_feedback(case_id: str, officer: str, rating: int,
                 escalation_correct: bool, resolution_quality: str,
                 notes: str = "") -> None:
    cases = load_cases()
    if case_id not in cases:
        return
    entry = {
        "officer": officer, "rating": rating,
        "escalation_correct": escalation_correct,
        "resolution_quality": resolution_quality,
        "notes": notes, "timestamp": _now_str(),
    }
    if "feedback" not in cases[case_id]:
        cases[case_id]["feedback"] = []
    cases[case_id]["feedback"].append(entry)
    cases[case_id]["updated_at"] = _now_iso()
    save_cases(cases)
    stats = load_stats()
    fb = stats.get("feedback_stats", {
        "total": 0, "rating_sum": 0,
        "correct_escalations": 0, "incorrect_escalations": 0,
        "quality_good": 0, "quality_partial": 0, "quality_poor": 0,
    })
    fb["total"] += 1
    fb["rating_sum"] += rating
    if escalation_correct:
        fb["correct_escalations"] += 1
    else:
        fb["incorrect_escalations"] += 1
    fb[f"quality_{resolution_quality}"] = fb.get(f"quality_{resolution_quality}", 0) + 1
    stats["feedback_stats"] = fb
    save_stats(stats)

def get_feedback_summary() -> dict:
    stats = load_stats()
    fb = stats.get("feedback_stats", {})
    total = fb.get("total", 0)
    return {
        "total_feedback": total,
        "avg_rating": round(fb.get("rating_sum", 0) / total, 1) if total else 0,
        "escalation_accuracy": round(fb.get("correct_escalations", 0) / total * 100) if total else 0,
        "quality_good_pct": round(fb.get("quality_good", 0) / total * 100) if total else 0,
        "quality_partial_pct": round(fb.get("quality_partial", 0) / total * 100) if total else 0,
        "quality_poor_pct": round(fb.get("quality_poor", 0) / total * 100) if total else 0,
    }


# ══════════════════════════════════════════════════════════════════════════════
#  STATS
# ══════════════════════════════════════════════════════════════════════════════
def load_stats() -> dict:
    return _load(STATS_FILE, {
        "total_cases": 0, "auto_resolved": 0,
        "escalated": 0, "resolved": 0, "sla_breached": 0,
        "feedback_stats": {
            "total": 0, "rating_sum": 0,
            "correct_escalations": 0, "incorrect_escalations": 0,
            "quality_good": 0, "quality_partial": 0, "quality_poor": 0,
        }
    })

def save_stats(stats: dict) -> None:
    _save(STATS_FILE, stats)

def bump_stat(key: str, by: int = 1) -> None:
    stats = load_stats()
    stats[key] = stats.get(key, 0) + by
    save_stats(stats)

def mark_auto_resolved() -> None:
    bump_stat("auto_resolved")