from typing import TypedDict,Literal
from dataclasses import asdict
import json,os,time,urllib.request
from pydantic import BaseModel,ConfigDict
from engine import Order,investigate

class Proposal(BaseModel):
    model_config=ConfigDict(extra='forbid')
    action: Literal['TRANSFER','REVIEW','MONITOR']
    units: int
    reason: str

class State(TypedDict,total=False):
    order: dict
    mode: str
    evidence: dict
    proposal: dict
    decision: dict
    accepted: bool
    telemetry: dict

def inventory(s):
    o=s['order']; return {'evidence':{'shortage':max(0,o['quantity']-o['primary_stock']),'alternate_stock':o['alternate_stock']}}
def supplier(s):
    o=s['order']; return {'evidence':{**s['evidence'],'supplier_delay_days':o['supplier_delay_days'],'days_until_due':o['days_until_due']}}
def shipment(s):
    o=s['order']; return {'evidence':{**s['evidence'],'transfer_days':o['transfer_days'],'transfer_cost_per_unit':o['transfer_cost_per_unit'],'late_penalty':o['late_penalty']}}
def plan(s):
    start=time.perf_counter(); o=Order(**s['order']); baseline=investigate(o)
    evidence={**s['evidence'], 'transfer_cost':baseline['shortage']*o.transfer_cost_per_unit, 'net_benefit_if_transferred':o.late_penalty-baseline['shortage']*o.transfer_cost_per_unit, 'inventory_sufficient':o.alternate_stock>=baseline['shortage'], 'delivery_feasible':o.transfer_days<=o.days_until_due, 'financially_beneficial':baseline['shortage']*o.transfer_cost_per_unit<o.late_penalty, 'at_risk':baseline['at_risk']}
    if s['mode']=='demo':
        p=Proposal(action=baseline['action'],units=baseline['units'],reason='Deterministic demonstration using feasibility rules.'); tokens={}
    else:
        model=os.getenv('OLLAMA_MODEL','qwen2.5:3b')
        body={'model':model,'stream':False,'format':Proposal.model_json_schema(),'options':{'temperature':0},'messages':[{'role':'system','content':'Recommend TRANSFER only for a late supplier and shortage, sufficient alternate stock, transfer within due date, and cost below penalty. Otherwise REVIEW if at risk, MONITOR if not. Units must equal shortage for TRANSFER, zero otherwise.'},{'role':'user','content':json.dumps(evidence)}]}
        req=urllib.request.Request('http://127.0.0.1:11434/api/chat',data=json.dumps(body).encode(),headers={'Content-Type':'application/json'})
        with urllib.request.urlopen(req,timeout=120) as r: result=json.load(r)
        p=Proposal.model_validate_json(result['message']['content']); tokens={k:result.get(k) for k in ('prompt_eval_count','eval_count')}
    return {'evidence':evidence,'proposal':p.model_dump(),'telemetry':{'mode':s['mode'],'seconds':round(time.perf_counter()-start,3),**tokens}}
def validate(s):
    expected=investigate(Order(**s['order'])); p=Proposal.model_validate(s['proposal']); ok=(p.action,p.units)==(expected['action'],expected['units'])
    return {'accepted':ok,'decision':expected if ok else {**expected,'action':'REVIEW','units':0,'transfer_cost':0,'estimated_net_benefit':0}}
def run(order,mode='demo',db_path=None):
    if db_path is not None:
        from enterprise import fetch
        retrieved=Order(**fetch(order.order_id,db_path))
        if retrieved != order: raise ValueError('Order changed during discovery; retry')
        order=retrieved
    if os.getenv('FDE_TRACE')=='1':
        import mlflow
        with mlflow.start_span(name='supply_chain_investigation') as span:
            span.set_inputs({'order_id':order.order_id,'mode':mode})
            result=_run(order,mode)
            span.set_outputs({'accepted':result['accepted'],'telemetry':result['telemetry'],'decision':result['decision']})
            return result
    return _run(order,mode)

def _run(order,mode='demo'):
    from langgraph.graph import StateGraph,START,END
    if mode not in ('demo','ollama'): raise ValueError('Invalid mode')
    g=StateGraph(State)
    for name,fn in [('inventory',inventory),('supplier',supplier),('shipment',shipment),('plan',plan),('validate',validate)]: g.add_node(name,fn)
    nodes=[START,'inventory','supplier','shipment','plan','validate',END]
    for a,b in zip(nodes,nodes[1:]): g.add_edge(a,b)
    return g.compile().invoke({'order':asdict(order),'mode':mode})
