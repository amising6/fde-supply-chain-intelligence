import sqlite3,json
from dataclasses import asdict
from datetime import datetime,timezone
from engine import Order,sample_orders,investigate,execute

class Store:
    def __init__(self,path):
        self.path=path
        with sqlite3.connect(path) as c:
            c.execute('CREATE TABLE IF NOT EXISTS orders (id TEXT PRIMARY KEY, payload TEXT NOT NULL)')
            c.execute('CREATE TABLE IF NOT EXISTS audit (id INTEGER PRIMARY KEY, payload TEXT NOT NULL)')
            c.execute('CREATE TABLE IF NOT EXISTS initialized (id INTEGER PRIMARY KEY)')
            if c.execute('INSERT OR IGNORE INTO initialized VALUES (1)').rowcount:
                c.executemany('INSERT INTO orders VALUES (?,?)',[(o.order_id,json.dumps(asdict(o))) for o in sample_orders()])
    def orders(self):
        with sqlite3.connect(self.path) as c:
            return [Order(**json.loads(r[0])) for r in c.execute('SELECT payload FROM orders ORDER BY id')]
    def get(self,order_id):
        return next(o for o in self.orders() if o.order_id==order_id)
    def audit(self):
        with sqlite3.connect(self.path) as c:
            return [json.loads(r[0]) for r in c.execute('SELECT payload FROM audit ORDER BY id DESC')]
    def apply(self,order_id,rec,approved):
        with sqlite3.connect(self.path) as c:
            c.execute('BEGIN IMMEDIATE')
            row=c.execute('SELECT payload FROM orders WHERE id=?',(order_id,)).fetchone()
            if row is None: raise ValueError('Unknown order')
            old=Order(**json.loads(row[0]))
            new=execute(old,rec,approved)
            event={**rec,'timestamp':datetime.now(timezone.utc).isoformat(),'primary_before':old.primary_stock,'primary_after':new.primary_stock,'alternate_before':old.alternate_stock,'alternate_after':new.alternate_stock,'actor':'demo operator'}
            c.execute('UPDATE orders SET payload=? WHERE id=?',(json.dumps(asdict(new)),order_id))
            c.execute('INSERT INTO audit(payload) VALUES (?)',(json.dumps(event),))
            return event
