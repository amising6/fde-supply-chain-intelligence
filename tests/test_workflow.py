from dataclasses import asdict
from engine import sample_orders
from workflow import inventory,supplier,shipment,plan,validate

def test_demo_nodes():
    for o in sample_orders():
        s={'order':asdict(o),'mode':'demo'}
        for f in (inventory,supplier,shipment,plan,validate): s.update(f(s))
        assert s['accepted']

def test_bad_proposal():
    s={'order':asdict(sample_orders()[0]),'proposal':{'action':'TRANSFER','units':999,'reason':'bad'}}
    assert not validate(s)['accepted']
