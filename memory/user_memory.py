"""User memory management - AI therapist with FULL conversation history recall"""

import json
import os
import re
import requests
from datetime import datetime
from typing import List, Dict, Optional
from config import MEMORY_FILE, TS, OPENAI_API_KEY, OPENAI_BASE_URL


# ─────────────────────────────────────────────────────────────────────────────
# Core persistence
# ─────────────────────────────────────────────────────────────────────────────

def load_memory() -> dict:
    """Load entire memory from JSON file"""
    if os.path.exists(MEMORY_FILE):
        try:
            with open(MEMORY_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


def save_memory(mem: dict):
    """Save memory to JSON file"""
    with open(MEMORY_FILE, "w", encoding="utf-8") as f:
        json.dump(mem, f, indent=2, ensure_ascii=False)


# ─────────────────────────────────────────────────────────────────────────────
# User memory
# ─────────────────────────────────────────────────────────────────────────────

def get_user_mem(username: str) -> dict:
    """Get or create user memory"""
    mem = load_memory()
    if username not in mem:
        mem[username] = {
            "name": username,
            "created_at": TS,
            "last_seen": TS,
            "first_visit": True,
            "total_visits": 1,
            "current_chat_id": None,
            "chats": {},
            "key_facts": [],
            "therapy_notes": [],  # Therapist's ongoing notes
            "emotional_patterns": [],  # Track patterns over time
            "therapy_goals": [],  # User's therapy goals
            "crisis_history": [],  # Track any crisis moments
            "session_summaries": [],  # Summary of each session
        }
        save_memory(mem)
        return mem[username]

    user_data = mem[username]
    user_data["last_seen"] = TS
    
    # Track visits
    if user_data.get("first_visit"):
        user_data["first_visit"] = False
    user_data["total_visits"] = user_data.get("total_visits", 0) + 1
    
    save_memory(mem)
    return user_data


def update_user_mem(username: str, updates: dict):
    """Update user memory"""
    mem = load_memory()
    if username not in mem:
        get_user_mem(username)
        mem = load_memory()
    mem[username].update(updates)
    mem[username]["last_seen"] = TS
    save_memory(mem)


def is_first_visit(username: str) -> bool:
    """Check if this is user's first visit"""
    mem = load_memory()
    if username not in mem:
        return True
    return mem[username].get("first_visit", True)


# ─────────────────────────────────────────────────────────────────────────────
# AI-powered title generation
# ─────────────────────────────────────────────────────────────────────────────

def generate_chat_title_ai(messages: list) -> str:
    """
    Call the LLM to generate a title based on the FULL conversation.
    Falls back to keyword matching if the API call fails.
    """
    # Build full transcript (all messages, truncate each at 300 chars)
    transcript = ""
    for msg in messages:
        role = msg.get("role", "")
        content = msg.get("content", "")[:300]
        if role in ("user", "assistant"):
            transcript += f"{role.capitalize()}: {content}\n"

    if not transcript.strip():
        return "💬 New Conversation"

    prompt = (
        "Read this FULL conversation carefully and identify the single dominant topic.\n"
        "Generate ONE short chat title (3-6 words max) that best represents "
        "what the ENTIRE conversation was about — not just the start.\n"
        "Rules:\n"
        "- Start with ONE relevant emoji\n"
        "- Capture the main/recurring topic\n"
        "- Be specific, not generic\n"
        "- No quotes, no punctuation at end\n"
        "Examples: '💼 Job Interview Anxiety', '💕 Conflict With Partner', '😴 Chronic Insomnia Help'\n\n"
        f"Conversation:\n{transcript}\n\n"
        "Title:"
    )

    try:
        response = requests.post(
            f"{OPENAI_BASE_URL}/chat/completions",
            headers={
                "Authorization": f"Bearer {OPENAI_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": "openai/gpt-3.5-turbo",
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": 20,
                "temperature": 0.4,
            },
            timeout=8,
        )
        if response.status_code == 200:
            raw = response.json()["choices"][0]["message"]["content"].strip()
            title = re.sub(r'^["\']|["\']$', "", raw).strip(" .")
            if title:
                return title[:60]
    except Exception:
        pass

    return _keyword_title(messages)


def _keyword_title(messages: list) -> str:
    """Simple keyword-based title as fallback."""
    for msg in messages:
        if msg.get("role") == "user":
            text = msg.get("content", "").lower()
            if "anxiety" in text or "anxious" in text:
                return "💭 Anxiety & Worries"
            elif "depress" in text or "sad" in text or "hopeless" in text:
                return "💙 Depression & Sadness"
            elif "relationship" in text or "partner" in text or "boyfriend" in text or "girlfriend" in text:
                return "💕 Relationship Matters"
            elif "work" in text or "job" in text or "career" in text or "boss" in text:
                return "💼 Work & Career"
            elif "stress" in text or "overwhelmed" in text or "burnout" in text:
                return "😰 Stress & Overwhelm"
            elif "sleep" in text or "insomnia" in text or "tired" in text:
                return "😴 Sleep & Rest"
            elif "family" in text or "parent" in text or "mother" in text or "father" in text:
                return "🏠 Family Matters"
            elif "lonely" in text or "alone" in text:
                return "🫂 Loneliness"
            elif "angry" in text or "frustrated" in text:
                return "😤 Anger & Frustration"
            elif "grief" in text or "loss" in text or "died" in text:
                return "🕊️ Grief & Loss"
            else:
                words = text.split()[:5]
                return f"💬 {' '.join(words)[:35]}…"
    return "💬 New Conversation"


# ─────────────────────────────────────────────────────────────────────────────
# Chat management
# ─────────────────────────────────────────────────────────────────────────────

def get_user_chats(username: str) -> dict:
    """Get all chats for a user"""
    return get_user_mem(username).get("chats", {})


def create_new_chat(username: str) -> str:
    """Create a new chat and set it as current."""
    user_mem = get_user_mem(username)
    chats = user_mem.get("chats", {})

    chat_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    chats[chat_id] = {
        "id": chat_id,
        "title": "💬 New Conversation",
        "created_at": TS,
        "updated_at": TS,
        "messages": [],
        "emotion": None,
        "topic": None,
        "summary": None,
        "therapy_notes": "",  # Session-specific notes
    }
    update_user_mem(username, {"chats": chats, "current_chat_id": chat_id})
    return chat_id


def get_current_chat(username: str) -> dict:
    """Return the current active chat dict (creates one if none exists)."""
    user_mem = get_user_mem(username)
    current_id = user_mem.get("current_chat_id")
    chats = user_mem.get("chats", {})

    if current_id and current_id in chats:
        return chats[current_id]

    new_id = create_new_chat(username)
    return get_user_chat_by_id(username, new_id)


def get_user_chat_by_id(username: str, chat_id: str) -> dict:
    """Get a specific chat by ID"""
    user_mem = get_user_mem(username)
    return user_mem.get("chats", {}).get(chat_id, {})


def add_message_to_chat(username, chat_id, role, content, images=None):
    """Add a message to a specific chat with optional images."""
    mem = load_memory()

    if username not in mem:
        mem[username] = {"chats": {}, "key_facts": [], "therapy_notes": []}
    if "chats" not in mem[username]:
        mem[username]["chats"] = {}
    if chat_id not in mem[username]["chats"]:
        mem[username]["chats"][chat_id] = {
            "id": chat_id,
            "title": "💬 New Conversation",
            "messages": [],
            "created_at": datetime.now().isoformat(),
        }

    message = {
        "role": role,
        "content": content,
        "timestamp": datetime.now().isoformat(),
    }
    if images:
        message["images"] = images

    mem[username]["chats"][chat_id]["messages"].append(message)
    mem[username]["chats"][chat_id]["updated_at"] = datetime.now().isoformat()
    save_memory(mem)

    # After assistant replies and we have enough context, regenerate title
    all_messages = mem[username]["chats"][chat_id]["messages"]
    if role == "assistant" and len(all_messages) >= 4:
        _async_update_title(username, chat_id, all_messages)


def _async_update_title(username: str, chat_id: str, messages: list):
    """Generate and save the AI title"""
    new_title = generate_chat_title_ai(messages)
    user_mem = get_user_mem(username)
    chats = user_mem.get("chats", {})
    if chat_id in chats:
        chats[chat_id]["title"] = new_title
        update_user_mem(username, {"chats": chats})


def update_chat_metadata(username: str, chat_id: str, emotion: str, topic: str, summary: str):
    """Update chat metadata"""
    user_mem = get_user_mem(username)
    chats = user_mem.get("chats", {})
    if chat_id in chats:
        if emotion:
            chats[chat_id]["emotion"] = emotion
        if topic:
            chats[chat_id]["topic"] = topic
        if summary:
            chats[chat_id]["summary"] = summary
        chats[chat_id]["updated_at"] = TS
        update_user_mem(username, {"chats": chats})


def delete_chat(username: str, chat_id: str):
    """Delete a chat"""
    user_mem = get_user_mem(username)
    chats = user_mem.get("chats", {})
    if chat_id not in chats:
        return
    del chats[chat_id]

    if user_mem.get("current_chat_id") == chat_id:
        remaining = sorted(chats.keys(), reverse=True)
        if remaining:
            update_user_mem(username, {"chats": chats, "current_chat_id": remaining[0]})
        else:
            new_id = create_new_chat(username)
            update_user_mem(username, {"chats": chats, "current_chat_id": new_id})
    else:
        update_user_mem(username, {"chats": chats})


def switch_to_chat(username: str, chat_id: str) -> bool:
    """Switch to a different chat"""
    user_mem = get_user_mem(username)
    if chat_id in user_mem.get("chats", {}):
        update_user_mem(username, {"current_chat_id": chat_id})
        return True
    return False


# ─────────────────────────────────────────────────────────────────────────────
# Therapy-specific memory functions
# ─────────────────────────────────────────────────────────────────────────────

def add_therapy_note(username: str, note: str, category: str = "general"):
    """Add a therapy note about the user"""
    user_mem = get_user_mem(username)
    notes = user_mem.get("therapy_notes", [])
    notes.append({
        "note": note,
        "category": category,
        "timestamp": TS,
        "chat_id": user_mem.get("current_chat_id")
    })
    update_user_mem(username, {"therapy_notes": notes[-50:]})  # Keep last 50 notes


def add_emotional_pattern(username: str, pattern: str):
    """Track emotional patterns over time"""
    user_mem = get_user_mem(username)
    patterns = user_mem.get("emotional_patterns", [])
    patterns.append({
        "pattern": pattern,
        "timestamp": TS,
        "detected_in_chat": user_mem.get("current_chat_id")
    })
    update_user_mem(username, {"emotional_patterns": patterns[-20:]})  # Keep last 20


def add_therapy_goal(username: str, goal: str, status: str = "active"):
    """Add or update therapy goals"""
    user_mem = get_user_mem(username)
    goals = user_mem.get("therapy_goals", [])
    goals.append({
        "goal": goal,
        "status": status,
        "created_at": TS,
        "updated_at": TS
    })
    update_user_mem(username, {"therapy_goals": goals})


def add_crisis_event(username: str, description: str, severity: str = "moderate"):
    """Log crisis events for therapist awareness"""
    user_mem = get_user_mem(username)
    crises = user_mem.get("crisis_history", [])
    crises.append({
        "description": description,
        "severity": severity,
        "timestamp": TS,
        "chat_id": user_mem.get("current_chat_id")
    })
    update_user_mem(username, {"crisis_history": crises})


def get_all_user_history(username: str) -> Dict:
    """
    Get complete user history across all chats.
    This is the KEY function for therapeutic continuity.
    """
    user_mem = get_user_mem(username)
    
    # Collect all messages from all chats (sorted by time)
    all_messages = []
    for chat_id, chat in user_mem.get("chats", {}).items():
        for msg in chat.get("messages", []):
            all_messages.append({
                "chat_id": chat_id,
                "chat_title": chat.get("title", "Untitled"),
                "role": msg.get("role"),
                "content": msg.get("content"),
                "timestamp": msg.get("timestamp"),
                "emotion": chat.get("emotion"),
                "topic": chat.get("topic"),
            })
    
    # Sort by timestamp
    all_messages.sort(key=lambda x: x.get("timestamp", ""))
    
    return {
        "user_info": {
            "name": username,
            "first_visit": user_mem.get("first_visit"),
            "total_visits": user_mem.get("total_visits", 0),
            "created_at": user_mem.get("created_at"),
            "last_seen": user_mem.get("last_seen"),
        },
        "key_facts": user_mem.get("key_facts", []),
        "therapy_notes": user_mem.get("therapy_notes", []),
        "emotional_patterns": user_mem.get("emotional_patterns", []),
        "therapy_goals": user_mem.get("therapy_goals", []),
        "crisis_history": user_mem.get("crisis_history", []),
        "session_summaries": user_mem.get("session_summaries", []),
        "recent_messages": all_messages[-20:],  # Last 20 messages across all chats
        "total_conversations": len(user_mem.get("chats", {})),
        "total_messages": len(all_messages),
    }


def get_recent_conversations_summary(username: str, num_recent: int = 3) -> str:
    """
    Generate a summary of recent conversations for context.
    This helps Clara remember what was discussed in previous sessions.
    """
    user_mem = get_user_mem(username)
    chats = user_mem.get("chats", {})
    
    # Sort chats by last updated
    sorted_chats = sorted(
        chats.items(),
        key=lambda x: x[1].get("updated_at", ""),
        reverse=True
    )
    
    summary_parts = []
    for chat_id, chat in sorted_chats[:num_recent]:
        title = chat.get("title", "Untitled")
        emotion = chat.get("emotion", "")
        topic = chat.get("topic", "")
        messages = chat.get("messages", [])
        
        # Get first and last user messages for context
        user_messages = [m for m in messages if m.get("role") == "user"]
        first_msg = user_messages[0].get("content", "")[:100] if user_messages else ""
        last_msg = user_messages[-1].get("content", "")[:100] if user_messages else ""
        
        summary_parts.append(
            f"📝 {title}"
            f"{' | Emotion: ' + emotion if emotion else ''}"
            f"{' | Topic: ' + topic if topic else ''}"
            f"\n   Started: {first_msg}..."
            f"\n   Last: {last_msg}..."
            f"\n   Messages: {len(messages)}"
        )
    
    return "\n\n".join(summary_parts) if summary_parts else "No previous conversations"


# ─────────────────────────────────────────────────────────────────────────────
# LangChain chat history reconstruction
# ─────────────────────────────────────────────────────────────────────────────

def rebuild_langchain_history(messages: list) -> list:
    """
    Convert saved message dicts back into LangChain message objects
    so Clara has full memory when reopening an old chat.
    """
    from langchain_core.messages import AIMessage, HumanMessage
    history = []
    for msg in messages:
        role = msg.get("role")
        content = msg.get("content", "")
        if role == "user":
            history.append(HumanMessage(content=content))
        elif role == "assistant":
            history.append(AIMessage(content=content))
    # Keep last 30 turns to avoid context overflow
    return history[-30:]


# ─────────────────────────────────────────────────────────────────────────────
# Memory context for agent - THE KEY FUNCTION
# ─────────────────────────────────────────────────────────────────────────────

def build_memory_context(username: str, chat_id: str = None) -> str:
    """
    Build COMPREHENSIVE context for Clara.
    This includes:
    - Previous conversations summary
    - Key facts about the user
    - Emotional patterns
    - Therapy goals
    - Current chat context
    """
    user_mem = get_user_mem(username)
    
    if is_first_visit(username):
        return (
            "FIRST_TIME_USER - This person has NEVER talked to you before. "
            "Do NOT say 'welcome back' or imply prior meetings. Greet as a new friend."
        )

    if not chat_id:
        chat_id = user_mem.get("current_chat_id")

    chats = user_mem.get("chats", {})
    current_chat = chats.get(chat_id, {})
    
    lines = []
    
    # 1. User relationship status
    total_chats = len(chats)
    total_visits = user_mem.get("total_visits", 0)
    
    if total_chats == 0:
        lines.append("RETURNING_USER_NEW_CHAT - This person has talked to you before but started a new conversation.")
    else:
        lines.append(f"You have had {total_chats} conversations with this person over {total_visits} visits.")
    
    # 2. Recent conversations summary (CRITICAL for therapeutic continuity)
    recent_summary = get_recent_conversations_summary(username, num_recent=3)
    if recent_summary and total_chats > 0:
        lines.append(f"RECENT CONVERSATIONS:\n{recent_summary}")
    
    # 3. Current chat context
    if current_chat:
        lines.append(f"CURRENT CHAT: {current_chat.get('title', 'General conversation')}")
        if current_chat.get("emotion"):
            lines.append(f"Current emotion: {current_chat['emotion']}")
        if current_chat.get("topic"):
            lines.append(f"Current topic: {current_chat['topic']}")
    
    # 4. Key facts about the user
    facts = user_mem.get("key_facts", [])
    if facts:
        lines.append(f"THINGS YOU KNOW ABOUT THEM: {', '.join(facts[:10])}")
    
    # 5. Therapy goals
    goals = user_mem.get("therapy_goals", [])
    active_goals = [g for g in goals if g.get("status") == "active"]
    if active_goals:
        goals_text = ", ".join([g["goal"] for g in active_goals[-3:]])
        lines.append(f"THERAPY GOALS: {goals_text}")
    
    # 6. Emotional patterns
    patterns = user_mem.get("emotional_patterns", [])
    if patterns:
        recent_patterns = [p["pattern"] for p in patterns[-3:]]
        lines.append(f"EMOTIONAL PATTERNS NOTICED: {'; '.join(recent_patterns)}")
    
    # 7. Crisis history (if any)
    crises = user_mem.get("crisis_history", [])
    if crises:
        recent_crises = [c for c in crises[-2:]]
        if recent_crises:
            lines.append(f"RECENT CONCERNS: {'; '.join([c['description'][:100] for c in recent_crises])}")
    
    # 8. Therapist notes
    notes = user_mem.get("therapy_notes", [])
    if notes:
        recent_notes = notes[-5:]
        lines.append(f"YOUR NOTES: {'; '.join([n['note'][:100] for n in recent_notes])}")
    
    return "\n".join(lines)