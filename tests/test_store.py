import pytest
from store import Store
from engine import investigate

def test_transaction(tmp_path):
    path=tmp_path/'lab.db'; s=Store(path); o=s.get('ORD-001'); r=investigate(o)
    with pytest.raises(ValueError): s.apply(o.order_id,r,False)
    assert s.audit()==[]
    s.apply(o.order_id,r,True); reopened=Store(path)
    assert reopened.get(o.order_id).primary_stock==1000
    assert reopened.get(o.order_id).alternate_stock==100
    assert len(reopened.audit())==1
    with pytest.raises(ValueError): reopened.apply(o.order_id,r,True)
    assert len(reopened.audit())==1
