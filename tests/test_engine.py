import pytest
from engine import sample_orders, investigate, execute

def test_transfer():
    o=sample_orders()[0]; r=investigate(o)
    assert r['action']=='TRANSFER' and r['estimated_net_benefit']==4200
    updated=execute(o,r,True)
    assert updated.primary_stock==1000 and updated.alternate_stock==100
    assert investigate(updated)['action']=='MONITOR'

def test_other_cases():
    assert [investigate(o)['action'] for o in sample_orders()]==['TRANSFER','MONITOR','REVIEW','REVIEW']

def test_approval():
    o=sample_orders()[0]; r=investigate(o)
    with pytest.raises(ValueError): execute(o,r,False)
    with pytest.raises(ValueError): execute(o,{**r,'units':900},True)
