# Backend : vérifications avant de partager avec l'avatar (Halima)

Ce document dit quoi corriger, comment tester, et ce qui doit être vrai avant de lancer la démo finale.

---

## 1. Ce qui a été corrigé dans ce backend

| Problème | Correction |
|---|---|
| Le LLM renvoie les tests en chaîne, dictionnaire ou liste | `tools/tests_gen.py` accepte les trois formats, et rejette le reste |
| Les tests générés sans le code ignoraient tous les cas | `services.generate_tests` passe maintenant `code` et `question` |
| Le seuil de repli de Latifa (0,5) empêchait tout pointage avec le baseline de Chaimae (scores ~0,03) | `config.py` fixe `RAG_LINE_FALLBACK_MIN=0` par défaut, sauf si tu le définis |
| Des métadonnées (`gesture: point ...`) apparaissaient dans `display_md` | `agent.strip_meta` les retire |
| La génération de tests et l'explication partageaient le même modèle | `TESTS_LLM_MODEL` permet de choisir un modèle dédié aux tests |
| Impossible de savoir quel modèle tourne | `/api/health` affiche le modèle d'explication et celui des tests |
| Diagnostic des réponses LLM | `DEBUG_LLM=1` affiche la réponse brute |
| La sandbox expirait au premier démarrage sous Windows | délai par défaut porté à 30 s (`SANDBOX_TIMEOUT`) |

Un test d'intégration hors ligne avec le module de Latifa a été ajouté (`tests/test_explain_offline.py`) : il vérifie le pointage, les affirmations sans preuve et les sources.

---

## 2. Variables d'environnement : les bons noms

**Attention : toutes les variables de Latifa ont le préfixe `RAG_`.**

| Variable | Rôle | Valeur conseillée |
|---|---|---|
| `RAG_LLM_MODEL` | modèle d'**explication** (celui que Latifa a évalué) | `llama3.2:3b` |
| `TESTS_LLM_MODEL` | modèle de **génération de tests et de correctifs** | `qwen2.5-coder:7b` (à valider, voir section 5) |
| `RAG_LINE_FALLBACK_MIN` | score minimal pour désigner une ligne sans l'aide du LLM | `0` (réglé par le backend) |
| `DEBUG_LLM` | affiche la réponse brute du LLM | `0` en démo, `1` pour diagnostiquer |
| `SANDBOX_TIMEOUT` | délai de la sandbox, en secondes | `30` |
| `MOCK_MODEL`, `MOCK_RAG`, `MOCK_LLM` | mettre un module en faux | `0` partout pour la démo finale |

Dans cmd, par exemple :

```cmd
set RAG_LLM_MODEL=llama3.2:3b
set TESTS_LLM_MODEL=qwen2.5-coder:7b
set MOCK_MODEL=0
set MOCK_RAG=0
set MOCK_LLM=0
```

Vérifie-les avec `GET /api/health` (section 4).

---

## 3. Prérequis avant de tester

Dans cet ordre, à la racine du projet (`code-mentor`), sauf mention contraire :

1. **Reconstruire l'index RAG.** Le corpus a changé : l'ancien index ne contient pas les nouvelles fiches.
   ```cmd
   python -m rag.ingest
   ```
   Attendu : `Index écrit dans ...\rag\store`.

2. **Télécharger les modèles Ollama** :
   ```cmd
   ollama pull llama3.2:3b
   ollama pull qwen2.5-coder:7b
   ollama list
   ```
   Les deux noms doivent apparaître.

3. **Docker Desktop lancé**, puis construire la sandbox :
   ```cmd
   cd backend
   docker build -t mentor-sandbox sandbox
   ```

4. **Dépendances du backend** (dans le venv, dossier `backend`) :
   ```cmd
   .venv\Scripts\activate.bat
   python -m pip install -r requirements.txt
   ```

---

## 4. Procédure de test, dans l'ordre

Chaque étape doit réussir avant de passer à la suivante.

### Étape A : tests hors ligne (sans Docker, sans modèles)

```cmd
python -m pytest -v
```

Attendu : **52 passed, 11 skipped**. Les 11 ignorés sont les tests Docker et les tests de vrais modules (ils ne tournent qu'avec les étapes B et C). Aucun `FAILED`.

### Étape B : tests Docker (sandbox)

```cmd
python -m pytest -m docker -v
```

Attendu : tous `PASSED`. Ce sont les tests qui prouvent que :
- un test qui échoue est bien détecté ;
- une boucle infinie est coupée au timeout ;
- le réseau est bloqué dans la sandbox ;
- la correction est acceptée seulement après re-exécution réussie (`test_flow.py`).

### Étape C : vrais modules

```cmd
set RUN_REAL=1
python -m pytest tests/test_real_modules.py -v
```

Attendu : les trois tests passent (Chaimae, Latifa `retrieve`, Latifa `explain`). Si l'un est `SKIPPED`, la raison affichée dit ce qui manque (index ou Ollama).

### Étape D : diagnostic des modules

```cmd
python check_modules.py
```

Attendu : cinq `[OK]` (Chaimae, retrieve, explain, génération de tests, sandbox). Les `[ECHEC]` indiquent le module à corriger.

### Étape E : serveur et santé

Un seul serveur, sans `--reload` :

```cmd
uvicorn app:app --port 8000
```

Puis `curl.exe http://127.0.0.1:8000/api/health` (ou dans le navigateur). Attendu :

- `"docker": true`
- `model`, `rag`, `llm` en `"mode": "réel"`
- `rag.index_built` à `true`
- `llm.ollama` à `true`
- `llm.explication` = `llama3.2:3b` ; `llm.tests` = le modèle de tests choisi

### Étape F : parcours complet (Swagger ou manual_ws.py)

Corps de test pour `POST /api/analyze` :

```json
{"code": "def somme(n):\n    total = 0\n    for i in range(n + 1):\n        total += i\n    return total\n", "question": "pourquoi le résultat est faux ?", "lang": "fr"}
```

Ce que la réponse doit contenir, **dans cet ordre** :

| Événement | Ce qu'il faut vérifier |
|---|---|
| `tool_result` `classify_defect` | `suspect_lines` contient la ligne 3 |
| `tool_result` `retrieve` | `count` > 0, des `ids` de fiches |
| `test_report` (premier) | **`executed: true`**, `sha256` de 64 caractères, `failed` > 0 |
| `message` | `highlight_lines` contient **3**, `display_md` sans `gesture:` ni `sources:` |
| `fix` | `skipped: false`, `diff` non vide |
| `test_report` (second) | `executed: true`, `passed` > 0, `failed: 0` |
| `message` (verdict) | « les N tests passent », avec la preuve |
| `status` | dernier : `"state": "idle"` |

**Si `executed` vaut `false` au premier `test_report`**, la génération de tests a échoué : regarde le champ `log` (il dit pourquoi), puis relance avec `DEBUG_LLM=1` pour voir la réponse brute du LLM.

### Étape G : cas de robustesse

Teste chacun dans Swagger. Aucun ne doit planter le serveur ni laisser la session bloquée.

| Entrée | Attendu |
|---|---|
| `{"code": ""}` | `message` puis `idle` |
| `{"code": "def f(:\n  return\n"}` | message « erreur de syntaxe », **aucun** `test_report` |
| 300 lignes de code | message « trop long », puis `idle` |
| question hors sujet (« quel temps fait-il ? ») | réponse prudente, pas de correction inventée |

---

## 5. Décisions à prendre avant la démo

1. **Quel modèle pour les tests ?** `qwen2.5-coder:7b` a produit les valeurs correctes (`somme(5) == 15`) là où `llama3.2:3b` a produit des valeurs fausses. Mais l'équipe RAG n'a évalué **que** `llama3.2:3b`. Recommandation : garder `llama3.2:3b` pour l'explication (validé) et `qwen2.5-coder:7b` pour les tests, puis vérifier la vitesse sur ta machine. Sur CPU, deux modèles peuvent se remplacer en mémoire et ralentir chaque requête.

2. **Les tests peuvent être faux.** Le modèle déduit les valeurs attendues du nom de la fonction et de la question. Si ce qu'il écrit est faux (par exemple `somme(5) == 10`, qui reprend le bug), les tests passent sur le code buggy et le système dira « rien à corriger ». C'est une limite réelle de la génération automatique : elle doit figurer dans le rapport. La vérification prouve la **cohérence** entre le code et les tests générés, pas la justesse de ces tests.

3. **Le baseline de Chaimae se trompe souvent.** Il prédit parfois un défaut sur du code correct (`wrong_operator` à 0,34). L'explication peut donc décrire une erreur qui n'existe pas. Présente-le comme une limite connue, et le CodeBERT entraîné comme la suite.

4. **Les sources sont des identifiants** (`wrong_operator#0`), pas des titres. L'avatar doit l'afficher tel quel tant que le backend ne renvoie pas le titre.

---

## 6. Contrat avec l'avatar (à envoyer à Halima)

- Connexion : `ws://127.0.0.1:8000/ws`, message `{"type": "submit", "code": "...", "question": "...", "lang": "fr"}`.
- Événements : `status`, `tool_result`, `test_report`, `message`, `fix`, puis `status idle` **toujours en dernier**.
- `message.speech` : à lire à voix haute. `message.display_md` : à afficher, jamais à lire.
- `message.highlight_lines` : lignes à surligner, numérotées à partir de 1.
- `test_report.executed` à `false` : rien n'a été exécuté, ne jamais dire « tests réussis ».
- `fix.skipped: true` : afficher `reason`, pas de diff.
- Routes HTTP de secours (Swagger : `http://127.0.0.1:8000/docs`) : `POST /api/analyze`, `POST /api/chat`, `POST /api/tests/run`, `GET /api/health`.

Le guide côté avatar est dans `avatar/GUIDE_AVATAR.md`.

---

## 7. Go / no-go : valider tout avant de partager

- [ ] `python -m rag.ingest` exécuté après le dernier changement de corpus
- [ ] `ollama list` affiche les deux modèles
- [ ] `python -m pytest -v` : 52 passed, 11 skipped, 0 failed
- [ ] `python -m pytest -m docker -v` : tout passe
- [ ] `RUN_REAL=1 ... test_real_modules.py` : passe (ou skip justifié)
- [ ] `python check_modules.py` : cinq `[OK]`
- [ ] `/api/health` : docker, index et Ollama à `true`, modes `réel`
- [ ] `POST /api/analyze` sur le code de `somme` : `executed: true`, `highlight_lines: [3]`, `fix` non ignoré, verdict avec preuve
- [ ] les quatre cas de robustesse se terminent par `idle`
- [ ] `DEBUG_LLM` est à `0` (ou absent) pour la démo
- [ ] Halima reçoit ce document et `avatar/GUIDE_AVATAR.md`

Quand toutes les cases sont cochées, le backend est prêt à être branché sur l'avatar.


---

## 8. Mise à jour importante : le code de démo et la génération des tests

### Le code de démo était faux à tort
L'ancien code `for i in range(n + 1)` **calcule bien** la somme de 0 à n : `somme(5) = 15`. Il n'y avait donc aucun bug, et le LLM avait raison de faire passer les tests. Le modèle de Chaimae a signalé un faux positif (confiance 0,41), et l'explication a décrit une erreur qui n'existe pas. **N'utilise plus cet ancien code en démo.**

Le code de démo est désormais dans `demo/` :

```python
# demo/somme_bug.py : FAUX selon sa docstring (somme(3) renvoie 3, attendu 6)
def somme(n):
    """Somme des entiers de 0 à n inclus. Exemple : somme(3) renvoie 6."""
    return sum(range(n))
```

La correction attendue est `range(n + 1)` (`demo/somme_fixed.py`). La ligne buguée est la **3**. Un test (`tests/test_demo_code.py`) garantit que ce code est bien faux et que sa version corrigée est juste.

### Pourquoi la docstring est indispensable
Sans spécification écrite, le système ne sait pas ce que la fonction devrait faire : `somme` peut signifier 0 à n, 1 à n, ou 0 à n-1. Les tests générés peuvent alors être justes ou faux selon la chance. **Dans la démo, le code de l'élève doit contenir sa docstring.** Les tests sont écrits à partir de cette spécification.

### Ce qui a changé dans la génération
- Le LLM ne voit plus le corps de la fonction, seulement sa signature et sa docstring. Il ne peut donc plus recopier le bug.
- Si Chaimae signale un défaut mais que les tests passent tous, une génération de plus est tentée. On ne garde que des tests qui échouent réellement.
- Le délai de session passe à 900 s (au lieu de 300 s). Sur CPU, génération de tests (2 min) et explication (1 min) suffisent à dépasser 5 minutes.
- `check_modules.py` utilise le même délai de sandbox que le serveur (30 s).

### Résultat attendu avec le code de démo
Lance `POST /api/analyze` avec le code de `demo/somme_bug.py` et la question « pourquoi le résultat est faux ? ». Attendu :

- `test_report` (premier) : `executed: true`, `failed` ≥ 1 (le test `somme(3) == 6` échoue).
- `message` : `highlight_lines` contient **3**.
- `fix` : `skipped: false`, `diff` qui remplace `range(n)` par `range(n + 1)`.
- `test_report` (second) : `executed: true`, `failed: 0`.
- `message` (verdict) : « les N tests passent », avec la preuve.

Si le premier `test_report` a `failed: 0`, la génération n'a pas détecté le bug : regarde `DEBUG_LLM=1` pour voir les tests produits.

### Limite à écrire dans le rapport
L'explication produite par `llama3.2:3b` peut contenir des erreurs de raisonnement (exemple observé : une condition inventée). La vérification par tests protège la **correction**, pas la **qualité de l'explication**. Présente l'explication comme une aide, dont la validité repose sur les preuves affichées.
