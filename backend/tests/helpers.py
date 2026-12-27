def collect(ws, max_events=200):
    """Lit les événements jusqu'au status idle final."""
    events = []
    while len(events) < max_events:
        ev = ws.receive_json()
        events.append(ev)
        if ev.get("type") == "status" and ev.get("state") == "idle":
            return events
    raise AssertionError("Aucun status idle reçu")
