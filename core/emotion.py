"""Emotion detection and pattern tracking for therapeutic insights"""

from config import OPENAI_API_KEY, OPENAI_BASE_URL
import requests
import json


def detect_emotion(text: str) -> str:
    """Detect the primary emotion in user's message"""
    try:
        response = requests.post(
            f"{OPENAI_BASE_URL}/chat/completions",
            headers={
                "Authorization": f"Bearer {OPENAI_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": "openai/gpt-3.5-turbo",
                "messages": [{
                    "role": "user",
                    "content": f"Detect the primary emotion in one word: {text[:200]}"
                }],
                "max_tokens": 10,
                "temperature": 0.3,
            },
            timeout=5,
        )
        if response.status_code == 200:
            emotion = response.json()["choices"][0]["message"]["content"].strip().lower()
            return emotion
    except Exception:
        pass
    return "neutral"


def detect_topic(text: str) -> str:
    """Detect the topic of conversation"""
    topics = [
        "anxiety", "depression", "relationships", "work_stress", 
        "family", "grief", "self_esteem", "trauma", "sleep",
        "anger", "loneliness", "life_changes", "health", "other"
    ]
    
    try:
        response = requests.post(
            f"{OPENAI_BASE_URL}/chat/completions",
            headers={
                "Authorization": f"Bearer {OPENAI_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": "openai/gpt-3.5-turbo",
                "messages": [{
                    "role": "user",
                    "content": f"Classify topic from: {topics}. Text: {text[:200]}"
                }],
                "max_tokens": 10,
                "temperature": 0.3,
            },
            timeout=5,
        )
        if response.status_code == 200:
            topic = response.json()["choices"][0]["message"]["content"].strip().lower()
            if topic in topics:
                return topic
    except Exception:
        pass
    
    # Fallback keyword matching
    text_lower = text.lower()
    if "anxiety" in text_lower or "anxious" in text_lower: return "anxiety"
    if "depress" in text_lower or "sad" in text_lower: return "depression"
    if "relationship" in text_lower or "partner" in text_lower: return "relationships"
    if "work" in text_lower or "job" in text_lower or "boss" in text_lower: return "work_stress"
    if "family" in text_lower or "parent" in text_lower: return "family"
    if "grief" in text_lower or "loss" in text_lower or "died" in text_lower: return "grief"
    if "sleep" in text_lower or "insomnia" in text_lower: return "sleep"
    if "lonely" in text_lower or "alone" in text_lower: return "loneliness"
    
    return "other"


def detect_key_facts(text: str) -> list:
    """Extract key facts about the user for memory"""
    try:
        response = requests.post(
            f"{OPENAI_BASE_URL}/chat/completions",
            headers={
                "Authorization": f"Bearer {OPENAI_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": "openai/gpt-3.5-turbo",
                "messages": [{
                    "role": "user",
                    "content": (
                        "Extract key personal facts from this message (3 max). "
                        "Format: list of short phrases. "
                        f"Text: {text[:300]}"
                    )
                }],
                "max_tokens": 50,
                "temperature": 0.3,
            },
            timeout=5,
        )
        if response.status_code == 200:
            facts_text = response.json()["choices"][0]["message"]["content"].strip()
            # Parse list format
            facts = [f.strip("- •1234567890. ") for f in facts_text.split("\n") if f.strip()]
            return facts[:3]
    except Exception:
        pass
    return []


def detect_emotional_pattern(username: str, recent_messages: list) -> list:
    """
    Analyze recent messages for emotional patterns.
    This helps Clara notice recurring themes across sessions.
    """
    if len(recent_messages) < 3:
        return []
    
    # Combine recent user messages
    user_texts = " ".join([
        msg.get("content", "") 
        for msg in recent_messages[-10:] 
        if msg.get("role") == "user"
    ])
    
    if not user_texts.strip():
        return []
    
    try:
        response = requests.post(
            f"{OPENAI_BASE_URL}/chat/completions",
            headers={
                "Authorization": f"Bearer {OPENAI_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": "openai/gpt-3.5-turbo",
                "messages": [{
                    "role": "user",
                    "content": (
                        "Analyze these messages for emotional patterns or recurring themes. "
                        "List 2-3 patterns if found. Be specific but brief.\n"
                        f"Messages: {user_texts[:500]}"
                    )
                }],
                "max_tokens": 100,
                "temperature": 0.5,
            },
            timeout=5,
        )
        if response.status_code == 200:
            patterns_text = response.json()["choices"][0]["message"]["content"].strip()
            patterns = [p.strip("- •1234567890. ") for p in patterns_text.split("\n") if p.strip()]
            return patterns[:3]
    except Exception:
        pass
    return []