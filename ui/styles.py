"""CSS styles for smooth Clara interface"""

STYLES = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@700;800&family=Inter:wght@300;400;500&family=DM+Mono:wght@400;500&display=swap');

:root {
    --bg:#0d0f14;
    --surface:#161922;
    --border:#252835;
    --accent:#7c6af7;
    --green:#6af7b8;
    --text:#e8eaf0;
    --muted:#6b7080;
    --user-bg:#1a1d2e;
    --ai-bg:#13161f;
}

/* Main container */
.stApp {
    background: var(--bg) !important;
}

/* Smooth scrolling for chat */
.main > div {
    scroll-behavior: smooth !important;
}

/* Chat message containers - no flickering */
.stChatMessage {
    border-radius: 14px !important;
    border: 1px solid var(--border) !important;
    margin-bottom: 0.75rem !important;
    padding: 0.9rem 1.1rem !important;
    background: var(--ai-bg) !important;
    font-size: 0.96rem !important;
    line-height: 1.75 !important;
    animation: fadeIn 0.2s ease-in !important;
}

@keyframes fadeIn {
    from {
        opacity: 0;
        transform: translateY(5px);
    }
    to {
        opacity: 1;
        transform: translateY(0);
    }
}

.stChatMessage [data-testid="stChatMessageContent"] {
    background: transparent !important;
}

/* User messages */
.stChatMessage[data-testid*="user"] {
    background: var(--user-bg) !important;
}

/* Input field - stable positioning */
.stChatInput {
    position: sticky !important;
    bottom: 0 !important;
    background: var(--bg) !important;
    padding-top: 1rem !important;
    z-index: 100 !important;
}

.stChatInput textarea {
    background: var(--surface) !important;
    border: 1px solid var(--border) !important;
    border-radius: 14px !important;
    color: var(--text) !important;
    font-size: 0.95rem !important;
    transition: all 0.2s ease !important;
}

.stChatInput textarea:focus {
    border-color: var(--accent) !important;
    box-shadow: 0 0 0 2px rgba(124, 106, 247, 0.2) !important;
    outline: none !important;
}

/* Sidebar */
section[data-testid="stSidebar"] {
    background: var(--surface) !important;
    border-right: 1px solid var(--border) !important;
}

/* Title */
.clara-title {
    font-family: 'Syne', sans-serif;
    font-size: 2rem;
    font-weight: 800;
    letter-spacing: -0.03em;
    background: linear-gradient(135deg, var(--accent), var(--green));
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    margin-bottom: 0;
}

.clara-sub {
    color: var(--muted);
    font-size: 0.76rem;
    letter-spacing: 0.04em;
    margin-top: 0.1rem;
    font-family: 'DM Mono', monospace;
}

/* Hide default elements */
#MainMenu, footer, header {
    visibility: hidden;
}

/* Container padding */
.block-container {
    padding-top: 1.2rem !important;
    max-width: 880px !important;
    margin: auto !important;
    padding-bottom: 5rem !important;
}

/* Buttons */
.stButton > button {
    background: transparent !important;
    border: 1px solid var(--border) !important;
    color: var(--text) !important;
    border-radius: 8px !important;
    transition: all 0.18s ease !important;
}

.stButton > button:hover {
    border-color: var(--accent) !important;
    color: var(--accent) !important;
}

/* Name pill */
.name-pill {
    display: inline-block;
    background: var(--accent);
    color: #fff;
    border-radius: 20px;
    padding: 0.15rem 0.75rem;
    font-size: 0.78rem;
    font-weight: 600;
    margin-top: 0.35rem;
}

/* Memory card */
.mem-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 0.7rem 0.9rem;
    margin-bottom: 0.4rem;
    font-size: 0.8rem;
    color: var(--muted);
    line-height: 1.6;
}
</style>
"""

def apply_styles():
    """Apply CSS styles to the Streamlit app"""
    import streamlit as st
    st.markdown(STYLES, unsafe_allow_html=True)
