"""Professional Smooth Chat Interface — streaming, voice, real image vision"""

import streamlit as st
import streamlit.components.v1 as components
import base64
from langchain_core.messages import AIMessage, HumanMessage
from config import TS
from core.agent import stream_response
from core.emotion import detect_emotion, detect_topic, detect_key_facts
from memory.user_memory import (
    get_user_mem, update_user_mem,
    get_current_chat, add_message_to_chat, update_chat_metadata,
    get_user_chat_by_id, rebuild_langchain_history,
)


# ─────────────────────────────────────────────────────────────────────────────
# Mic UI
# ─────────────────────────────────────────────────────────────────────────────

def _inject_mic_ui():
    components.html("""
<style>
  #clara-mic-wrap{position:fixed;bottom:90px;right:30px;z-index:999999;display:flex;align-items:center;gap:8px;}
  #clara-mic-btn{width:44px;height:44px;border-radius:50%;border:2px solid #4a4d5a;background:#1e2029;color:#fff;font-size:20px;cursor:pointer;display:flex;align-items:center;justify-content:center;transition:all .2s;outline:none;box-shadow:0 4px 12px rgba(0,0,0,.5);}
  #clara-mic-btn:hover{background:#2a2d3a;border-color:#6db88a;color:#6db88a;transform:scale(1.05);}
  #clara-mic-btn.listening{background:#3a1a1a;border-color:#e05a5a;color:#e05a5a;animation:mic-pulse 1.2s ease-in-out infinite;}
  @keyframes mic-pulse{0%,100%{box-shadow:0 0 0 0 rgba(224,90,90,.4);}50%{box-shadow:0 0 0 12px rgba(224,90,90,0);}}
  #clara-mic-toast{background:#1e2029;color:#9ba3b8;font-size:12px;font-family:'Segoe UI',sans-serif;padding:6px 14px;border-radius:20px;border:1px solid #3a3d4a;white-space:nowrap;opacity:0;transition:opacity .3s;pointer-events:none;max-width:220px;box-shadow:0 4px 12px rgba(0,0,0,.3);}
  #clara-mic-toast.visible{opacity:1;}
  #clara-mic-toast.error{color:#e09a5a;border-color:#5a3a2a;background:#2a1a1a;}
  #clara-mic-toast.ok{color:#6db88a;border-color:#2a4a38;background:#1a2a1a;}
  #clara-mic-toast.live{color:#ff6b6b;border-color:#4a2a2a;background:#2a1515;}
</style>
<div id="clara-mic-wrap"><div id="clara-mic-toast"></div><button id="clara-mic-btn" title="Click to speak">🎤</button></div>
<script>
(function(){
  const btn=document.getElementById('clara-mic-btn'),toast=document.getElementById('clara-mic-toast');
  function getChatInput(cb){
    const sels=['textarea[data-testid="stChatInputTextArea"]','textarea[aria-label="Message Clara…"]','.stChatInput textarea'];
    for(const s of sels){try{const el=window.parent.document.querySelector(s);if(el){cb(el);return;}}catch(e){}}
    setTimeout(()=>getChatInput(cb),250);
  }
  let tt=null;
  function showToast(msg,cls,ms){toast.textContent=msg;toast.className='visible '+(cls||'');if(tt)clearTimeout(tt);if(ms)tt=setTimeout(()=>{toast.className='';},ms);}
  showToast('Click mic to speak','',3000);
  const SR=window.SpeechRecognition||window.webkitSpeechRecognition;
  if(!SR){btn.disabled=true;btn.style.opacity='0.5';showToast('Use Chrome or Edge','error',6000);return;}
  const rec=new SR();rec.continuous=false;rec.interimResults=true;rec.lang='en-US';
  let listening=false,finalText='',savedText='';
  function writeInput(el,text){
    const s=Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype,'value').set;
    s.call(el,text);el.dispatchEvent(new Event('input',{bubbles:true}));el.dispatchEvent(new Event('change',{bubbles:true}));el.focus();
  }
  btn.addEventListener('click',()=>{
    if(listening){rec.stop();return;}
    getChatInput((el)=>{savedText=(el.value||'').trim();finalText='';try{rec.start();}catch(e){showToast('Error: '+e.message,'error',4000);}});
  });
  rec.onstart=()=>{listening=true;btn.className='listening';btn.innerHTML='⏹';showToast('Listening...','live');};
  rec.onresult=(e)=>{
    let interim='';finalText='';
    for(let i=e.resultIndex;i<e.results.length;i++){const t=e.results[i][0].transcript;if(e.results[i].isFinal)finalText+=t;else interim+=t;}
    getChatInput((el)=>writeInput(el,(savedText?savedText+' ':''+(finalText||interim))));
    if(interim)showToast(interim.slice(0,40)+(interim.length>40?'...':''),'live');
  };
  rec.onerror=(e)=>{
    listening=false;btn.className='';btn.innerHTML='🎤';
    const msgs={'not-allowed':'Allow mic in browser','no-speech':'No speech detected','audio-capture':'No microphone found','network':'Network error'};
    showToast(msgs[e.error]||'Error: '+e.error,'error',4000);
  };
  rec.onend=()=>{
    listening=false;btn.className='';btn.innerHTML='🎤';
    if(finalText.trim()){getChatInput((el)=>{writeInput(el,(savedText?savedText+' ':'')+finalText.trim());showToast('Done! Press Enter','ok',3000);});}
  };
})();
</script>""", height=0, scrolling=False)


# ─────────────────────────────────────────────────────────────────────────────
# Image helpers
# ─────────────────────────────────────────────────────────────────────────────

def _file_to_base64(uploaded_file) -> str:
    raw  = uploaded_file.getvalue()
    b64  = base64.b64encode(raw).decode()
    mime = uploaded_file.type or "image/png"
    return f"data:{mime};base64,{b64}"


def _render_image(img_data: str):
    """Render a base64 data-URI image safely."""
    try:
        raw_b64   = img_data.split(",", 1)[1] if "," in img_data else img_data
        raw_bytes = base64.b64decode(raw_b64)
        st.image(raw_bytes, caption="📸 Screenshot", use_container_width=True)
    except Exception:
        st.caption("📸 [Image — could not render]")


# ─────────────────────────────────────────────────────────────────────────────
# Main render
# ─────────────────────────────────────────────────────────────────────────────

def render_chat():
    if not st.session_state.user_identified:
        st.info("👈 Enter your name in the sidebar to begin.")
        st.stop()

    username = st.session_state.username

    # ── Bootstrap session state ───────────────────────────────────────────────
    for key, default in [
        ("messages",        []),
        ("chat_history",    []),
        ("session_emotion", None),
        ("session_topic",   None),
        ("pending_images",  []),
    ]:
        if key not in st.session_state:
            st.session_state[key] = default

    # ── Load current chat ─────────────────────────────────────────────────────
    if not st.session_state.get("current_chat_id"):
        from config import ALWAYS_NEW_CHAT_ON_LOGIN
        from memory.user_memory import create_new_chat

        if ALWAYS_NEW_CHAT_ON_LOGIN:
            new_id = create_new_chat(username)
            st.session_state.current_chat_id = new_id
            st.session_state.messages        = []
            st.session_state.chat_history    = []
        else:
            current_chat = get_current_chat(username)
            chat_id      = current_chat.get("id")
            saved_msgs   = current_chat.get("messages", [])
            st.session_state.current_chat_id = chat_id
            st.session_state.messages        = saved_msgs
            st.session_state.chat_history    = rebuild_langchain_history(saved_msgs)

        st.session_state.pending_images = []

    # ── Chat title ────────────────────────────────────────────────────────────
    current_chat = get_user_chat_by_id(username, st.session_state.current_chat_id)
    st.markdown(f"### {current_chat.get('title', '💬 New Conversation')}")
    st.divider()

    # ── Render saved messages ─────────────────────────────────────────────────
    for msg in st.session_state.messages:
        avatar = "🙋" if msg["role"] == "user" else "🌿"
        with st.chat_message(msg["role"], avatar=avatar):
            st.markdown(msg["content"])
            for img in msg.get("images", []):
                _render_image(img)

    # ── Image uploader ────────────────────────────────────────────────────────
    # NOTE: Streamlit's components.html iframe always returns None to Python —
    # clipboard paste cannot pass binary data back. st.file_uploader is the
    # only reliable bridge. Take screenshot → save → upload here.
    upload_key = f"img_up_{len(st.session_state.pending_images)}"
    uploaded = st.file_uploader(
        "📎 Attach image / screenshot",
        type=["png", "jpg", "jpeg", "webp", "gif"],
        accept_multiple_files=True,
        key=upload_key,
    )
    if uploaded:
        for f in uploaded:
            uri = _file_to_base64(f)
            if uri not in st.session_state.pending_images:
                st.session_state.pending_images.append(uri)
                st.toast(f"📸 {f.name} attached", icon="✅")

    # ── Preview pending images ────────────────────────────────────────────────
    if st.session_state.pending_images:
        st.markdown("**📸 Attached — will send with your next message:**")
        cols     = st.columns(min(len(st.session_state.pending_images), 4))
        to_remove = []
        for i, img in enumerate(st.session_state.pending_images):
            with cols[i % 4]:
                _render_image(img)
                if st.button("✕ Remove", key=f"rm_{i}"):
                    to_remove.append(i)
        if to_remove:
            st.session_state.pending_images = [
                img for j, img in enumerate(st.session_state.pending_images)
                if j not in to_remove
            ]
            st.rerun()

    # ── Mic ───────────────────────────────────────────────────────────────────
    _inject_mic_ui()

    # ── Chat input ────────────────────────────────────────────────────────────
    hint   = "Message Clara… (📎 image attached)" if st.session_state.pending_images else "Message Clara…"
    prompt = st.chat_input(hint)

    if prompt:
        images_to_send              = st.session_state.pending_images.copy()
        st.session_state.pending_images = []

        # 1️⃣ Show user bubble immediately — no rerun, no flicker
        with st.chat_message("user", avatar="🙋"):
            st.markdown(prompt)
            for img in images_to_send:
                _render_image(img)

        # Persist user turn
        st.session_state.messages.append({"role": "user", "content": prompt, "images": images_to_send})
        add_message_to_chat(username, st.session_state.current_chat_id, "user", prompt, images_to_send)
        st.session_state.chat_history.append(HumanMessage(content=prompt))
        st.session_state.chat_history = st.session_state.chat_history[-30:]

        # 2️⃣ Stream response — images forwarded to vision model if present
        full_response = _stream_assistant_response(username, prompt, images_to_send)

        # Persist assistant turn
        st.session_state.messages.append({"role": "assistant", "content": full_response, "images": []})
        st.session_state.chat_history.append(AIMessage(content=full_response))
        add_message_to_chat(username, st.session_state.current_chat_id, "assistant", full_response)

        # 3️⃣ Memory update
        _update_memory_and_metadata(username, prompt, full_response)

        # 4️⃣ Single rerun — resets input box + refreshes sidebar title
        st.rerun()


# ─────────────────────────────────────────────────────────────────────────────
# Streaming
# ─────────────────────────────────────────────────────────────────────────────

def _stream_assistant_response(username: str, prompt: str, images: list) -> str:
    doc_mode     = st.session_state.get("doc_mode", False)
    retriever    = st.session_state.get("retriever")
    chat_history = st.session_state.get("chat_history", [])

    with st.chat_message("assistant", avatar="🌿"):
        placeholder   = st.empty()
        full_response = ""

        for chunk in stream_response(
            prompt, username, doc_mode, retriever, chat_history, images=images
        ):
            if chunk:
                full_response += chunk
                placeholder.markdown(full_response + "▌")

        placeholder.markdown(full_response)

    return full_response


# ─────────────────────────────────────────────────────────────────────────────
# Memory
# ─────────────────────────────────────────────────────────────────────────────

def _update_memory_and_metadata(username: str, user_msg: str, ai_msg: str) -> None:
    user_mem = get_user_mem(username)

    emotion = detect_emotion(user_msg)
    if emotion:
        st.session_state.session_emotion = emotion

    topic = detect_topic(user_msg)
    if topic:
        st.session_state.session_topic = topic

    facts = detect_key_facts(user_msg)
    if facts:
        existing = user_mem.get("key_facts", [])
        for f in facts:
            if f not in existing:
                existing.append(f)
        update_user_mem(username, {"key_facts": existing[-20:]})

    update_chat_metadata(
        username,
        st.session_state.current_chat_id,
        st.session_state.session_emotion,
        st.session_state.session_topic,
        user_msg[:150],
    )