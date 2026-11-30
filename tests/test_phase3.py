from dataclasses import asdict
from engine import sample_orders
from workflow import inventory,supplier,shipment,plan,validate

def test_precomputed_evidence():
    s={'order':asdict(sample_orders()[0]),'mode':'demo'}
    for f in (inventory,supplier,shipment,plan): s.update(f(s))
    assert s['evidence']['transfer_cost']==800
    assert s['evidence']['net_benefit_if_transferred']==4200
    assert s['evidence']['financially_beneficial'] is True

def test_observed_model_failure():
    s={'order':asdict(sample_orders()[0]),'proposal':{'action':'REVIEW','units':0,'reason':'800 is not below 5000'}}
    result=validate(s)
    assert not result['accepted'] and result['decision']['units']==0
