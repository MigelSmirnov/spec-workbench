"""Детерминированная маршрутизация. Модель в решении не участвует."""
def route(owning_state, current_state):
    if owning_state == "outside_method": return "OUTSIDE"
    if owning_state in ("ambiguous", "insufficient_context"): return "REVIEW"
    if current_state is None: return None
    s = int(owning_state)
    return "KEEP" if s == current_state else "FORWARD" if s > current_state else "RETURN"
