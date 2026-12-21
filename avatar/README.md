# Code Mentor — interactive AI programming mentor

A full-screen original 3D classroom with the repaired custom Blender avatar, a floating chat panel, local Ollama responses, browser speech synthesis, and simultaneous facial and body animation. No paid API keys are required.

## Windows setup
1. Install Node.js (20.19+ or 22 LTS recommended) and Ollama, if not already installed.
2. Start Ollama from the Windows Start menu. In PowerShell, download a model once:
   ```powershell
   ollama pull llama3.2:1b
   ollama list
   ```
   If Ollama is not running, open another PowerShell and run `ollama serve`. Keep that window running. If it says the port is already in use, Ollama may already be running.
3. Extract the ZIP. Open PowerShell inside the extracted mentor-chat folder (the folder containing package.json).
   ```powershell
   npm install
   npm run dev
   ```
4. Open the local URL printed by Vite (normally http://localhost:5173). Use Chrome or Edge with enabled audio.
5. Confirm the panel says Ollama connected, select your installed model, and ask a programming question. The avatar thinks while the model generates text, then explains aloud as the text appears.
6. If disconnected, check Ollama and click the reconnect button (↻) next to the model selector.

Voice uses speech synthesis available in your browser/OS. Female voices are preferred when available. Use Listen under any response to replay it, or Voice off for text only. The speaking animation is an approximate mouth motion, not phoneme-accurate lip sync. Code blocks remain visible while speech reads the explanation. Speech language detection is approximate (English, French, Arabic). Browser voices vary and may require internet depending on the selected voice.

The chat has in-memory context for the last 20 messages; refreshing or starting a new chat resets it. It is a local conversational mentor, not yet a multi-tool agent or code execution sandbox. Never expose the local Ollama server directly to the internet.

## Files
- public/mentor.glb: repaired custom avatar, 8 body + 7 face clips.
- src/classroom.js: original procedural 3D environment.
- src/avatar.js: rendering, camera, and animation states.
- src/api.js: local Ollama API client and speech preparation.
- src/main.js: conversation, voice, and UI orchestration.
- src/style.css: responsive floating chat.
- vite.config.js: same-origin local API proxy to Ollama port 11434.

## Checks
Run `npm test` and `npm run build`. Tests inspect the GLB, animation tracks, classroom geometry and mock chat API. Actual browser voice and real Ollama output need to be checked on your machine. The project should be served through Vite (dev or preview) for its API proxy.

female:
![alt text](image.png)
Male:
![alt text](image-1.png)