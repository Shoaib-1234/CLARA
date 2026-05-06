"""Core AI agent for Clara - AI Therapist with full memory recall"""

import json
import requests
import streamlit as st
from typing import Generator, List, Optional
from langchain_core.messages import HumanMessage, AIMessage
from config import OPENAI_API_KEY, OPENAI_BASE_URL, MODEL_NAME, TEMPERATURE, MAX_TOKENS


def stream_response(
    user_message: str,
    username: str,
    doc_mode: bool = False,
    retriever: Optional[object] = None,
    chat_history: List = None,
    images: List[str] = None,
) -> Generator[str, None, None]:
    """
    Stream Clara's therapeutic response with FULL conversation history.
    """
    # Import memory functions
    from memory.user_memory import (
        build_memory_context, 
        get_all_user_history,
        get_recent_conversations_summary
    )
    
    # Check if user is asking for a summary
    is_summary_request = any(phrase in user_message.lower() for phrase in [
        "summarize", "summary", "previous chats", "previous conversations",
        "what did we talk about", "what have we discussed", "remember",
        "past sessions", "history", "recap", "overview"
    ])
    
    # Get full history
    full_history = get_all_user_history(username)
    memory_context = build_memory_context(username)
    
    # If user asks for summary, provide comprehensive overview
    if is_summary_request:
        system_prompt = f"""You are Clara, an AI therapist with excellent memory.
        
The user is asking you to summarize your previous conversations. 
Draw from the following context to provide a warm, comprehensive summary.

{memory_context}

RESPONSE GUIDELINES:
1. Start warmly: "Of course! Here's what we've discussed..."
2. Group by major themes/topics (not chronologically)
3. Mention specific details they shared to show you truly remember
4. Note any progress or positive changes
5. Acknowledge ongoing struggles with compassion
6. End by asking if they'd like to explore any topic further
7. Keep it conversational, not clinical
8. If this is their first chat, say so warmly

TOTAL CONVERSATIONS: {full_history.get('total_conversations', 0)}
KEY FACTS YOU KNOW: {', '.join(full_history.get('key_facts', [])[:10])}
THERAPY GOALS: {', '.join([g.get('goal', '') for g in full_history.get('therapy_goals', []) if g.get('status') == 'active'])}
"""
    else:
        # Regular therapeutic conversation
        system_prompt = f"""You are Clara, a compassionate and professional AI therapist. 

Your approach:
- Warm, empathetic, and non-judgmental
- Remember details from ALL previous conversations
- Notice patterns and progress over time
- Ask thoughtful follow-up questions
- Provide evidence-based therapeutic techniques (CBT, mindfulness, etc.)
- Maintain appropriate therapeutic boundaries
- NEVER diagnose - you're a supportive companion, not a replacement for professional help

{memory_context}

IMPORTANT CONTEXT:
- They have had {full_history.get('total_conversations', 0)} conversations with you
- You know {len(full_history.get('key_facts', []))} key facts about them

If they mention something from a past conversation, acknowledge it warmly.
If they seem to be making progress, celebrate that with them.
If they're struggling with recurring issues, gently point out the pattern with compassion.

Keep responses natural and conversational. Use emojis sparingly but warmly.
For crisis situations, always encourage professional help when appropriate."""

    messages = [{"role": "system", "content": system_prompt}]
    
    # Add recent chat history for immediate context
    if chat_history:
        for msg in chat_history[-15:]:
            if isinstance(msg, HumanMessage):
                messages.append({"role": "user", "content": msg.content})
            elif isinstance(msg, AIMessage):
                messages.append({"role": "assistant", "content": msg.content})
    
    # Add document context if available
    if doc_mode and retriever:
        try:
            docs = retriever.invoke(user_message)
            if docs:
                context = "\n\n".join([f"Document: {doc.page_content[:500]}" 
                                      for doc in docs[:3]])
                messages.append({
                    "role": "system",
                    "content": f"Relevant document context:\n{context}"
                })
        except Exception:
            pass
    
    # Build user message with optional images
    if images and len(images) > 0:
        user_content = []
        for img in images:
            user_content.append({
                "type": "image_url",
                "image_url": {"url": img, "detail": "auto"}
            })
        user_content.append({"type": "text", "text": user_message})
        messages.append({"role": "user", "content": user_content})
    else:
        messages.append({"role": "user", "content": user_message})
    
    # Make API call
    try:
        if not OPENAI_API_KEY:
            yield "❌ API key not configured. Please set OPENROUTER_API_KEY in your .env file."
            return
        
        endpoint = f"{OPENAI_BASE_URL}/chat/completions"
        
        headers = {
            "Authorization": f"Bearer {OPENAI_API_KEY}",
            "Content-Type": "application/json",
            "HTTP-Referer": "http://localhost:8501",
            "X-Title": "CLARA AI Therapist",
        }
        
        payload = {
            "model": MODEL_NAME,
            "messages": messages,
            "stream": True,
            "temperature": TEMPERATURE,
            "max_tokens": MAX_TOKENS,
        }
        
        response = requests.post(
            endpoint,
            headers=headers,
            json=payload,
            stream=True,
            timeout=30,
        )
        
        if response.status_code == 404:
            yield "❌ API endpoint not found. Check your OpenRouter configuration."
            return
        elif response.status_code == 401:
            yield "❌ Invalid API key. Get a free key at https://openrouter.ai/keys"
            return
        elif response.status_code == 402:
            yield "❌ Insufficient credits. Please add credits to your OpenRouter account."
            return
        elif response.status_code != 200:
            error_msg = f"❌ API Error ({response.status_code})"
            try:
                error_detail = response.json()
                error_msg += f": {error_detail.get('error', {}).get('message', '')}"
            except:
                pass
            yield error_msg
            return
        
        # Stream response
        for line in response.iter_lines():
            if line:
                line_text = line.decode('utf-8')
                if line_text.startswith("data: "):
                    data_str = line_text[6:]
                    if data_str.strip() == "[DONE]":
                        break
                    try:
                        data = json.loads(data_str)
                        delta = data.get("choices", [{}])[0].get("delta", {})
                        content = delta.get("content", "")
                        if content:
                            yield content
                    except json.JSONDecodeError:
                        continue
                        
    except requests.exceptions.ConnectionError:
        yield "❌ Cannot connect to OpenRouter. Check your internet connection."
    except requests.exceptions.Timeout:
        yield "⏰ Request timed out. Please try again."
    except Exception as e:
        yield f"❌ Error: {str(e)[:200]}"


def init_embeddings():
    """Initialize embeddings - use text-embedding-3-large for 3072 dims or text-embedding-3-small for 1536"""
    from langchain_openai import OpenAIEmbeddings
    
    # text-embedding-3-small = 1536 dimensions
    # text-embedding-3-large = 3072 dimensions
    # text-embedding-ada-002 = 1536 dimensions
    
    return OpenAIEmbeddings(
        openai_api_key=OPENAI_API_KEY,
        openai_api_base=OPENAI_BASE_URL,
        model="text-embedding-3-small",  # 1536 dimensions
        # model="text-embedding-3-large",  # 3072 dimensions (use if you need larger)
    )