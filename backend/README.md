# Backend : agent, sandbox et API (Siham)

Relie les modules de Chaimae (classification) et Latifa (documentation, explication, LLM)
à la sandbox Docker et à l'avatar (WebSocket). Guide complet : `GUIDE_TEST.md`.

Lancer le serveur : `uvicorn app:app --port 8000`
Vérifier les modules : `python check_modules.py`
Tests : `python -m pytest -v`
