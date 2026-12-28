# AI Programming Mentor Avatar

A 3D mentor that examines Python code, points out the faulty line, runs tests in a sandbox and proposes a fix.

## Architecture

```
Browser (avatar/)  <-- WebSocket /ws -->  FastAPI (backend/)
                                            |-- defect model (model/)
                                            |-- RAG index (rag/)
                                            |-- LLM (Ollama)
                                            |-- test sandbox (Docker)
```

## Integration files

| File | Role |
|---|---|
| `avatar/src/backend.js` | WebSocket client, automatic reconnection, proof check |
| `avatar/src/main.js` | Code box, chat, voice, test reports, fix diff |
| `avatar/src/avatar.js` | 3D mentor; `playGesture()` handles pointing |
| `avatar/vite.config.js` | Forwards `/ws` and `/api` to port 8000 |

The frontend no longer calls Ollama directly, so `src/api.js` and `tests/chat.mjs` are obsolete.

## Messages

Request:

```json
{"type": "submit", "code": "...", "question": "...", "lang": "en"}
```

Events: `status`, `tool_result`, `test_report`, `message`, `fix`. A final `status` with `state: "idle"` ends the request.

- `message.speech` is read aloud; `message.display_md` is only displayed.
- "Tests passed" requires `executed: true`, a `sha256`, at least one pass and no failure.

## Requirements

Node.js 20.19+ or 22, Python 3.11+, Docker Desktop, Ollama.

## Install (first time)

PowerShell, from the project root:

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip install scikit-learn==1.9.1
docker build -t mentor-sandbox sandbox
ollama pull llama3.2:3b
ollama pull qwen2.5-coder:7b
cd ..
python -m rag.ingest
```

## Run

Start Docker Desktop and Ollama.

Terminal 1:

```powershell
cd backend
.venv\Scripts\Activate.ps1
$env:RAG_LLM_MODEL="llama3.2:3b"
$env:TESTS_LLM_MODEL="qwen2.5-coder:7b"
$env:MOCK_MODEL="0"
$env:MOCK_RAG="0"
$env:MOCK_LLM="0"
uvicorn app:app --port 8000
```

Terminal 2:

```powershell
cd avatar
npm install
npm run dev
```

Open http://127.0.0.1:5173 in Chrome or Edge.

## Test

1. http://127.0.0.1:8000/api/health shows `docker: true` and all modules in real mode (`réel`).
2. Paste the code below in the code box and ask "Why is the result wrong?"

```python
def add_up(n):
    """Sum of the integers from 0 to n inclusive. Example: add_up(3) returns 6."""
    return sum(range(n))
```

Expected: line 3 highlighted, a failing test report, a fix using `range(n + 1)`, then a passing report.

## Troubleshooting

| Problem | Action |
|---|---|
| Send button stays disabled | Type a question, check that uvicorn is running, refresh |
| No defect prediction | Check the scikit-learn version and the backend terminal |
| Slow answers | Expected on CPU; wait several minutes |


female:
![alt text](image.png)
Male:
![alt text](image-1.png)