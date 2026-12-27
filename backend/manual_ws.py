"""Client WebSocket de test manuel : affiche les événements un par un."""
import asyncio
import json
import sys

import websockets

sys.stdout.reconfigure(encoding="utf-8")

CODE = """def somme(n):
    total = 0
    for i in range(n + 1):
        total += i
    return total
"""


async def main():
    async with websockets.connect("ws://localhost:8000/ws") as ws:
        await ws.send(json.dumps({"type": "submit", "code": CODE,
                                  "question": "Pourquoi le résultat est faux ?", "lang": "fr"}))
        while True:
            ev = json.loads(await ws.recv())
            print(json.dumps(ev, ensure_ascii=False, indent=2))
            if ev.get("type") == "status" and ev.get("state") == "idle":
                break


asyncio.run(main())
