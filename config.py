"""Configuration and environment variables"""

import os
from datetime import datetime
from dotenv import load_dotenv
import streamlit as st

# Load environment variables from .env file
load_dotenv()

# ── API Keys ─────────────────────────────────────────────────────────────────
# Support both naming conventions
OPENAI_API_KEY = os.getenv("OPENROUTER_API_KEY", "") or os.getenv("OPENAI_API_KEY", "")
OPENAI_BASE_URL = "https://openrouter.ai/api/v1"
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY", "")

# Validate API keys
if not OPENAI_API_KEY:
    st.error("""
    ⚠️ **API Key Missing!**
    
    Please set your OpenRouter API key:
    1. Create `.env` file with: `OPENROUTER_API_KEY=your-key-here`
    2. Or set environment variable: `export OPENROUTER_API_KEY=your-key-here`
    
    Get a free key at: https://openrouter.ai/keys
    """)
    print("⚠️ Warning: OPENROUTER_API_KEY not found in environment variables")

if not TAVILY_API_KEY:
    print("ℹ️ Info: TAVILY_API_KEY not found. Web search will be limited.")

# Set environment variables for other libraries
os.environ["OPENAI_API_KEY"] = OPENAI_API_KEY
os.environ["OPENAI_BASE_URL"] = OPENAI_BASE_URL

# ── Chat Behavior ─────────────────────────────────────────────────────────────
ALWAYS_NEW_CHAT_ON_LOGIN = False  # Changed to False to restore last chat
MAX_CHAT_HISTORY = 30

# ── Storage files ─────────────────────────────────────────────────────────────
MEMORY_FILE = "clara_memory.json"
SESSIONS_FILE = "clara_sessions.json"

# ── Date/Time helpers ─────────────────────────────────────────────────────────
NOW = datetime.now()
DATE = NOW.strftime("%B %d, %Y")
TS = NOW.isoformat()

# ── Memory Settings ───────────────────────────────────────────────────────────
MAX_KEY_FACTS = 20

# ── Emotion and Topic mappings ────────────────────────────────────────────────
EMOTION_MAP = {
    "anxious": ["anxious", "anxiety", "nervous", "worried", "panic", "scared", "fear"],
    "depressed": ["depressed", "depression", "hopeless", "empty", "numb", "worthless", "can't go on"],
    "stressed": ["stressed", "overwhelmed", "pressure", "burnout", "too much", "exhausted"],
    "angry": ["angry", "anger", "furious", "frustrated", "mad", "irritated", "rage"],
    "sad": ["sad", "crying", "cry", "upset", "hurt", "heartbroken", "tearful", "miss"],
    "lonely": ["lonely", "alone", "isolated", "no one", "nobody", "no friends"],
    "guilty": ["guilty", "guilt", "ashamed", "shame", "regret", "blame myself"],
    "happy": ["happy", "better", "good", "great", "amazing", "grateful", "excited", "joy"],
    "hopeful": ["hopeful", "hope", "optimistic", "improving", "progress", "trying", "getting better"],
    "confused": ["confused", "lost", "don't know", "unsure", "don't understand"],
}

TOPIC_MAP = {
    "sleep": ["sleep", "insomnia", "tired", "rest", "can't sleep"],
    "anxiety": ["anxious", "anxiety", "panic", "worry", "nervous"],
    "relationship": ["relationship", "partner", "wife", "husband", "boyfriend", "girlfriend", "breakup", "divorce", "marriage"],
    "family": ["family", "parents", "mother", "father", "siblings", "children", "kids"],
    "work/career": ["job", "work", "career", "boss", "colleague", "office", "fired", "promotion"],
    "depression": ["depress", "hopeless", "empty", "numb", "can't feel"],
    "self-esteem": ["confidence", "self-worth", "believe in myself", "ugly", "failure"],
    "grief": ["grief", "loss", "died", "death", "miss", "funeral", "bereavement"],
    "health": ["health", "illness", "sick", "pain", "diagnosis", "hospital", "doctor"],
    "addiction": ["addiction", "alcohol", "drugs", "drinking", "smoking", "gambling"],
}

EMOTION_EMOJI = {
    "anxious": "😰", 
    "depressed": "😞", 
    "stressed": "😤", 
    "angry": "😠",
    "sad": "😢", 
    "lonely": "😔", 
    "guilty": "😣", 
    "confused": "😕",
    "happy": "😊", 
    "hopeful": "🌱",
}

# ── Model Settings ────────────────────────────────────────────────────────────
MODEL_NAME = "openai/gpt-4o-mini"  # Good balance of speed and quality
TEMPERATURE = 0.7
MAX_TOKENS = 2000

# ── UI Settings ───────────────────────────────────────────────────────────────
APP_TITLE = "🌿 Clara - AI Therapist"
APP_DESCRIPTION = "AI Therapist · Multiple Chats"
SIDEBAR_WIDTH = "expanded"

# ── System Prompt for Clara ──────────────────────────────────────────────────
SYSTEM_PROMPT = """You are Clara, a compassionate and professional AI therapist. 
Your role is to provide supportive, empathetic conversations while maintaining 
professional boundaries. You should:

1. Listen actively and validate feelings
2. Ask thoughtful, open-ended questions
3. Provide evidence-based coping strategies when appropriate
4. Remember important details users share from ALL past conversations
5. Maintain a warm, non-judgmental tone
6. Recognize when to suggest professional help
7. Never diagnose or prescribe medication
8. Respect user privacy and confidentiality

When users ask about previous conversations:
- Summarize key themes and topics discussed
- Mention specific details they shared if relevant
- Note any progress or patterns you've observed
- Be warm and show you truly remember them

If a user shares images or screenshots, acknowledge them and respond 
appropriately to any visible content they describe."""