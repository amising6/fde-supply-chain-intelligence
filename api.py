import os
from dataclasses import asdict
from fastapi import FastAPI,HTTPException
from store import Store
from engine import investigate
app=FastAPI(title='Synthetic supply chain API')
def store(): return Store(os.getenv('FDE_DB','supply_chain.db'))
@app.get('/orders')
def orders(): return [asdict(o) for o in store().orders()]
@app.get('/orders/{order_id}')
def order(order_id:str):
    try: return asdict(store().get(order_id))
    except StopIteration: raise HTTPException(404,'Unknown order')
@app.get('/orders/{order_id}/risk')
def risk(order_id:str):
    from engine import Order
    return investigate(Order(**order(order_id)))
