import argparse,json,time
from engine import sample_orders
from workflow import run

def benchmark(mode):
    expected=[('TRANSFER',400),('MONITOR',0),('REVIEW',0),('REVIEW',0)]
    rows=[]
    for order,target in zip(sample_orders(),expected):
        start=time.perf_counter()
        try:
            s=run(order,mode); p=s['proposal']; d=s['decision']
            rows.append(dict(order_id=order.order_id,correct=(p['action'],p['units'])==target,accepted=s['accepted'],final_correct=(d['action'],d['units'])==target,telemetry=s['telemetry'],seconds=round(time.perf_counter()-start,3)))
        except Exception as e: rows.append(dict(order_id=order.order_id,error=str(e),correct=False,accepted=False,final_correct=False))
    return dict(mode=mode,cases=len(rows),proposal_correct=sum(r['correct'] for r in rows),final_correct=sum(r['final_correct'] for r in rows),rows=rows)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--mode',choices=['demo','ollama'],default='demo');args=p.parse_args();print(json.dumps(benchmark(args.mode),indent=2))
