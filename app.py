"""Clara AI Therapist - Main Application"""

import streamlit as st
from ui.chat import render_chat
from ui.sidebar import render_sidebar
from ui.styles import apply_styles

# Page Configuration
st.set_page_config(
    page_title="Clara - AI Therapist",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Apply custom styles
apply_styles()

# Initialize session state
if "username" not in st.session_state:
    st.session_state.username = ""
if "user_identified" not in st.session_state:
    st.session_state.user_identified = False
if "messages" not in st.session_state:
    st.session_state.messages = []
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "current_chat_id" not in st.session_state:
    st.session_state.current_chat_id = None
if "session_emotion" not in st.session_state:
    st.session_state.session_emotion = None
if "session_topic" not in st.session_state:
    st.session_state.session_topic = None
if "doc_mode" not in st.session_state:
    st.session_state.doc_mode = False
if "retriever" not in st.session_state:
    st.session_state.retriever = None
if "current_doc" not in st.session_state:
    st.session_state.current_doc = None
if "pasted_images" not in st.session_state:
    st.session_state.pasted_images = []

# Render sidebar and main chat
render_sidebar()
render_chat()