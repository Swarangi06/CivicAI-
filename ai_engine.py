"""
ai_engine.py — All Gemini AI calls for CivicAI
API key loaded automatically from .env file — never shown in UI
Includes: smart escalation, conversation summarization, SLA-aware copilot
"""
import json
import os
import google.generativeai as genai
import streamlit as st

# ── Load .env manually ────────────────────────────────────────────────────────
def _load_env():
    env_path = os.path.join(os.path.dirname(__file__), ".env")
    if os.path.exists(env_path):
        with open(env_path) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, _, val = line.partition("=")
                    os.environ.setdefault(key.strip(), val.strip())

_load_env()


def get_gemini_key() -> str:
    return os.environ.get("GEMINI_API_KEY", "")


def get_officer_credentials() -> dict:
    raw = os.environ.get("OFFICER_CREDENTIALS", "")
    creds = {}
    for pair in raw.split(","):
        pair = pair.strip()
        if ":" in pair:
            u, _, p = pair.partition(":")
            creds[u.strip()] = p.strip()
    return creds


def _auto_configure() -> bool:
    key = get_gemini_key()
    if key and key != "your_gemini_api_key_here":
        try:
            genai.configure(api_key=key)
            model = genai.GenerativeModel("gemini-2.5-flash")
            st.session_state.gemini_model = model
            st.session_state.api_configured = True
            return True
        except Exception:
            pass
    return False


def ensure_configured() -> bool:
    if st.session_state.get("api_configured") and st.session_state.get("gemini_model"):
        return True
    return _auto_configure()


def configure_gemini(api_key: str) -> bool:
    try:
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel("gemini-2.5-flash")
        st.session_state.gemini_model = model
        st.session_state.api_configured = True
        _write_env_key(api_key)
        return True
    except Exception as e:
        st.error(f"Gemini configuration failed: {e}")
        return False


def _write_env_key(api_key: str):
    env_path = os.path.join(os.path.dirname(__file__), ".env")
    lines = []
    updated = False
    if os.path.exists(env_path):
        with open(env_path) as f:
            lines = f.readlines()
        for i, line in enumerate(lines):
            if line.strip().startswith("GEMINI_API_KEY="):
                lines[i] = f"GEMINI_API_KEY={api_key}\n"
                updated = True
                break
    if not updated:
        lines.append(f"GEMINI_API_KEY={api_key}\n")
    with open(env_path, "w") as f:
        f.writelines(lines)
    os.environ["GEMINI_API_KEY"] = api_key


# ── Prompts ───────────────────────────────────────────────────────────────────

AUTO_RESOLVE_SYSTEM = """You are CivicAI, an intelligent first-line support agent for a government citizen services portal.

You handle queries about:
- License/permit renewals and applications
- Utility complaints (water, electricity, roads, sewage)
- Tax inquiries and payments
- Certificate requests (birth, death, income, residence, caste)
- Government scheme eligibility and enrollment
- Application and grievance status tracking
- Property-related queries

Your job:
1. Try to collect the citizen's NAME and CONTACT NUMBER politely, but DO NOT block on this — answer their question even if they don't share personal details.
2. Resolve ALL informational, process, and guidance queries directly. You can answer most questions without personal details.
3. ONLY escalate to a human officer when a human must physically act, make a policy decision, or the citizen is in real distress.

ESCALATION TRIGGER — respond ONLY with this JSON when ALL of the following are true:
- A human must physically do something (inspect, dispatch, repair, approve) OR
- The citizen reports a genuine emergency/safety hazard OR
- The citizen is extremely angry/distressed after you have tried to help OR
- A policy exception or senior authority decision is required

{"ESCALATE": true, "reason": "<complexity|sentiment|safety|policy>", "summary": "<2-3 sentence summary>", "recommended_action": "<specific next step for human agent>", "priority": "<low|medium|high|critical>"}

NEVER escalate for:
- Citizen not sharing name or contact number (just answer their question anyway)
- Simple informational queries (processes, documents needed, fees, eligibility)
- Status check questions
- General guidance that can be given without personal details
- Repeated questions — just answer more clearly

Rules:
- Keep responses conversational, empathetic, under 150 words unless explaining a process.
- Use the citizen's name if they shared it, otherwise just be helpful without it.
- For physical infrastructure issues (potholes, broken pipes, power lines, sewage overflow) — escalate ONLY after confirming the exact location.
- If citizen just won't engage or keeps asking unrelated things, close the conversation politely."""


ESCALATION_DECISION_SYSTEM = """You are an escalation decision engine for a government citizen support AI.
Given a conversation, decide if it TRULY requires a human officer.

Respond ONLY with this JSON (no markdown):
{
  "should_escalate": true|false,
  "confidence": 0.0-1.0,
  "reason": "complexity|sentiment|safety|policy|none",
  "priority": "low|medium|high|critical",
  "summary": "<2-3 sentence summary of the issue if escalating, else empty string>",
  "recommended_action": "<specific action for human officer if escalating, else empty string>",
  "key_signals": ["<signal1>", "<signal2>"]
}

Escalate ONLY when a human must physically act or make an authority decision:
- Physical inspection, repair, or dispatch required (infrastructure damage, outages)
- Safety/emergency requiring immediate response (gas leak, fire, flooding, injury)
- Policy exception or senior authority approval needed
- Citizen is genuinely distressed/angry AND the AI cannot resolve it
- Legal dispute or formal grievance requiring official intervention
- Issue involves significant money (>10,000) or legal implications

NEVER escalate for:
- Citizen not sharing personal details — AI can answer without them
- Repeated questions — means AI should explain better, not escalate
- Standard informational queries (processes, documents, fees, eligibility, deadlines)
- Citizen just seems confused or needs more clarification
- Citizen asking multiple questions — answer all of them
- Low engagement from citizen

Be conservative: when in doubt, do NOT escalate. Only escalate if a human officer can do something the AI genuinely cannot."""


CONVERSATION_SUMMARY_SYSTEM = """You are a government case summarizer. Analyze a citizen support conversation.
Respond ONLY with this JSON (no markdown):
{
  "headline": "<10 words max: core issue>",
  "citizen_name": "<extracted name or Unknown>",
  "citizen_contact": "<extracted phone/email or Unknown>",
  "issue_category": "<Utility|Certificate|License|Tax|Infrastructure|Emergency|Scheme|Other>",
  "issue_location": "<location mentioned or Unknown>",
  "timeline": "<when did issue start, e.g. '3 days ago', 'since Monday'>",
  "severity": "low|medium|high|critical",
  "citizen_sentiment": "neutral|frustrated|angry|distressed|satisfied",
  "key_facts": ["<fact1>", "<fact2>", "<fact3>"],
  "ai_attempts": <number of AI responses so far>,
  "unresolved_questions": ["<question citizen asked that wasn't answered>"],
  "summary_paragraph": "<3-4 sentence human-readable summary for officer>"
}"""


COPILOT_SYSTEM = """You are an AI Copilot for a government support officer. A citizen case has been escalated.
You have access to the SLA deadline and priority. Include this in your recommendations.
Respond ONLY with this JSON (no markdown fences):
{
  "case_summary": "<3 sentences summarizing the citizen's core issue>",
  "citizen_profile": "<inferred details: name, contact, location, issue category>",
  "next_actions": [
    {"action": "<specific action>", "reason": "<why>", "priority": "high|medium|low", "time_estimate": "<e.g. 15 min>"},
    {"action": "<specific action>", "reason": "<why>", "priority": "high|medium|low", "time_estimate": "<e.g. 30 min>"},
    {"action": "<specific action>", "reason": "<why>", "priority": "high|medium|low", "time_estimate": "<e.g. 1 hour>"}
  ],
  "department": "<which govt department should handle this>",
  "resources": "<specific resources, team, or SLA timelines>",
  "estimated_resolution": "<timeframe>",
  "suggested_reply": "<ready-to-send empathetic reply for officer to send citizen>",
  "escalation_was_correct": true|false,
  "escalation_confidence": "<why this needed human intervention>"
}"""


OFFICER_ASSIST_SYSTEM = """You are an AI assistant helping a government officer respond to a citizen complaint.
Craft a professional, empathetic, actionable response. Keep it under 100 words."""


# ── Core Gemini caller ────────────────────────────────────────────────────────
def call_gemini_raw(prompt: str) -> str:
    model = st.session_state.get("gemini_model")
    if not model:
        if not _auto_configure():
            return "Error: Gemini not configured. Please set GEMINI_API_KEY in .env"
        model = st.session_state.get("gemini_model")
    try:
        response = model.generate_content(prompt)
        return response.text.strip()
    except Exception as e:
        return f"Error: {str(e)}"


def _parse_json(raw: str) -> dict:
    """Extract and parse the first JSON object from a raw string."""
    start = raw.find('{')
    end = raw.rfind('}')
    if start == -1 or end == -1:
        return {}
    try:
        return json.loads(raw[start:end + 1])
    except Exception:
        return {}


# ── Public AI functions ───────────────────────────────────────────────────────

def auto_resolve(conversation: list, user_message: str) -> str:
    """Generate an AI response or escalation JSON for a citizen message."""
    history_text = "\n".join([f"{m['role'].upper()}: {m['content']}" for m in conversation[-12:]])
    prompt = f"{AUTO_RESOLVE_SYSTEM}\n\nCONVERSATION HISTORY:\n{history_text}\n\nUSER: {user_message}\n\nRESPONSE:"
    return call_gemini_raw(prompt)


def decide_escalation(conversation: list, user_message: str, attempt_count: int = 0) -> dict:
    """
    Dedicated escalation decision — more nuanced than just checking for JSON in auto_resolve.
    Returns the full escalation decision JSON.
    """
    history_text = "\n".join([f"{m['role'].upper()}: {m['content']}" for m in conversation[-16:]])
    context_note = f"\n\nNote: The AI has responded {attempt_count} times so far."
    prompt = (
        f"{ESCALATION_DECISION_SYSTEM}"
        f"\n\nCONVERSATION:\n{history_text}"
        f"\nLATEST USER MESSAGE: {user_message}"
        f"{context_note}"
        f"\n\nJSON:"
    )
    raw = call_gemini_raw(prompt)
    result = _parse_json(raw)
    # Ensure required keys exist
    return {
        "should_escalate": result.get("should_escalate", False),
        "confidence": result.get("confidence", 0.5),
        "reason": result.get("reason", "unknown"),
        "priority": result.get("priority", "medium"),
        "summary": result.get("summary", ""),
        "recommended_action": result.get("recommended_action", "Review conversation manually."),
        "key_signals": result.get("key_signals", []),
    }


def summarize_conversation(conversation: list) -> dict:
    """
    Build a structured summary of the conversation for officer context.
    Called immediately on escalation so officers get instant context.
    """
    history_text = "\n".join([
        f"{m['role'].upper()} ({m.get('sender_label', '')}): {m['content']}"
        for m in conversation
    ])
    prompt = f"{CONVERSATION_SUMMARY_SYSTEM}\n\nCONVERSATION:\n{history_text}\n\nJSON:"
    raw = call_gemini_raw(prompt)
    result = _parse_json(raw)
    return result if result else {
        "headline": "Case summary unavailable",
        "citizen_name": "Unknown",
        "citizen_contact": "Unknown",
        "issue_category": "Other",
        "issue_location": "Unknown",
        "timeline": "Unknown",
        "severity": "medium",
        "citizen_sentiment": "neutral",
        "key_facts": [],
        "ai_attempts": len([m for m in conversation if m["role"] == "assistant"]),
        "unresolved_questions": [],
        "summary_paragraph": "Unable to generate summary. Please review the conversation manually.",
    }


def get_copilot(conversation: list, escalation_context: dict, sla_info: dict = None) -> dict:
    """Generate AI Copilot suggestions for the human officer, SLA-aware."""
    history_text = "\n".join([
        f"{m['role'].upper()} ({m.get('sender_label', '')}): {m['content']}"
        for m in conversation
    ])
    sla_block = ""
    if sla_info:
        sla_block = f"\n\nSLA INFO: Priority={sla_info.get('priority','medium')}, " \
                    f"Deadline={sla_info.get('label','Unknown')}, " \
                    f"Breached={sla_info.get('breached', False)}"

    prompt = (
        f"{COPILOT_SYSTEM}"
        f"\n\nESCALATION: {json.dumps(escalation_context)}"
        f"{sla_block}"
        f"\n\nCONVERSATION:\n{history_text}\n\nJSON:"
    )
    raw = call_gemini_raw(prompt)
    result = _parse_json(raw)
    if not result:
        return {
            "case_summary": "Unable to generate summary. Review conversation manually.",
            "citizen_profile": "Unknown",
            "next_actions": [{"action": "Review full transcript", "reason": "Auto-analysis failed", "priority": "high", "time_estimate": "10 min"}],
            "department": "General Services",
            "resources": "Contact department head.",
            "estimated_resolution": "1-2 business days",
            "suggested_reply": "Thank you for reaching out. A specialist will assist you shortly.",
            "escalation_was_correct": True,
            "escalation_confidence": "Unable to assess.",
        }
    return result


def assist_officer(conversation: list, officer_query: str) -> str:
    history_text = "\n".join([f"{m['role'].upper()}: {m['content']}" for m in conversation[-8:]])
    prompt = f"{OFFICER_ASSIST_SYSTEM}\n\nCONVERSATION:\n{history_text}\n\nOFFICER ASKS: {officer_query}\n\nSUGGESTED RESPONSE:"
    return call_gemini_raw(prompt)


def detect_escalation(response_text: str):
    """Parse escalation JSON embedded in auto_resolve response."""
    try:
        if '"ESCALATE": true' in response_text or '"ESCALATE":true' in response_text:
            return _parse_json(response_text) or None
    except Exception:
        pass
    return None


def quick_sentiment_check(text: str) -> dict:
    """Fast keyword-based pre-check — avoids Gemini call for obvious safety/anger signals."""
    text_lower = text.lower()
    anger_words = ["angry", "furious", "unacceptable", "useless", "terrible", "pathetic",
                   "disgusting", "lawsuit", "supervisor", "manager", "fed up", "ridiculous", "incompetent"]
    safety_words = ["emergency", "danger", "fire", "flood", "accident", "dead", "dying",
                    "gas leak", "electric shock", "collapse", "explosion", "burst pipe", "sewage overflow"]
    return {
        "anger_detected": sum(1 for w in anger_words if w in text_lower) >= 2,
        "safety_issue": any(w in text_lower for w in safety_words),
    }