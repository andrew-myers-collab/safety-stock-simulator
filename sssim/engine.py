"""One simulation run of one policy."""


def order_size(policy, day, position):
    """Return the order quantity for this day, or 0."""
    kind = policy["type"]
    if kind == "sQ":
        s, q = policy["reorder_point"], policy["order_qty"]
        if position <= s:
            return ((s - position) // q + 1) * q
    elif kind == "sS":
        if position <= policy["reorder_point"]:
            return policy["order_up_to"] - position
    elif day % policy["review_days"] == 0:
        return max(0, policy["order_up_to"] - position)
    return 0


def simulate(demands, draw_lead, policy, mode, initial_on_hand):
    """Run the day loop. draw_lead() returns one lead time in days."""
    on_hand, backorder, lost, crossed = initial_on_hand, 0, 0, 0
    pipeline, orders = [], []
    res = {"type": policy["type"], "demand": list(demands), "filled": [], "short": [],
           "on_hand": [], "backorder": []}
    for t, demand in enumerate(demands):
        on_hand += sum(q for a, q in pipeline if a == t)
        pipeline = [(a, q) for a, q in pipeline if a != t]
        served = min(on_hand, backorder)
        on_hand -= served
        backorder -= served
        filled = min(on_hand, demand)
        on_hand -= filled
        short = demand - filled
        if mode == "backorder":
            backorder += short
        else:
            lost += short
        position = on_hand - backorder + sum(q for _, q in pipeline)
        qty = order_size(policy, t, position)
        if qty > 0:
            arrival = t + draw_lead()
            if any(arrival < a for a, _ in pipeline):
                crossed += 1
            pipeline.append((arrival, qty))
            orders.append((t, arrival, qty))
        res["filled"].append(filled)
        res["short"].append(short)
        res["on_hand"].append(on_hand)
        res["backorder"].append(backorder)
    res.update(orders=orders, crossed=crossed, lost=lost)
    return res
