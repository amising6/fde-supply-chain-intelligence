import streamlit as st
import duckdb,pandas as pd
from dataclasses import asdict
from pathlib import Path
import tempfile
from store import Store
from engine import investigate
from workflow import run
st.set_page_config(page_title='Supply Chain Intelligence Copilot',layout='wide')

st.markdown("""
<style>
.block-container {
    max-width: 1440px;
    padding-top: 2rem;
    padding-bottom: 3rem;
}
.hero {
    background: linear-gradient(120deg, #0B1220, #172554);
    padding: 30px;
    border-radius: 16px;
    margin-bottom: 24px;
    color: white;
    border: 1px solid #1E3A8A;
}
.hero-brand {
    color: #67E8F9;
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 2px;
}
.hero h1 {
    color: #FFFFFF !important;
    font-size: 32px;
    margin: 12px 0;
}
.hero-subtitle {
    color: #CBD5E1;
    font-size: 16px;
}
.hero-stack {
    color: #67E8F9;
    font-size: 12px;
    margin-top: 18px;
}
[data-testid="stMetric"] {
    background: #F8FAFC;
    border: 1px solid #E2E8F0;
    border-top: 4px solid #2563EB;
    border-radius: 12px;
    padding: 20px;
}
[data-testid="stMetricValue"] {
    font-weight: 700;
}
[data-testid="stMetricLabel"] {
    color: #475569;
}
[data-testid="stDataFrame"] {
    border: 1px solid #E2E8F0;
    border-radius: 10px;
}
.stButton > button {
    border-radius: 8px;
    font-weight: 600;
}
.stTabs [data-baseweb="tab-list"] {
    gap: 20px;
}
.stTabs [data-baseweb="tab"] {
    font-weight: 600;
}
</style>

<div class="hero">
    <div class="hero-brand">
        DATA ENGINEERING COPILOT | ENGINEERING LAB
    </div>
    <h1>Supply Chain Intelligence Copilot</h1>
    <div class="hero-subtitle">
        Governed enterprise decision intelligence
        for supply chain operations
    </div>
    <div class="hero-stack">
        MCP &nbsp; / &nbsp; LangGraph &nbsp; / &nbsp;
        FastAPI &nbsp; / &nbsp; Ollama &nbsp; / &nbsp;
        MLflow &nbsp; / &nbsp; v1.0.1
    </div>
</div>
""", unsafe_allow_html=True)

st.caption(
    "Forward Deployed Engineering Lab | "
    "Synthetic data | Educational prototype"
)

if 'db_path' not in st.session_state:
    st.session_state.db_path=str(Path(tempfile.mkdtemp(prefix='fde-'))/'lab.db')
store=Store(st.session_state.db_path)
orders=store.orders(); results=[investigate(o) for o in orders]
frame=pd.DataFrame(results)
with duckdb.connect() as c:
    c.register('risks',frame)
    count,risk,benefit=c.execute('SELECT count(*),sum(CAST(at_risk AS INTEGER)),sum(estimated_net_benefit) FROM risks').fetchone()
a,b,c,d=st.columns(4);  a.metric('Orders',count); b.metric('At risk',risk); c.metric('Remaining potential benefit',f'${benefit:,}'); d.metric('Captured simulated benefit',f"${sum(x['estimated_net_benefit'] for x in store.audit()):,}")

st.markdown("")

with st.expander("How to use this dashboard", expanded=True):
    st.markdown("""
    Explore how a governed AI application investigates
    supply chain disruptions and controls business decisions.

    **1. Select an order**

    Start with ORD-001, which has an inventory shortage
    and a feasible alternative supply option.

    **2. Choose a planner**

    - **Demo:** Deterministic business rules.
      Recommended for the public application.
    - **Ollama:** Experimental AI recommendations.
      Requires a locally running Ollama model.

    **3. Investigate**

    Keep MCP / FastAPI integration enabled to demonstrate
    standardized enterprise tool connectivity.

    **4. Review and approve**

    Inspect the evidence, recommendation and validation
    result. Only eligible transfers can be approved
    and executed.

    **5. Measure the impact**

    Observe the updated risk metrics, simulated financial
    benefit and transaction history in the Audit tab.
    """)

    st.info(
        "Recommended first scenario: ORD-001 in Demo mode. "
        "Approve the eligible transfer of 400 units to "
        "capture $4,200 in simulated net benefit."
    )

    st.markdown("""
    **Explore other scenarios**

    | Order | Business scenario |
    |---|---|
    | ORD-001 | Feasible inventory transfer |
    | ORD-002 | Healthy order — monitor |
    | ORD-003 | Insufficient alternate inventory |
    | ORD-004 | Transfer cannot meet delivery deadline |
    """)

st.markdown("### Operations workspace")

tabs=st.tabs(['Operations','Enterprise data','Audit','Engineering lab'])
with tabs[0]:
    st.subheader("Order risk overview")
    st.progress(
        float(risk / count) if count else 0.0,
        text=f"{risk} of {count} orders require attention"
    )
    st.dataframe(
        frame,
        hide_index=True,
        use_container_width=True
    )
    st.markdown("#### Investigate an order")
    selected=st.selectbox('Order',[o.order_id for o in orders]); mode=st.radio('Planner',['demo','ollama'],horizontal=True)
    st.caption('Demo uses deterministic rules. Ollama requires a local model; errors do not fall back silently.')
    use_mcp=st.checkbox('Use enterprise MCP / FastAPI integration',value=True)
    if st.button('Investigate order', type='primary'):
        st.session_state.pop('investigation',None)
        try: st.session_state.investigation=run(store.get(selected),mode,store.path if use_mcp else None)
        except Exception as e: st.error(str(e))
    s=st.session_state.get('investigation')
    if s and s['order']==asdict(store.get(selected)) and s['mode']==mode:
        st.markdown("### Investigation results")
        with st.expander("Enterprise evidence", expanded=True):
            st.json(s['evidence'])
        with st.expander("Planner recommendation", expanded=True):
            st.json(s['proposal'])
        with st.expander("Execution telemetry"):
            st.json(s['telemetry'])
        if s['accepted']:
            st.success("Governance validation: Accepted")
        else:
            st.warning(
                "Governance validation: Rejected. "
                "Manual review required."
            )
        st.markdown("#### Governed business decision")
        st.json(s['decision'])
        approved=st.checkbox('Approve this simulated transfer',key='approve_'+selected+str(s['order']['primary_stock'])+mode)
        if st.button('Execute',disabled=not (approved and s['accepted'] and s['decision']['action']=='TRANSFER')):
            try:
                store.apply(selected,s['decision'],approved); st.session_state.pop('investigation',None); st.rerun()
            except ValueError as e: st.error(str(e))
with tabs[1]: st.dataframe([asdict(o) for o in orders])
with tabs[2]: st.dataframe(store.audit()); st.caption('SQLite transaction history, isolated per browser session; not permanent cloud storage.')
with tabs[3]:
    st.markdown('**Workflow:** Inventory → Supplier → Shipment → Planner → Validation → Human approval → SQLite transaction')
    st.caption('Investigation nodes are deterministic specialists, not independent LLM agents. Optional MCP client invokes a read-only tool over stdio; the tool calls FastAPI through in-process ASGI transport. No external enterprise system is connected.')
    for name in ['engine.py','workflow.py','store.py','api.py','mcp_server.py','enterprise.py','benchmark.py']:
        with st.expander(name): st.code(Path(__file__).with_name(name).read_text(),language='python')


st.divider()
st.markdown(
    "**Data Engineering Copilot** | "
    "Build. Experiment. Learn. Share."
)
st.markdown(
    "[Website](https://dataengineeringcopilot.com/) · "
    "[Engineering Studio](https://de-copilot-studio.streamlit.app/) · "
    "[GitHub](https://github.com/amising6/fde-supply-chain-intelligence)"
)
st.caption(
    "All data and financial outcomes are simulated. "
    "No external enterprise systems or real transactions."
)
