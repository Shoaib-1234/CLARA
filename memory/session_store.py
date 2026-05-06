"""Chat session storage and management"""

import json
import os
from datetime import datetime
from config import SESSIONS_FILE, TS
from memory.user_memory import get_user_mem, update_user_mem

def load_sessions() -> dict:
    """Load all saved chat sessions"""
    if os.path.exists(SESSIONS_FILE):
        try:
            with open(SESSIONS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def save_sessions(sessions: dict):
    """Save all chat sessions"""
    with open(SESSIONS_FILE, "w", encoding="utf-8") as f:
        json.dump(sessions, f, indent=2, ensure_ascii=False)

def create_new_session(username: str) -> str:
    """Create a new session record and return its ID"""
    now = datetime.now()
    sid = f"{username}_{now.strftime('%Y%m%d_%H%M%S')}"
    sessions = load_sessions()
    sessions[sid] = {
        "id": sid,
        "username": username,
        "started": TS,
        "ended": None,
        "messages": [],
        "emotion": None,
        "topic": None,
        "summary": None,
    }
    save_sessions(sessions)

    # Link to user memory
    user_mem = get_user_mem(username)
    sids = user_mem.get("all_sessions", [])
    sids.append(sid)
    update_user_mem(username, {"all_sessions": sids})
    return sid

def append_message_to_session(sid: str, role: str, content: str):
    """Add a message to an existing session"""
    sessions = load_sessions()
    if sid not in sessions:
        return
    sessions[sid]["messages"].append({
        "role": role,
        "content": content,
        "ts": datetime.now().isoformat(),
    })
    save_sessions(sessions)

def close_session(sid: str, emotion: str | None, topic: str | None, summary: str | None):
    """Mark a session as completed with metadata"""
    from config import TS
    
    sessions = load_sessions()
    if sid not in sessions:
        return
    sessions[sid]["ended"] = datetime.now().isoformat()
    sessions[sid]["emotion"] = emotion
    sessions[sid]["topic"] = topic
    sessions[sid]["summary"] = summary
    save_sessions(sessions)

def get_user_sessions(username: str) -> list[dict]:
    """Return all sessions for a user, newest first"""
    sessions = load_sessions()
    user_sessions = [s for s in sessions.values() if s.get("username") == username]
    user_sessions.sort(key=lambda x: x.get("started", ""), reverse=True)
    return user_sessions

def get_session(sid: str) -> dict | None:
    """Get a specific session by ID"""
    sessions = load_sessions()
    return sessions.get(sid)