"""
Streamlit UI for Property Search Chatbot - STREAMING VERSION
Real-time response streaming for better user experience
"""
import streamlit as st
import pandas as pd
import time
import uuid
import os
from datetime import datetime
from utils.enhanced_chatbot import EnhancedRAGChatbot
from utils.audit_logger import AuditLogger
from utils.logger import get_logger

logger = get_logger()

# Page config
st.set_page_config(
    page_title="Property Search Chatbot",
    page_icon="🏠",
    layout="centered",
    initial_sidebar_state="collapsed"
)

# Adaptive CSS - works with light, dark, and system themes
st.markdown("""
<style>
    /* ========================================
       LIGHT MODE (Default)
       ======================================== */
    
    /* Main area */
    .main {
        background-color: var(--background-color, #f5f5f5);
        color: var(--text-color, #212529);
    }
    
    /* Sidebar - adapts to Streamlit's theme */
    [data-testid="stSidebar"] {
        border-right: 1px solid var(--border-color, rgba(0,0,0,0.1));
    }
    
    /* Chat messages */
    .user-msg {
        background: #007bff;
        color: #ffffff;
        padding: 10px 15px;
        border-radius: 15px;
        margin: 10px 0;
        text-align: right;
        margin-left: 20%;
    }
    
    .bot-msg {
        background: var(--secondary-background-color, #ffffff);
        color: var(--text-color, #212529);
        padding: 10px 15px;
        border-radius: 15px;
        margin: 10px 0;
        margin-right: 20%;
        border: 1px solid var(--border-color, #dee2e6);
    }
    
    /* Status message */
    .status-msg {
        background: rgba(255, 193, 7, 0.2);
        color: var(--text-color, #856404);
        padding: 8px 12px;
        border-radius: 8px;
        margin: 8px 0;
        font-size: 13px;
        text-align: center;
        border: 1px solid rgba(255, 193, 7, 0.4);
    }
    
    /* Metrics */
    .metrics-simple {
        background: rgba(0, 123, 255, 0.1);
        color: var(--text-color, #004085);
        padding: 10px;
        border-radius: 8px;
        margin: 10px 0;
        text-align: center;
        font-size: 13px;
        font-weight: 500;
        border: 1px solid rgba(0, 123, 255, 0.2);
    }
    
    /* Buttons - use Streamlit's primary color */
    .stButton button {
        border-radius: 6px;
        padding: 8px 16px;
        transition: all 0.3s ease;
    }
    
    /* Text inputs - adapt to theme */
    .stTextInput input, .stTextArea textarea {
        border-radius: 6px;
        transition: border-color 0.3s ease;
    }
    
    /* ========================================
       DARK MODE (via prefers-color-scheme)
       ======================================== */
    
    @media (prefers-color-scheme: dark) {
        .main {
            background-color: #0e1117;
            color: #fafafa;
        }
        
        .bot-msg {
            background: #262730;
            color: #fafafa;
            border: 1px solid #3d3d3d;
        }
        
        .status-msg {
            background: rgba(255, 193, 7, 0.15);
            color: #ffc107;
            border: 1px solid rgba(255, 193, 7, 0.3);
        }
        
        .metrics-simple {
            background: rgba(0, 123, 255, 0.15);
            color: #4dabf7;
            border: 1px solid rgba(0, 123, 255, 0.3);
        }
    }
    
    /* ========================================
       STREAMLIT DARK THEME OVERRIDE
       ======================================== */
    
    [data-theme="dark"] .main,
    .stApp[data-theme="dark"] .main {
        background-color: #0e1117;
        color: #fafafa;
    }
    
    [data-theme="dark"] .bot-msg,
    .stApp[data-theme="dark"] .bot-msg {
        background: #262730;
        color: #fafafa;
        border: 1px solid #3d3d3d;
    }
    
    [data-theme="dark"] .status-msg,
    .stApp[data-theme="dark"] .status-msg {
        background: rgba(255, 193, 7, 0.15);
        color: #ffc107;
        border: 1px solid rgba(255, 193, 7, 0.3);
    }
    
    [data-theme="dark"] .metrics-simple,
    .stApp[data-theme="dark"] .metrics-simple {
        background: rgba(0, 123, 255, 0.15);
        color: #4dabf7;
        border: 1px solid rgba(0, 123, 255, 0.3);
    }
    
    /* ========================================
       UNIVERSAL STYLING (works in all modes)
       ======================================== */
    
    /* Smooth transitions */
    .main, .bot-msg, .status-msg, .metrics-simple {
        transition: background-color 0.3s ease, color 0.3s ease, border-color 0.3s ease;
    }
    
    /* Expander styling */
    .streamlit-expanderHeader {
        border-radius: 8px;
        font-weight: 500;
    }
    
    /* Code blocks */
    .stCodeBlock {
        border-radius: 6px;
    }
    
    /* Info boxes */
    .stAlert {
        border-radius: 8px;
        border-left: 4px solid #0066cc;
    }
    
    /* Ensure good contrast for all interactive elements */
    button, input, textarea, select {
        transition: all 0.3s ease;
    }
    
    /* Focus states for accessibility */
    button:focus, input:focus, textarea:focus {
        outline: 2px solid #007bff;
        outline-offset: 2px;
    }
    
    /* Hover effects */
    .stButton button:hover {
        transform: translateY(-1px);
        box-shadow: 0 2px 8px rgba(0,0,0,0.15);
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'chatbot' not in st.session_state:
    st.session_state.chatbot = None
if 'audit_logger' not in st.session_state:
    st.session_state.audit_logger = None
if 'session_id' not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())
if 'messages' not in st.session_state:
    st.session_state.messages = []
if 'current_query' not in st.session_state:
    st.session_state.current_query = ""
if 'show_technical_details' not in st.session_state:
    st.session_state.show_technical_details = False
if 'feedback_given' not in st.session_state:
    st.session_state.feedback_given = {}

# Cache chatbot initialization
@st.cache_resource
def get_chatbot():
    return EnhancedRAGChatbot()

# Cache audit logger initialization
@st.cache_resource
def get_audit_logger():
    # Use same database pool as the chatbot
    from utils.database import DBConnectionPool
    db_pool = DBConnectionPool()
    return AuditLogger(db_pool)

# Header
st.title("🏠 Singapore Property Search")
st.caption("AI-powered property search with real-time market data")

# Display chat history
for message in st.session_state.messages:
    if message["role"] == "user":
        st.markdown(f'<div class="user-msg">{message["content"]}</div>', unsafe_allow_html=True)
    else:
        with st.chat_message("assistant"):
            st.markdown(message["content"])
            
            # Show metadata if available
            if "metadata" in message and message["metadata"]:
                metadata = message["metadata"]
                
                # Show metrics in single line
                if metadata.get('projects_found', 0) > 0:
                    metrics_parts = [f"📊 {metadata['projects_found']} projects"]
                    
                    if 'data_summary' in metadata:
                        summary = metadata['data_summary']
                        metrics_parts.append(f"{summary.get('total_transactions', 0)} transactions")
                        metrics_parts.append(f"{summary.get('total_listings', 0)} listings")
                    
                    if 'timing' in metadata:
                        timing = metadata['timing']
                        retrieval_time = timing.get('search_time', 0)
                        first_token_time = timing.get('first_token_time', 0)
                        total_time = timing.get('total_time', 0)
                        metrics_parts.append(f"⏱️ {total_time:.1f}s (retrieval: {retrieval_time:.1f}s, first token: {first_token_time:.1f}s)")
                    
                    metrics_text = " | ".join(metrics_parts)
                    st.markdown(f'<div class="metrics-simple">{metrics_text}</div>', unsafe_allow_html=True)
                
                # Show debug info if enabled
                if st.session_state.show_technical_details and 'query_debug' in metadata:
                    with st.expander("🔍 Technical Details", expanded=False):
                        st.subheader("Query Execution Steps")
                        for step in metadata['query_debug']:
                            st.markdown(f"**{step.get('name', 'Step')}**")
                            st.caption(f"Description: {step.get('description', 'N/A')}")
                            col1, col2, col3 = st.columns(3)
                            with col1:
                                st.metric("⏱️ Time", f"{step.get('time', 0):.3f}s")
                            with col2:
                                st.metric("📊 Results", step.get('results', 0))
                            with col3:
                                st.metric("🔧 Type", step.get('query_type', 'N/A'))
                            if step.get('note'):
                                st.info(step['note'])
                            st.divider()
            
            # Feedback buttons
            query_id = message.get("query_id")
            if query_id:
                feedback_key = f"feedback_{query_id}"
                
                # Check if feedback already given
                if query_id not in st.session_state.feedback_given:
                    col1, col2, col3 = st.columns([1, 1, 8])
                    
                    with col1:
                        if st.button("👍", key=f"thumbs_up_{query_id}", help="Good response"):
                            st.session_state.feedback_given[query_id] = {"type": "positive", "timestamp": datetime.now()}
                            if st.session_state.audit_logger:
                                st.session_state.audit_logger.log_feedback(query_id, "positive")
                            st.rerun()
                    
                    with col2:
                        if st.button("👎", key=f"thumbs_down_{query_id}", help="Bad response"):
                            st.session_state.feedback_given[query_id] = {"type": "negative", "timestamp": datetime.now()}
                            if st.session_state.audit_logger:
                                st.session_state.audit_logger.log_feedback(query_id, "negative")
                            st.rerun()
                    
                    # Add comment expander (no pencil icon to avoid JS error)
                    with st.expander("💬 Add detailed feedback (optional)", expanded=False):
                        with st.form(key=f"comment_form_{query_id}", clear_on_submit=True, enter_to_submit=True):
                            comment = st.text_area(
                                "Your feedback:",
                                key=f"comment_text_{query_id}",
                                placeholder="Tell us what could be improved...",
                                height=100,
                                help="Press Ctrl+Enter to submit or click the button below"
                            )
                            col_a, col_b = st.columns([1, 3])
                            with col_a:
                                submitted = st.form_submit_button("Submit Feedback", use_container_width=True)
                            if submitted and comment:
                                if st.session_state.audit_logger:
                                    st.session_state.audit_logger.log_feedback(query_id, "neutral", comment)
                                    st.session_state.feedback_given[query_id] = {"type": "comment", "timestamp": datetime.now()}
                                    st.rerun()
                
                # Show feedback status with undo option
                elif query_id in st.session_state.feedback_given:
                    feedback_data = st.session_state.feedback_given[query_id]
                    feedback_type = feedback_data.get("type") if isinstance(feedback_data, dict) else feedback_data
                    feedback_time = feedback_data.get("timestamp") if isinstance(feedback_data, dict) else None
                    
                    # Allow undo within 30 seconds
                    can_undo = False
                    if feedback_time:
                        time_elapsed = (datetime.now() - feedback_time).total_seconds()
                        can_undo = time_elapsed < 30
                    
                    col1, col2 = st.columns([3, 1])
                    with col1:
                        if feedback_type == "positive":
                            st.caption("✅ Thank you for your positive feedback!")
                        elif feedback_type == "negative":
                            st.caption("📝 Thank you for your feedback!")
                        elif feedback_type == "comment":
                            st.caption("✅ Detailed feedback submitted!")
                    
                    with col2:
                        if can_undo:
                            if st.button("↩️ Undo", key=f"undo_{query_id}", help="Remove feedback"):
                                del st.session_state.feedback_given[query_id]
                                st.rerun()
                    
                    # Allow adding comment to thumbs up/down
                    if feedback_type in ["positive", "negative"] and not can_undo:
                        with st.expander("💬 Add a comment to your feedback", expanded=False):
                            with st.form(key=f"add_comment_{query_id}", clear_on_submit=True):
                                additional_comment = st.text_area(
                                    "Additional details:",
                                    key=f"add_comment_text_{query_id}",
                                    placeholder="What specifically was good/bad?",
                                    height=80
                                )
                                if st.form_submit_button("Add Comment"):
                                    if st.session_state.audit_logger and additional_comment:
                                        st.session_state.audit_logger.log_feedback(query_id, feedback_type, additional_comment)
                                        st.success("Comment added!")
                                        st.rerun()

# Chat input
query = st.chat_input("Ask about properties, prices, or market trends...")

# Handle button clicks
if st.session_state.current_query:
    query = st.session_state.current_query
    st.session_state.current_query = ""

if query:
    # Generate unique query ID
    query_id = str(uuid.uuid4())
    
    # Add user message
    st.session_state.messages.append({"role": "user", "content": query})
    
    # Display user message
    st.markdown(f'<div class="user-msg">{query}</div>', unsafe_allow_html=True)
    
    # Get chatbot and audit logger
    if st.session_state.chatbot is None:
        st.session_state.chatbot = get_chatbot()
    if st.session_state.audit_logger is None:
        st.session_state.audit_logger = get_audit_logger()
    
    # Show status
    with st.chat_message("assistant"):
        status_placeholder = st.empty()
        status_placeholder.markdown('<div class="status-msg">🔍 Searching properties...</div>', unsafe_allow_html=True)
        
        response_placeholder = st.empty()
        full_response = ""
        metadata = None
        error_message = None
        status = "success"
        
        # Stream response
        try:
            for chunk in st.session_state.chatbot.chat_stream(query):
                if isinstance(chunk, tuple):
                    text, meta = chunk
                    full_response += text
                    response_placeholder.markdown(full_response + "▌")
                    metadata = meta
                else:
                    full_response += chunk
                    response_placeholder.markdown(full_response + "▌")
            
            # Final response without cursor
            response_placeholder.markdown(full_response)
            
        except Exception as e:
            logger.error(f"Query processing error: {e}")
            response_placeholder.error(f"Error: {str(e)}")
            full_response = f"Sorry, I encountered an error: {str(e)}"
            error_message = str(e)
            status = "error"
        
        # Clear status
        status_placeholder.empty()
        
        # Show metrics in single line with timing breakdown
        if metadata and metadata.get('projects_found', 0) > 0:
            metrics_parts = [f"📊 {metadata['projects_found']} projects"]
            
            if 'data_summary' in metadata:
                summary = metadata['data_summary']
                metrics_parts.append(f"{summary.get('total_transactions', 0)} transactions")
                metrics_parts.append(f"{summary.get('total_listings', 0)} listings")
            
            if 'timing' in metadata:
                timing = metadata['timing']
                retrieval_time = timing.get('search_time', 0)
                first_token_time = timing.get('first_token_time', 0)
                total_time = timing.get('total_time', 0)
                metrics_parts.append(f"⏱️ {total_time:.1f}s (retrieval: {retrieval_time:.1f}s, first token: {first_token_time:.1f}s)")
            
            metrics_text = " | ".join(metrics_parts)
            st.markdown(f'<div class="metrics-simple">{metrics_text}</div>', unsafe_allow_html=True)
        
        # Show debug info if enabled
        if st.session_state.show_technical_details and metadata and 'query_debug' in metadata:
            with st.expander("🔍 Technical Details", expanded=False):
                st.subheader("Query Execution Steps")
                for step in metadata['query_debug']:
                    st.markdown(f"**{step.get('name', 'Step')}**")
                    st.caption(f"Description: {step.get('description', 'N/A')}")
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("⏱️ Time", f"{step.get('time', 0):.3f}s")
                    with col2:
                        st.metric("📊 Results", step.get('results', 0))
                    with col3:
                        st.metric("🔧 Type", step.get('query_type', 'N/A'))
                    if step.get('note'):
                        st.info(step['note'])
                    st.divider()
    
    # Log to audit system
    if st.session_state.audit_logger and metadata:
        try:
            st.session_state.audit_logger.log_query(
                query_id=query_id,
                session_id=st.session_state.session_id,
                user_query=query,
                assistant_response=full_response,
                metadata=metadata or {},
                status=status,
                error_message=error_message
            )
            logger.info(f"Logged query {query_id} to audit system")
        except Exception as e:
            logger.error(f"Failed to log to audit system: {e}")
    
    # Add assistant message with query_id for feedback
    st.session_state.messages.append({
        "role": "assistant",
        "content": full_response,
        "metadata": metadata,
        "query_id": query_id
    })
    
    st.rerun()

# Quick Start Guide - Always visible
st.markdown("### 💡 Quick Start Guide")
st.markdown(
    "**What I can do:**  \n"
    "• Specific properties • Compare locations • Search by area • Check prices • Find listings • Handle follow-ups\n\n"
    "**Tip:** For independent questions, clear conversation in sidebar to refresh context"
)

# Compact example buttons
col1, col2, col3 = st.columns(3)
with col1:
    if st.button("🏠 HDBs Yishun", use_container_width=True, key="ex1"):
        st.session_state.current_query = "hdbs in yishun"
        st.rerun()
    if st.button("🔄 Compare Boon Lay vs Dover", use_container_width=True, key="ex2"):
        st.session_state.current_query = "compare hdbs in boonlay and dover"
        st.rerun()
with col2:
    if st.button("🏢 Units in Penrith", use_container_width=True, key="ex3"):
        st.session_state.current_query = "how many units in penrith"
        st.rerun()
    if st.button("📋 BLK 845 Listings", use_container_width=True, key="ex4"):
        st.session_state.current_query = "listings in blk 845 jurong west st 81"
        st.rerun()
with col3:
    if st.button("⚖️ Pinnacle Comparison", use_container_width=True, key="ex5"):
        st.session_state.current_query = "compare pinnacle duxton and pinnacle 16"
        st.rerun()
    if st.button("💰 Normanton #08-08", use_container_width=True, key="ex6"):
        st.session_state.current_query = "What is the latest transacted price for Normanton Park #08-08?"
        st.rerun()

st.divider()

# Sidebar
with st.sidebar:
    st.header("⚙️ Settings")
    
    # Search parameters with help text
    st.markdown("#### 🔧 Search Parameters")
    
    top_k = st.slider(
        "Number of projects",
        min_value=1,
        max_value=10,
        value=5,
        help="**How many projects to retrieve from the database.**\n\n"
             "• **Lower (1-3)**: Faster, more focused results\n"
             "• **Medium (4-6)**: Balanced - recommended for most queries\n"
             "• **Higher (7-10)**: Comprehensive search, slower response\n\n"
             "💡 **Tip**: Start with 5, increase if you need more options"
    )
    
    threshold = st.slider(
        "Similarity threshold",
        min_value=0.0,
        max_value=1.0,
        value=0.3,
        step=0.05,
        help="**Minimum similarity score for matching projects.**\n\n"
             "• **0.0-0.2**: Very loose matching (may include irrelevant results)\n"
             "• **0.3-0.4**: Balanced - good for most searches (recommended)\n"
             "• **0.5-0.7**: Strict matching - only very similar projects\n"
             "• **0.8-1.0**: Exact matching - very few results\n\n"
             "💡 **Tip**: Use 0.3 for general searches, increase to 0.5+ for precise matches"
    )
    
    st.divider()
    
    # Debug mode
    st.markdown("#### 🔍 Debug Mode")
    show_technical = st.checkbox(
        "Enable Debug Mode", 
        value=st.session_state.get('show_technical_details', False),  # Default OFF
        key='show_technical_details',
        help="Display detailed execution steps including:\n"
             "• Vector similarity search SQL\n"
             "• Transaction fetch queries\n"
             "• Listing retrieval queries\n"
             "• Execution time for each step\n"
             "• Result counts and parameters"
    )
    
    if st.session_state.show_technical_details:
        st.caption("✓ Debug mode active - SQL queries will be displayed below responses")
    
    st.divider()
    
    # Clear conversation
    if st.button("🗑️ Clear Conversation", use_container_width=True):
        st.session_state.messages = []
        if st.session_state.chatbot:
            st.session_state.chatbot.clear_conversation()
        st.rerun()
    
    st.divider()
    
    # About
    st.markdown("### About")
    st.caption(
        "This chatbot uses AI to search Singapore property data, "
        "including transactions, listings, and market trends."
    )
    
    st.caption("**Data Sources:**")
    st.caption("• Transaction records")
    st.caption("• Active listings")
    st.caption("• Property metadata")
    st.caption("• Market analytics")

