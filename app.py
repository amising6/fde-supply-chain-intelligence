import streamlit as st
import duckdb,pandas as pd
from dataclasses import asdict
from pathlib import Path
import tempfile
from store import Store
from engine import investigate
from workflow import run
st.set_page_config(page_title='Supply Chain Intelligence Copilot',layout='wide')
st.title('Supply Chain Intelligence Copilot')
st.caption('Data Engineering Copilot | FDE engineering lab | Synthetic systems only')
if 'db_path' not in st.session_state:
    st.session_state.db_path=str(Path(tempfile.mkdtemp(prefix='fde-'))/'lab.db')
store=Store(st.session_state.db_path)
orders=store.orders(); results=[investigate(o) for o in orders]
frame=pd.DataFrame(results)
with duckdb.connect() as c:
    c.register('risks',frame)
    count,risk,benefit=c.execute('SELECT count(*),sum(CAST(at_risk AS INTEGER)),sum(estimated_net_benefit) FROM risks').fetchone()
a,b,c,d=st.columns(4);  a.metric('Orders',count); b.metric('At risk',risk); c.metric('Remaining potential benefit',f'${benefit:,}'); d.metric('Captured simulated benefit',f"${sum(x['estimated_net_benefit'] for x in store.audit()):,}")
tabs=st.tabs(['Operations','Enterprise data','Audit','Engineering lab'])
with tabs[0]:
    st.dataframe(frame)
    selected=st.selectbox('Order',[o.order_id for o in orders]); mode=st.radio('Planner',['demo','ollama'],horizontal=True)
    st.caption('Demo uses deterministic rules. Ollama requires a local model; errors do not fall back silently.')
    use_mcp=st.checkbox('Use enterprise MCP / FastAPI integration',value=True)
    if st.button('Investigate'):
        st.session_state.pop('investigation',None)
        try: st.session_state.investigation=run(store.get(selected),mode,store.path if use_mcp else None)
        except Exception as e: st.error(str(e))
    s=st.session_state.get('investigation')
    if s and s['order']==asdict(store.get(selected)) and s['mode']==mode:
        st.json(s['evidence']); st.json(s['proposal']); st.json(s['telemetry'])
        st.write('Validation:', 'Accepted' if s['accepted'] else 'Rejected — manual review')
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
