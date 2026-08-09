"""
app_streamlit.py — JANU AI Assistant (WhatsApp / ChatGPT Style Web UI)
Built with Streamlit, custom CSS WhatsApp/ChatGPT dark themes, document uploader,
quick prompt chips, and full integration with JANU AI RAG, Excel Q&A, and Secret Code systems.
"""

import sys
import os
import time
import pandas as pd
import streamlit as st

# Bootstrap path
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

# JANU AI Module Imports
from intent_detector import IntentDetector, Intent
from response_generator import ResponseGenerator
from actions.excel_search import ExcelSearch
from actions.rag_engine import RAGEngine
from actions.personal_data import store_personal, get_personal, parse_personal_store, parse_personal_recall
from actions.admin_ops import verify_admin_code, open_database_excel, load_admin_config
from actions.task_manager import add_task, list_tasks, delete_task
from actions.reminder import add_reminder
from actions.ai_handler import ask_ai
from actions.web_search import web_search, format_search_result
from actions.system_ops import open_app, find_file
from actions.memory import store_memory, recall_memory, update_memory, parse_store, parse_update, parse_recall


# ------------------------------------------------------------------ #
#  Page Configuration & Custom WhatsApp/ChatGPT Styling              #
# ------------------------------------------------------------------ #

st.set_page_config(
    page_title="JANU AI Assistant",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for WhatsApp / ChatGPT Dark Theme
st.markdown("""
<style>
    /* Dark Background System */
    .stApp {
        background-color: #0E1117;
        color: #E3E3E3;
        font-family: 'Segoe UI', sans-serif;
    }

    /* Sidebar Styling */
    section[data-testid="stSidebar"] {
        background-color: #161922 !important;
        border-right: 1px solid #262934;
    }

    /* Custom Header Banner */
    .janu-header {
        background: linear-gradient(135deg, #1A1C23 0%, #0E1117 100%);
        padding: 20px;
        border-radius: 14px;
        border: 1px solid #262934;
        margin-bottom: 20px;
        display: flex;
        align-items: center;
        gap: 15px;
    }
    
    .janu-title {
        color: #FFFFFF;
        font-size: 24px;
        font-weight: 700;
        margin: 0;
    }
    
    .janu-subtitle {
        color: #00E5FF;
        font-size: 13px;
        margin: 0;
    }

    /* WhatsApp & ChatGPT Message Bubbles */
    .chat-bubble-user {
        background-color: #056162; /* WhatsApp Dark Teal */
        color: #FFFFFF;
        padding: 12px 18px;
        border-radius: 18px 18px 2px 18px;
        max-width: 80%;
        margin-left: auto;
        margin-bottom: 12px;
        box-shadow: 0 2px 5px rgba(0,0,0,0.3);
        word-wrap: break-word;
    }

    .chat-bubble-janu {
        background-color: #1E232A; /* ChatGPT Card Surface */
        color: #E3E3E3;
        padding: 14px 20px;
        border-radius: 18px 18px 18px 2px;
        max-width: 85%;
        margin-right: auto;
        margin-bottom: 14px;
        border: 1px solid #2B303C;
        box-shadow: 0 2px 5px rgba(0,0,0,0.3);
        word-wrap: break-word;
    }

    .sender-tag {
        font-size: 11px;
        font-weight: bold;
        color: #4285F4;
        margin-bottom: 4px;
    }

    /* Hide default Streamlit elements */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
</style>
""", unsafe_allow_html=True)


# ------------------------------------------------------------------ #
#  State & Engine Initialization (Singleton Caching)                 #
# ------------------------------------------------------------------ #

@st.cache_resource
def get_engine_components():
    """Load JANU AI engines once and cache in RAM."""
    intent_detector = IntentDetector()
    formatter = ResponseGenerator()
    excel_search = ExcelSearch()
    rag_engine = RAGEngine()
    return intent_detector, formatter, excel_search, rag_engine


intent_detector, formatter, excel_search, rag_engine = get_engine_components()

# Session state initialization
if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "assistant",
            "content": "✨ **Welcome to JANU AI!**\nநான் JANU 🤖 உங்கள் தமிழ் AI Assistant. எதைப்பற்றி அறிய விரும்புகிறீர்கள்?"
        }
    ]

if "awaiting_admin_code" not in st.session_state:
    st.session_state.awaiting_admin_code = False

if "awaiting_personal_code" not in st.session_state:
    st.session_state.awaiting_personal_code = False

if "pending_personal_key" not in st.session_state:
    st.session_state.pending_personal_key = None

if "pending_personal_val" not in st.session_state:
    st.session_state.pending_personal_val = None


# ------------------------------------------------------------------ #
#  Core Processing Pipeline                                          #
# ------------------------------------------------------------------ #

def process_query(user_text: str) -> str:
    """Executes full JANU AI query pipeline and returns formatted response."""
    text = user_text.strip()
    if not text:
        return ""

    # 1. Admin Confirmation Code check (DBSQ opening)
    if st.session_state.awaiting_admin_code:
        st.session_state.awaiting_admin_code = False
        if verify_admin_code(text):
            open_database_sqlite()
            return "Opening SQLite database file, Boss! 📁"
        else:
            return "Invalid confirmation code, Boss! Access denied. ❌"

    # 2. Personal Data Recall Confirmation Code check
    if st.session_state.awaiting_personal_code:
        st.session_state.awaiting_personal_code = False
        key = st.session_state.pending_personal_key
        val = st.session_state.pending_personal_val
        st.session_state.pending_personal_key = None
        st.session_state.pending_personal_val = None

        if verify_admin_code(text):
            return f"Boss itha unga {key} : {val}"
        else:
            return "Invalid confirmation code, Boss! Access denied. ❌"

    # 3. Personal Data Store Command Check
    p_store = parse_personal_store(text)
    if p_store:
        key, val = p_store
        return store_personal(key, val)

    # 4. Personal Data Recall Command Check
    p_recall_key = parse_personal_recall(text)
    if p_recall_key:
        found_key, found_val = get_personal(p_recall_key)
        if found_key and found_val:
            st.session_state.awaiting_personal_code = True
            st.session_state.pending_personal_key = found_key
            st.session_state.pending_personal_val = found_val
            cfg = load_admin_config()
            return cfg.get("confirmation_prompt", "Boss confirmation code")
        elif "password" in text.lower() or "dob" in text.lower() or "personal" in text.lower():
            return f"Boss, '{p_recall_key}' உங்கள் personal file-ல் இல்லை! 😔"

    # 5. Intent Detection
    result = intent_detector.detect(text)
    intent = result.intent
    entities = result.extracted

    # Admin Command
    if intent in (Intent.ADMIN_OPEN_DBSQ, Intent.ADMIN_OPEN_DBE):
        st.session_state.awaiting_admin_code = True
        cfg = load_admin_config()
        return cfg.get("confirmation_prompt", "Boss confirmation code")

    # Shutdown
    if intent == Intent.SHUTDOWN:
        return "👋 Bye Boss! JANU offline-க்குச் செல்கிறது. Have a great day!"

    # 6. Priority Answer Engine Stack
    if intent in (Intent.GREETING, Intent.SELF_INFO, Intent.TIME, Intent.DATE):
        return formatter.format("", intent, entities)

    if intent == Intent.TASK_ADD:
        return add_task(entities.get("task_text", text))

    if intent == Intent.TASK_VIEW:
        return list_tasks()

    if intent == Intent.TASK_DELETE:
        t_id = entities.get("task_id")
        return delete_task(t_id) if t_id else "நீக்க வேண்டிய task number சொல்லுங்கள்!"

    if intent == Intent.REMINDER_ADD:
        delay = entities.get("delay_seconds", 0)
        if delay > 0:
            add_reminder("Reminder time!", delay)
        return formatter.format("", intent, entities)

    if intent == Intent.MEMORY_STORE:
        upd = parse_update(text)
        if upd:
            k, nv = upd
            res = update_memory(k, nv)
            excel_search.reload()
            return res
        ps = parse_store(text)
        if ps:
            k, v = ps
            res = store_memory(k, v)
            excel_search.reload()
            return res
        return "Enna store pannanum nu puriyala boss. 'X ithu yen Y' format-la solunga!"

    if intent == Intent.MEMORY_RECALL:
        k = parse_recall(text)
        if k:
            ans = recall_memory(k)
            if ans:
                return ans

    if intent == Intent.SEARCH:
        res = web_search(text)
        return format_search_result(text, res)

    if intent == Intent.SYSTEM_OPEN:
        return open_app(entities.get("app_name", ""))

    if intent == Intent.FILE_SEARCH:
        return find_file(entities.get("file_name", ""))

    # Excel Q&A Match
    excel_ans = excel_search.search(text)
    if excel_ans:
        return excel_ans

    # Document RAG Match
    if intent == Intent.RAG_QUERY or intent in (Intent.KNOWLEDGE, Intent.AI_QUERY, Intent.UNKNOWN):
        rag_ans = rag_engine.query(text)
        if rag_ans:
            return rag_ans

    # AI Handler (OpenAI Fallback)
    if intent in (Intent.KNOWLEDGE, Intent.AI_QUERY, Intent.UNKNOWN):
        ai_ans = ask_ai(text)
        if ai_ans:
            return ai_ans

    # Web Search Fallback
    if intent in (Intent.KNOWLEDGE, Intent.AI_QUERY, Intent.UNKNOWN):
        web_res = web_search(text)
        if web_res:
            return format_search_result(text, web_res)

    return "மன்னிக்கவும்! எனக்கு பதில் தெரியவில்லை 😔 வேறேதாவது கேளுங்கள்!"


# ------------------------------------------------------------------ #
#  Sidebar Layout & Document Uploader                                #
# ------------------------------------------------------------------ #

with st.sidebar:
    st.markdown("### ✦ JANU AI Assistant")
    st.markdown("🟢 **Status:** `Online`")
    st.markdown("---")

    # Document Uploader for RAG System
    st.markdown("#### 📄 Document Knowledge Base")
    uploaded_file = st.file_uploader(
        "Upload PDF, TXT, DOCX, XLSX to RAG",
        type=["pdf", "txt", "docx", "xlsx", "csv"]
    )

    if uploaded_file is not None:
        save_dir = os.path.join(BASE_DIR, "knowledge_docs")
        os.makedirs(save_dir, exist_ok=True)
        file_path = os.path.join(save_dir, uploaded_file.name)

        with open(file_path, "wb") as f:
            f.write(uploaded_file.getbuffer())

        rag_engine.reload_documents()
        st.success(f"✅ `{uploaded_file.name}` uploaded & indexed in RAG!")

    st.markdown("---")

    # Quick Prompts
    st.markdown("#### ⚡ Quick Prompts")
    col1, col2 = st.columns(2)

    with col1:
        if st.button("❓ Who is JANU"):
            st.session_state.prompt_trigger = "janu yaaru"

        if st.button("🔒 Personal Secret"):
            st.session_state.prompt_trigger = "janu en gmail password sollu"

    with col2:
        if st.button("📄 RAG Guide"):
            st.session_state.prompt_trigger = "janu guide document"

        if st.button("🔑 Admin DBSQ"):
            st.session_state.prompt_trigger = "janu admin open DBSQ"

    st.markdown("---")
    if st.button("🗑️ Clear Chat History", use_container_width=True):
        st.session_state.messages = [
            {"role": "assistant", "content": "✨ Chat history cleared! நான் JANU 🤖 சொல்லுங்கள்!"}
        ]
        st.rerun()

    # Knowledge Base Stats
    st.markdown("---")
    st.markdown("##### 📊 Knowledge Base Stats")
    st.caption(f"• **SQLite DB Q&A Pairs:** `{len(excel_search._questions)}`")
    st.caption(f"• **RAG Chunks Indexed:** `{len(rag_engine.chunks)}`")


# ------------------------------------------------------------------ #
#  Main Chat Interface                                               #
# ------------------------------------------------------------------ #

# Top Banner
st.markdown("""
<div class="janu-header">
    <div>
        <p class="janu-title">JANU AI ✦ Web Edition</p>
        <p class="janu-subtitle">WhatsApp & ChatGPT Style Voice & Text Assistant</p>
    </div>
</div>
""", unsafe_allow_html=True)

# Render Chat Messages
for msg in st.session_state.messages:
    if msg["role"] == "user":
        st.markdown(f"""
        <div class="chat-bubble-user">
            {msg["content"]}
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown(f"""
        <div class="chat-bubble-janu">
            <div class="sender-tag">JANU ✦</div>
            {msg["content"]}
        </div>
        """, unsafe_allow_html=True)

# Handle Quick Prompt Button Clicks
trigger_text = st.session_state.pop("prompt_trigger", None)

# Handle Chat Input
user_input = st.chat_input("Type a message or command to JANU AI...") or trigger_text

if user_input:
    # Append User Message
    st.session_state.messages.append({"role": "user", "content": user_input})

    # Generate Assistant Response
    with st.spinner("JANU ✦ is thinking..."):
        response = process_query(user_input)

    # Append Assistant Message
    st.session_state.messages.append({"role": "assistant", "content": response})

    # Rerun to update chat view
    st.rerun()
