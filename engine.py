from dataclasses import dataclass, asdict

@dataclass(frozen=True)
class Order:
    order_id: str
    sku: str
    quantity: int
    primary_stock: int
    alternate_stock: int
    supplier_delay_days: int
    days_until_due: int
    transfer_days: int
    transfer_cost_per_unit: int
    late_penalty: int


def sample_orders():
    return [Order('ORD-001','SKU-A',1000,600,500,3,2,1,2,5000), Order('ORD-002','SKU-B',200,250,0,0,2,1,2,1000), Order('ORD-003','SKU-C',500,100,200,5,2,1,3,3000), Order('ORD-004','SKU-D',300,100,300,4,1,2,2,2000)]


def investigate(order):
    shortage = max(0, order.quantity-order.primary_stock)
    at_risk = shortage > 0 and order.supplier_delay_days > order.days_until_due
    cost = shortage * order.transfer_cost_per_unit
    feasible = at_risk and order.alternate_stock >= shortage and order.transfer_days <= order.days_until_due and cost < order.late_penalty
    return dict(order_id=order.order_id, shortage=shortage, at_risk=at_risk, action='TRANSFER' if feasible else ('REVIEW' if at_risk else 'MONITOR'), units=shortage if feasible else 0, transfer_cost=cost if feasible else 0, estimated_net_benefit=order.late_penalty-cost if feasible else 0)


def execute(order, recommendation, approved):
    if not approved or recommendation != investigate(order) or recommendation['action'] != 'TRANSFER':
        raise ValueError('Approval and matching feasible recommendation required')
    units = recommendation['units']
    result = asdict(order)
    result.update(primary_stock=order.primary_stock+units, alternate_stock=order.alternate_stock-units)
    return Order(**result)
