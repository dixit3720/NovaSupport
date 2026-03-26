"""
app.py
NovaSupportInc. Customer Support Intelligence Hub
Neubrutalist UI — beige & orange palette + Vector DB knowledge graph.
"""

import os
import json
import sqlite3
import streamlit as st
import streamlit.components.v1 as components
from dotenv import load_dotenv

load_dotenv()
from agent import run_agent

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SQLITE_PATH = os.path.join(BASE_DIR, "db", "customer_support.db")
CHROMA_PATH = os.path.join(BASE_DIR, "db", "chroma")

# ─── Page Config ──────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="NovaSupportInc.",
    page_icon="⬛",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Neubrutalist CSS ─────────────────────────────────────────────────────────

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;500;600;700&display=swap');

    html, body, [class*="css"] {
        font-family: 'Space Grotesk', sans-serif;
    }

    /* Background */
    .stApp {
        background-color: #F2EAD3;
    }

    /* Sidebar */
    [data-testid="stSidebar"] {
        background-color: #E8DFC8 !important;
        border-right: 3px solid #1A1A1A;
    }

    /* Hide streamlit branding */
    #MainMenu, footer, header { visibility: hidden; }

    /* Force sidebar always open — hide collapse/expand toggle */
    [data-testid="collapsedControl"] { display: none !important; }
    section[data-testid="stSidebar"] {
        transform: none !important;
        min-width: 288px !important;
        width: 288px !important;
        visibility: visible !important;
        display: block !important;
    }

    /* Tabs */
    .stTabs [data-baseweb="tab-list"] {
        gap: 0;
        border-bottom: 3px solid #1A1A1A;
        background: transparent;
    }
    .stTabs [data-baseweb="tab"] {
        background: #F2EAD3;
        border: 3px solid #1A1A1A;
        border-bottom: none;
        border-radius: 0;
        padding: 10px 24px;
        font-weight: 700;
        font-size: 0.9rem;
        letter-spacing: 0.05em;
        text-transform: uppercase;
        color: #1A1A1A;
        margin-right: -3px;
    }
    .stTabs [aria-selected="true"] {
        background: #FF6B35 !important;
        color: #1A1A1A !important;
    }

    /* Chat input */
    .stChatInput > div {
        border: 3px solid #1A1A1A !important;
        border-radius: 0 !important;
        box-shadow: 4px 4px 0px #1A1A1A;
        background: #FFF8F0 !important;
    }
    .stChatInput textarea {
        background: #FFF8F0 !important;
        color: #1A1A1A !important;
        caret-color: #1A1A1A !important;
    }
    .stChatInput textarea::placeholder {
        color: #888 !important;
    }

    /* Chat messages */
    [data-testid="stChatMessage"] {
        border: 3px solid #1A1A1A;
        border-radius: 0 !important;
        margin-bottom: 14px;
        box-shadow: 4px 4px 0px #1A1A1A;
        background: #FFF8F0 !important;
        color: #1A1A1A !important;
    }
    [data-testid="stChatMessage"] p,
    [data-testid="stChatMessage"] li,
    [data-testid="stChatMessage"] span,
    [data-testid="stChatMessage"] .stMarkdown {
        color: #1A1A1A !important;
    }

    /* Buttons */
    .stButton > button {
        border: 2.5px solid #1A1A1A !important;
        border-radius: 0 !important;
        box-shadow: 3px 3px 0px #1A1A1A;
        background: #FFF8F0 !important;
        color: #1A1A1A !important;
        font-weight: 600;
        font-size: 0.8rem;
        transition: box-shadow 0.1s, transform 0.1s;
    }
    .stButton > button:hover {
        box-shadow: 1px 1px 0px #1A1A1A !important;
        transform: translate(2px, 2px);
        background: #FFD166 !important;
    }
    .stButton > button:active {
        box-shadow: 0px 0px 0px #1A1A1A !important;
        transform: translate(3px, 3px);
    }

    /* Spinner */
    .stSpinner { color: #FF6B35 !important; }

    /* Divider */
    hr { border-color: #1A1A1A; border-width: 2px; }

    /* Stat cards */
    .nb-card {
        background: #FFF8F0;
        border: 3px solid #1A1A1A;
        box-shadow: 5px 5px 0px #1A1A1A;
        padding: 16px 18px;
        margin-bottom: 14px;
    }
    .nb-card-orange {
        background: #FF6B35;
        border: 3px solid #1A1A1A;
        box-shadow: 5px 5px 0px #1A1A1A;
        padding: 16px 18px;
        margin-bottom: 14px;
    }
    .nb-stat-number {
        font-size: 2rem;
        font-weight: 700;
        color: #1A1A1A;
        line-height: 1;
    }
    .nb-stat-label {
        font-size: 0.75rem;
        font-weight: 600;
        color: #1A1A1A;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        margin-top: 4px;
        opacity: 0.7;
    }

    /* Badges */
    .badge-sql {
        display: inline-block;
        background: #FFD166;
        color: #1A1A1A;
        border: 2px solid #1A1A1A;
        padding: 2px 10px;
        font-size: 0.72rem;
        font-weight: 700;
        letter-spacing: 0.05em;
        text-transform: uppercase;
        box-shadow: 2px 2px 0px #1A1A1A;
    }
    .badge-rag {
        display: inline-block;
        background: #A8E6CF;
        color: #1A1A1A;
        border: 2px solid #1A1A1A;
        padding: 2px 10px;
        font-size: 0.72rem;
        font-weight: 700;
        letter-spacing: 0.05em;
        text-transform: uppercase;
        box-shadow: 2px 2px 0px #1A1A1A;
    }
    .badge-both {
        display: inline-block;
        background: #FF6B35;
        color: #1A1A1A;
        border: 2px solid #1A1A1A;
        padding: 2px 10px;
        font-size: 0.72rem;
        font-weight: 700;
        letter-spacing: 0.05em;
        text-transform: uppercase;
        box-shadow: 2px 2px 0px #1A1A1A;
    }

    /* Section headers */
    .nb-header {
        font-size: 1.6rem;
        font-weight: 700;
        color: #1A1A1A;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        border-bottom: 4px solid #FF6B35;
        padding-bottom: 6px;
        margin-bottom: 20px;
        display: inline-block;
    }
    .nb-sub {
        font-size: 0.85rem;
        color: #555;
        font-weight: 500;
        margin-bottom: 24px;
        margin-top: -14px;
    }

    /* Sidebar title */
    .nb-brand {
        font-size: 1.3rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        background: #FF6B35;
        color: #1A1A1A;
        border: 3px solid #1A1A1A;
        box-shadow: 4px 4px 0px #1A1A1A;
        padding: 10px 14px;
        margin-bottom: 18px;
        display: block;
    }
    .nb-section-label {
        font-size: 0.7rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.1em;
        color: #1A1A1A;
        opacity: 0.6;
        margin-bottom: 8px;
        margin-top: 16px;
    }
</style>
""", unsafe_allow_html=True)

# ─── DB Helpers ───────────────────────────────────────────────────────────────

def check_db_ready():
    return os.path.exists(SQLITE_PATH) and os.path.exists(CHROMA_PATH)


def get_db_stats():
    try:
        conn = sqlite3.connect(SQLITE_PATH)
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM customers")
        total_customers = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM tickets")
        total_tickets = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM tickets WHERE status='open'")
        open_tickets = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM tickets WHERE status='in_progress'")
        in_progress = cur.fetchone()[0]
        conn.close()
        return {
            "customers": total_customers,
            "tickets": total_tickets,
            "open": open_tickets,
            "in_progress": in_progress,
        }
    except Exception:
        return None


def get_chroma_graph_data():
    """Pull all chunks from ChromaDB for the graph visualisation."""
    try:
        import chromadb
        client = chromadb.PersistentClient(path=CHROMA_PATH)
        collection = client.get_collection("policies")
        results = collection.get(include=["documents", "metadatas"])
        return results
    except Exception:
        return None


def build_graph_html(chroma_data, db_stats):
    """Build a vis.js Network graph from ChromaDB chunks + SQL stats."""

    nodes = []
    edges = []

    # ── Central hub ──────────────────────────────────────────────────────────
    nodes.append({
        "id": "hub",
        "label": "Knowledge\nCore",
        "shape": "dot",
        "size": 36,
        "color": {"background": "#FF6B35", "border": "#1A1A1A",
                  "highlight": {"background": "#FFD166", "border": "#1A1A1A"}},
        "font": {"size": 14, "bold": True, "color": "#1A1A1A"},
        "borderWidth": 3,
        "shadow": {"enabled": True, "x": 4, "y": 4, "blur": 0, "color": "#1A1A1A"},
    })

    # ── Vector DB node ────────────────────────────────────────────────────────
    nodes.append({
        "id": "vdb",
        "label": "ChromaDB\nVector Store",
        "shape": "dot",
        "size": 28,
        "color": {"background": "#FFD166", "border": "#1A1A1A",
                  "highlight": {"background": "#FF6B35", "border": "#1A1A1A"}},
        "font": {"size": 12, "bold": True, "color": "#1A1A1A"},
        "borderWidth": 3,
        "shadow": {"enabled": True, "x": 3, "y": 3, "blur": 0, "color": "#1A1A1A"},
    })
    edges.append({"from": "hub", "to": "vdb", "width": 3, "color": {"color": "#1A1A1A"}, "length": 180})

    # ── SQL DB node ────────────────────────────────────────────────────────────
    nodes.append({
        "id": "sqldb",
        "label": "SQLite\nCustomer DB",
        "shape": "dot",
        "size": 28,
        "color": {"background": "#A8E6CF", "border": "#1A1A1A",
                  "highlight": {"background": "#FFD166", "border": "#1A1A1A"}},
        "font": {"size": 12, "bold": True, "color": "#1A1A1A"},
        "borderWidth": 3,
        "shadow": {"enabled": True, "x": 3, "y": 3, "blur": 0, "color": "#1A1A1A"},
    })
    edges.append({"from": "hub", "to": "sqldb", "width": 3, "color": {"color": "#1A1A1A"}, "length": 180})

    # ── Policy document parent nodes ──────────────────────────────────────────
    doc_colors = {
        "refund_policy": {"bg": "#FF6B35", "label": "Refund\nPolicy"},
        "privacy_policy": {"bg": "#FFD166", "label": "Privacy\nPolicy"},
        "support_policy": {"bg": "#A8E6CF", "label": "Support\nPolicy"},
    }

    chunk_color = {"background": "#FFF8F0", "border": "#1A1A1A",
                   "highlight": {"background": "#FFD166", "border": "#1A1A1A"}}

    if chroma_data and chroma_data.get("ids"):
        seen_docs = set()
        for i, doc_id in enumerate(chroma_data["ids"]):
            meta = chroma_data["metadatas"][i] if chroma_data.get("metadatas") else {}
            doc_name = meta.get("policy", meta.get("source", f"doc_{i}"))
            # Normalise
            clean_doc = doc_name.replace(".txt", "").replace(" ", "_").lower()
            # Add parent if not yet added
            if clean_doc not in seen_docs:
                seen_docs.add(clean_doc)
                dc = doc_colors.get(clean_doc, {"bg": "#E8DFC8", "label": clean_doc.replace("_", "\n")})
                nodes.append({
                    "id": f"doc_{clean_doc}",
                    "label": dc["label"],
                    "shape": "dot",
                    "size": 22,
                    "color": {"background": dc["bg"], "border": "#1A1A1A",
                              "highlight": {"background": "#FF6B35", "border": "#1A1A1A"}},
                    "font": {"size": 11, "bold": True, "color": "#1A1A1A"},
                    "borderWidth": 3,
                    "shadow": {"enabled": True, "x": 3, "y": 3, "blur": 0, "color": "#1A1A1A"},
                    "title": f"Policy file: {doc_name}",
                })
                edges.append({
                    "from": "vdb",
                    "to": f"doc_{clean_doc}",
                    "width": 2,
                    "color": {"color": "#1A1A1A"},
                    "dashes": [6, 4],
                    "length": 150,
                })

            # Chunk node
            text = chroma_data["documents"][i] if chroma_data.get("documents") else ""
            preview = text[:60].replace('"', "'") + "..." if len(text) > 60 else text.replace('"', "'")
            nodes.append({
                "id": doc_id,
                "label": f"chunk {i + 1}",
                "shape": "dot",
                "size": 10,
                "color": chunk_color,
                "font": {"size": 9, "color": "#1A1A1A"},
                "borderWidth": 2,
                "title": f"<b>{doc_name}</b><br>{preview}",
            })
            edges.append({
                "from": f"doc_{clean_doc}",
                "to": doc_id,
                "width": 1,
                "color": {"color": "#88837a"},
                "length": 100,
            })

    # ── SQL table nodes ────────────────────────────────────────────────────────
    nodes.append({
        "id": "tbl_customers",
        "label": f"customers\n({db_stats['customers'] if db_stats else '?'} rows)",
        "shape": "dot", "size": 18,
        "color": {"background": "#A8E6CF", "border": "#1A1A1A",
                  "highlight": {"background": "#FFD166", "border": "#1A1A1A"}},
        "font": {"size": 10, "bold": True, "color": "#1A1A1A"},
        "borderWidth": 2,
        "shadow": {"enabled": True, "x": 2, "y": 2, "blur": 0, "color": "#1A1A1A"},
    })
    nodes.append({
        "id": "tbl_tickets",
        "label": f"tickets\n({db_stats['tickets'] if db_stats else '?'} rows)",
        "shape": "dot", "size": 18,
        "color": {"background": "#A8E6CF", "border": "#1A1A1A",
                  "highlight": {"background": "#FFD166", "border": "#1A1A1A"}},
        "font": {"size": 10, "bold": True, "color": "#1A1A1A"},
        "borderWidth": 2,
        "shadow": {"enabled": True, "x": 2, "y": 2, "blur": 0, "color": "#1A1A1A"},
    })
    edges.append({"from": "sqldb", "to": "tbl_customers", "width": 2, "color": {"color": "#1A1A1A"}, "length": 130})
    edges.append({"from": "sqldb", "to": "tbl_tickets",   "width": 2, "color": {"color": "#1A1A1A"}, "length": 130})
    edges.append({"from": "tbl_customers", "to": "tbl_tickets", "width": 1,
                  "color": {"color": "#1A1A1A"}, "dashes": [4, 4], "label": "customer_id",
                  "font": {"size": 8, "color": "#555"}, "length": 100})

    nodes_json = json.dumps(nodes)
    edges_json = json.dumps(edges)

    html = f"""
<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8"/>
<script src="https://unpkg.com/vis-network@9.1.9/dist/vis-network.min.js"></script>
<style>
  * {{ margin:0; padding:0; box-sizing:border-box; }}
  body {{ background:#F2EAD3; font-family:'Space Grotesk',sans-serif; }}
  #graph {{ width:100%; height:560px; border:3px solid #1A1A1A;
            box-shadow:6px 6px 0px #1A1A1A; background:#FFF8F0; }}
  #legend {{
    display:flex; gap:12px; flex-wrap:wrap; padding:12px 4px;
    font-size:0.75rem; font-weight:600; text-transform:uppercase; letter-spacing:0.05em;
  }}
  .leg {{ display:flex; align-items:center; gap:6px; }}
  .dot {{ width:14px; height:14px; border:2px solid #1A1A1A; border-radius:50%; flex-shrink:0; }}
  #tooltip {{
    position:fixed; background:#1A1A1A; color:#FFF8F0;
    padding:6px 10px; font-size:0.75rem; font-weight:500;
    border:2px solid #FF6B35; pointer-events:none; display:none; max-width:280px;
    line-height:1.5;
  }}
</style>
</head>
<body>
<div id="legend">
  <div class="leg"><div class="dot" style="background:#FF6B35"></div> Hub / Refund Policy</div>
  <div class="leg"><div class="dot" style="background:#FFD166"></div> Vector DB / Privacy Policy</div>
  <div class="leg"><div class="dot" style="background:#A8E6CF"></div> SQL DB / Support Policy</div>
  <div class="leg"><div class="dot" style="background:#FFF8F0"></div> Chunk node</div>
</div>
<div id="graph"></div>
<div id="tooltip"></div>
<script>
  const nodes = new vis.DataSet({nodes_json});
  const edges = new vis.DataSet({edges_json});

  const options = {{
    physics: {{
      enabled: true,
      forceAtlas2Based: {{
        gravitationalConstant: -60,
        centralGravity: 0.005,
        springLength: 120,
        springConstant: 0.08,
        damping: 0.4,
        avoidOverlap: 0.8
      }},
      maxVelocity: 80,
      solver: "forceAtlas2Based",
      stabilization: {{ iterations: 180, fit: true }},
    }},
    interaction: {{
      hover: true,
      tooltipDelay: 100,
      navigationButtons: false,
      zoomView: true,
    }},
    nodes: {{
      borderWidth: 2,
      chosen: true,
    }},
    edges: {{
      smooth: {{ type: "continuous", roundness: 0.2 }},
      selectionWidth: 2,
    }},
  }};

  const container = document.getElementById("graph");
  const network = new vis.Network(container, {{ nodes, edges }}, options);

  // Custom tooltip
  const tip = document.getElementById("tooltip");
  network.on("hoverNode", (p) => {{
    const node = nodes.get(p.node);
    if (node && node.title) {{
      tip.innerHTML = node.title;
      tip.style.display = "block";
    }}
  }});
  network.on("blurNode", () => {{ tip.style.display = "none"; }});
  document.addEventListener("mousemove", (e) => {{
    tip.style.left = (e.clientX + 14) + "px";
    tip.style.top  = (e.clientY + 14) + "px";
  }});

  // Freeze on stabilise for a cleaner look
  network.once("stabilizationIterationsDone", () => {{
    network.setOptions({{ physics: {{ enabled: false }} }});
  }});
</script>
</body>
</html>
"""
    return html


# ─── Sidebar ──────────────────────────────────────────────────────────────────

with st.sidebar:
    st.markdown('<span class="nb-brand">⬛ NovaSupportInc.</span>', unsafe_allow_html=True)

    db_ready = check_db_ready()
    stats = get_db_stats() if db_ready else None

    if db_ready:
        st.markdown('<div class="nb-section-label">System Status</div>', unsafe_allow_html=True)
        st.success("All systems go", icon="✅")

        if stats:
            st.markdown(f"""
            <div class="nb-card">
                <div class="nb-stat-number">{stats['customers']}</div>
                <div class="nb-stat-label">Customers</div>
            </div>
            <div class="nb-card">
                <div class="nb-stat-number">{stats['tickets']}</div>
                <div class="nb-stat-label">Total Tickets</div>
            </div>
            <div class="nb-card-orange">
                <div class="nb-stat-number">{stats['open'] + stats['in_progress']}</div>
                <div class="nb-stat-label">Active Tickets</div>
            </div>
            """, unsafe_allow_html=True)
    else:
        st.error("DB not initialised — run `python setup_db.py`", icon="⚠️")

    st.markdown('<div class="nb-section-label">Agent Routing</div>', unsafe_allow_html=True)
    st.markdown("""
    <span class="badge-sql">SQL</span> &nbsp;Customer & ticket data<br><br>
    <span class="badge-rag">RAG</span> &nbsp;Policy & procedure docs<br><br>
    <span class="badge-both">SQL + RAG</span> &nbsp;Combined queries
    """, unsafe_allow_html=True)

    st.markdown('<div class="nb-section-label">Quick Queries</div>', unsafe_allow_html=True)
    example_queries = [
        "Overview of customer Ema's profile and tickets",
        "Refund policy for annual subscriptions?",
        "Which customers have critical open tickets?",
        "Support SLAs for Pro plan customers?",
        "Show all billing-related tickets",
        "How long does a refund take?",
    ]
    for q in example_queries:
        if st.button(q, key=q, use_container_width=True):
            st.session_state.prefill_question = q

    st.markdown("---")
    if st.button("Clear Chat", use_container_width=True):
        st.session_state.messages = []
        st.session_state.tool_log = []
        st.rerun()

# ─── Main Area ────────────────────────────────────────────────────────────────

st.markdown('<span class="nb-header">Support Intelligence Hub</span>', unsafe_allow_html=True)
st.markdown('<p class="nb-sub">Multi-agent assistant — SQL database + RAG policy retrieval</p>', unsafe_allow_html=True)

if not db_ready:
    st.warning("Databases not initialised. Run `python setup_db.py` then refresh.", icon="⚠️")
    st.stop()

tab_chat, tab_graph = st.tabs(["💬  Chat", "🕸  Knowledge Graph"])

# ─── Chat Tab ─────────────────────────────────────────────────────────────────

with tab_chat:
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "tool_log" not in st.session_state:
        st.session_state.tool_log = []

    for i, msg in enumerate(st.session_state.messages):
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg["role"] == "assistant" and i // 2 < len(st.session_state.tool_log):
                tool = st.session_state.tool_log[i // 2]
                if "SQL" in tool and "Policy" in tool:
                    badge = f'<span class="badge-both">⚡ {tool}</span>'
                elif "SQL" in tool:
                    badge = f'<span class="badge-sql">🗄 {tool}</span>'
                elif "Policy" in tool:
                    badge = f'<span class="badge-rag">📄 {tool}</span>'
                else:
                    badge = f'<span class="badge-sql">💬 {tool}</span>'
                st.markdown(badge, unsafe_allow_html=True)

    prefill = st.session_state.pop("prefill_question", None)
    user_input = st.chat_input("Ask about a customer, ticket, or policy...") or prefill

    if user_input:
        with st.spinner("Routing query..."):
            result = run_agent(user_input, chat_history=st.session_state.messages)
            answer = result["answer"]
            tool_used = result["tool_used"]

        st.session_state.messages.append({"role": "user", "content": user_input})
        st.session_state.messages.append({"role": "assistant", "content": answer})
        st.session_state.tool_log.append(tool_used)
        st.rerun()

# ─── Knowledge Graph Tab ──────────────────────────────────────────────────────

with tab_graph:
    st.markdown("""
    <div style="margin-bottom:16px;">
        <strong style="font-size:0.85rem;text-transform:uppercase;letter-spacing:0.06em;">
        Vector DB + SQL Schema — Interactive Knowledge Graph
        </strong><br>
        <span style="font-size:0.78rem;color:#666;">
        Drag nodes · Scroll to zoom · Hover for chunk preview
        </span>
    </div>
    """, unsafe_allow_html=True)

    chroma_data = get_chroma_graph_data()
    graph_html = build_graph_html(chroma_data, stats)
    components.html(graph_html, height=640, scrolling=False)

    # Legend info row
    col1, col2, col3 = st.columns(3)
    with col1:
        chunks = len(chroma_data["ids"]) if chroma_data and chroma_data.get("ids") else 0
        st.markdown(f"""<div class="nb-card" style="text-align:center">
            <div class="nb-stat-number">{chunks}</div>
            <div class="nb-stat-label">Vector Chunks</div>
        </div>""", unsafe_allow_html=True)
    with col2:
        st.markdown(f"""<div class="nb-card-orange" style="text-align:center">
            <div class="nb-stat-number">3</div>
            <div class="nb-stat-label">Policy Documents</div>
        </div>""", unsafe_allow_html=True)
    with col3:
        st.markdown(f"""<div class="nb-card" style="text-align:center">
            <div class="nb-stat-number">2</div>
            <div class="nb-stat-label">SQL Tables</div>
        </div>""", unsafe_allow_html=True)
