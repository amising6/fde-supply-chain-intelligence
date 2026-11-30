import pytest
from engine import sample_orders
from store import Store

def test_graph():
    pytest.importorskip('langgraph')
    from workflow import run
    assert run(sample_orders()[0])['accepted']

def test_mcp_roundtrip(tmp_path):
    pytest.importorskip('mcp');pytest.importorskip('langgraph')
    from workflow import run
    store=Store(tmp_path/'test.db')
    assert run(store.get('ORD-001'),db_path=store.path)['accepted']
