"""Sidebar UI — chat list, user login, memory snapshot, document upload"""

import streamlit as st
from config import EMOTION_EMOJI
from memory.user_memory import (
    get_user_mem, load_memory, save_memory,
    get_user_chats, create_new_chat, delete_chat,
    switch_to_chat, rebuild_langchain_history,
)
from core.document import process_document


def render_sidebar():
    with st.sidebar:
        # ── Header + New Chat ─────────────────────────────────────────────────
        col1, col2 = st.columns([3, 1])
        with col1:
            st.markdown(
                '<p style="font-family:Syne,sans-serif;font-size:1.35rem;'
                'font-weight:800;color:#e8eaf0;">🌿 Clara</p>',
                unsafe_allow_html=True,
            )
        with col2:
            if st.session_state.user_identified:
                if st.button("➕", use_container_width=True, help="Start new conversation"):
                    _start_new_chat()

        st.markdown(
            '<p style="color:#6b7080;font-size:.73rem;font-family:\'DM Mono\',monospace;">'
            "AI Therapist · Multiple Chats</p>",
            unsafe_allow_html=True,
        )
        st.divider()

        render_user_login()

        if st.session_state.user_identified:
            st.divider()
            render_chat_list()
            st.divider()
            # REMOVED: render_image_upload() - no longer needed
            st.divider()
            render_memory_snapshot()
            st.divider()
            render_document_upload()
            st.divider()

            if st.button("🗑 Clear Current Chat", use_container_width=True):
                st.session_state.messages = []
                st.session_state.chat_history = []
                # REMOVED: st.session_state.pasted_images = []
                st.rerun()


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

def _start_new_chat():
    """Create a brand-new chat and wipe session state cleanly."""
    new_id = create_new_chat(st.session_state.username)
    st.session_state.messages = []
    st.session_state.chat_history = []
    st.session_state.current_chat_id = new_id
    st.session_state.session_emotion = None
    st.session_state.session_topic = None
    # REMOVED: st.session_state.pasted_images = []
    st.rerun()


def _switch_chat(username: str, chat_id: str, chat: dict):
    """Switch to a previous chat and fully restore its state."""
    switch_to_chat(username, chat_id)

    saved_messages = chat.get("messages", [])
    st.session_state.messages = saved_messages
    st.session_state.current_chat_id = chat_id
    st.session_state.session_emotion = chat.get("emotion")
    st.session_state.session_topic = chat.get("topic")
    # REMOVED: st.session_state.pasted_images = []

    # Rebuild LangChain history from saved messages
    st.session_state.chat_history = rebuild_langchain_history(saved_messages)

    st.rerun()


# ─────────────────────────────────────────────────────────────────────────────
# Sections
# ─────────────────────────────────────────────────────────────────────────────

def render_user_login():
    st.markdown("**👤 Who are you?**")
    name_input = st.text_input(
        "name",
        value=st.session_state.username,
        placeholder="Your name…",
        label_visibility="collapsed",
    )

    if st.button("✓ Start / Switch", use_container_width=True):
        new_name = name_input.strip()
        if new_name:
            if new_name != st.session_state.username:
                # Full reset for new user
                st.session_state.messages = []
                st.session_state.chat_history = []
                st.session_state.current_chat_id = None
                st.session_state.session_emotion = None
                st.session_state.session_topic = None
                # REMOVED: st.session_state.pasted_images = []

            st.session_state.username = new_name
            st.session_state.user_identified = True
            get_user_mem(new_name)
            st.rerun()

    if st.session_state.user_identified:
        st.markdown(
            f'<span class="name-pill">🙋 {st.session_state.username}</span>',
            unsafe_allow_html=True,
        )


def render_chat_list():
    if not st.session_state.user_identified:
        return

    username = st.session_state.username
    chats = get_user_chats(username)

    if not chats:
        st.info("No chats yet. Click ➕ to start!")
        return

    st.markdown("**💬 Your Conversations**")

    # Newest first
    sorted_chats = sorted(
        chats.items(),
        key=lambda x: x[1].get("updated_at", ""),
        reverse=True,
    )

    current_id = st.session_state.get("current_chat_id")

    for chat_id, chat in sorted_chats:
        title = chat.get("title", "💬 New Conversation")
        messages = chat.get("messages", [])
        emotion = chat.get("emotion")

        # Last user message as preview
        preview = next(
            (m.get("content", "")[:55] for m in reversed(messages) if m.get("role") == "user"),
            "",
        )

        emoji = EMOTION_EMOJI.get(emotion, "") if emotion else ""
        is_active = chat_id == current_id

        col1, col2 = st.columns([5, 1])
        with col1:
            # Highlight the currently open chat
            label = f"{'▶ ' if is_active else ''}{title}"
            if preview:
                label += f"\n\n_{preview}…_"

            if st.button(label, key=f"chat_{chat_id}", use_container_width=True):
                if not is_active:
                    _switch_chat(username, chat_id, chat)

        with col2:
            if st.button("🗑", key=f"del_{chat_id}", help="Delete this chat"):
                delete_chat(username, chat_id)
                # If we deleted the active chat, reset
                if chat_id == current_id:
                    st.session_state.current_chat_id = None
                    st.session_state.messages = []
                    st.session_state.chat_history = []
                    # REMOVED: st.session_state.pasted_images = []
                st.rerun()


# REMOVED ENTIRE FUNCTION: render_image_upload()
# This function is no longer needed as clipboard paste is handled by the mic UI


def render_memory_snapshot():
    if not st.session_state.user_identified:
        return

    username = st.session_state.username
    user_mem = get_user_mem(username)
    facts = user_mem.get("key_facts", [])
    chats = user_mem.get("chats", {})

    st.markdown("**📊 Stats**")
    st.markdown(f"- Total chats: **{len(chats)}**")

    if facts:
        with st.expander(f"📌 Things Clara knows ({len(facts)})", expanded=False):
            for f in facts:
                st.markdown(f'<div class="mem-card">• {f}</div>', unsafe_allow_html=True)

    if st.button("🗑 Clear All My Data", use_container_width=True):
        mem = load_memory()
        if username in mem:
            del mem[username]
            save_memory(mem)
        st.session_state.messages = []
        st.session_state.chat_history = []
        st.session_state.current_chat_id = None
        # REMOVED: st.session_state.pasted_images = []
        st.success("All your data cleared!")
        st.rerun()


def render_document_upload():
    st.markdown("**📄 Upload Document**")
    uploaded_file = st.file_uploader(
        "PDF or TXT", type=["pdf", "txt"], label_visibility="collapsed"
    )

    if uploaded_file:
        if st.button("⚙️ Process", use_container_width=True):
            with st.spinner("Processing…"):
                retriever, chunks, name, error = process_document(uploaded_file)
                if retriever:
                    st.session_state.retriever = retriever
                    st.session_state.current_doc = name
                    st.session_state.doc_mode = True
                    st.success(f"✅ {name} · {chunks} chunks")
                    st.rerun()
                else:
                    st.error(f"Failed: {error or name}")

    if st.session_state.get("doc_mode", False):
        st.info(f"📚 {st.session_state.current_doc}")
        if st.button("🗑 Remove Doc", use_container_width=True):
            st.session_state.retriever = None
            st.session_state.current_doc = None
            st.session_state.doc_mode = False
            st.rerun()