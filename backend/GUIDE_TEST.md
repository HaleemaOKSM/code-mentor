# Backend : installation, branchement et tests

Ce backend relie les trois parties du projet :

- **Chaimae** : `model/defect_model/predict.py` (classe `Detector`) → classification et lignes suspectes
- **Latifa** : `rag/retriever.py`, `rag/mentor.py`, `rag/llm.py` → documentation, explication, LLM Ollama
- **Avatar** : se connecte à `ws://localhost:8000/ws`

Le backend n'a **rien à copier** : il importe `model/` et `rag/` depuis la racine du projet.

---

## 1. Structure attendue

```
projet-fin-module/
├─ backend/          ← ce dossier (Siham)
├─ model/            ← Chaimae (defect_model/models/baseline.joblib présent)
├─ rag/              ← Latifa (corpus présent, index à construire)
└─ avatar/           ← amie (Vite)
```

Extrait `code-mentor-main.zip` dans `projet-fin-module` et remplace le dossier `backend/` vide par celui-ci.

---

## 2. Modes : réel ou mock, module par module

Chaque module peut être remplacé par un faux pour tester les autres. Réglage par variables d'environnement, valeur par défaut `0` (réel) :

| Variable | `0` (défaut) | `1` |
|---|---|---|
| `MOCK_MODEL` | `Detector` de Chaimae | classification fixe (`off_by_one`, ligne 4) |
| `MOCK_RAG` | `retrieve` et `explain` de Latifa | une fiche fixe, explication fixe |
| `MOCK_LLM` | génération de tests et correctifs via Ollama | faux tests (vérifient que la fonction existe), aucun correctif |

Exemple pour tester seulement le modèle de Chaimae, sans Ollama ni index :

```cmd
set MOCK_RAG=1
set MOCK_LLM=1
```

Ces variables se mettent dans le terminal avant de lancer `uvicorn`. Pour les annuler : `set MOCK_RAG=`.

---

## 3. Installation (Windows, cmd)

```cmd
cd "C:\Users\PC\Desktop\BDCCIII-S5\3-Systemes decisionnels\projet-fin-module\backend"
python -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -r requirements.txt
```

Le prompt doit afficher `(.venv)`. Utilise toujours `python -m pip` et `python -m pytest`, jamais `pip` ou `pytest` seuls.

Pour le modèle de Chaimae, la version de scikit-learn compte. Le fichier `baseline.joblib` a été sauvegardé avec **scikit-learn 1.9.1**. Avec une autre version, l'avertissement `InconsistentVersionWarning` apparaît (sans bloquer). Pour l'éviter :

```cmd
python -m pip install scikit-learn==1.9.1
```

---

## 4. Préparer les modules des collègues

### Chaimae
Rien à faire pour le baseline : `model/defect_model/models/baseline.joblib` est dans le dépôt. Pour le modèle CodeBERT (après son entraînement sur Colab), mets le dossier de sortie et pointe dessus :

```cmd
set MODEL_PATH=C:\chemin\vers\models\codebert
```

### Latifa
Deux étapes, **à la racine du projet** (pas dans `backend`) :

```cmd
cd "C:\Users\PC\Desktop\BDCCIII-S5\3-Systemes decisionnels\projet-fin-module"
python -m pip install -r rag\requirements.txt
python -m rag.ingest
```

`rag.ingest` télécharge le modèle d'embeddings E5 (environ 120 Mo) la première fois et crée `rag/store/`. Le dossier `rag/store` manquant est la cause la plus fréquente d'erreur RAG.

Puis le LLM local. Installe **Ollama** depuis ollama.com, puis :

```cmd
ollama pull llama3.2:3b
ollama serve
```

`ollama serve` doit rester ouvert dans un terminal. Si le port est déjà utilisé, Ollama tourne déjà.

---

## 5. Vérifier chaque module avant le serveur

```cmd
cd "...\projet-fin-module\backend"
.venv\Scripts\activate.bat
python check_modules.py
```

Chaque étape affiche `[OK]` ou `[ECHEC]` avec la raison. Lis-le dans cet ordre :

1. **Chaimae classify_defect** : doit donner un `label`, une `confiance` et une liste de `lignes`.
2. **Latifa retrieve** : doit lister des fiches (`off_by_one`, `wrong_condition`, …). Un échec ici signifie souvent que `rag/store` n'existe pas.
3. **Latifa explain** : doit donner une phrase (`speech`), des `highlight_lines` et des `sources`. Un échec ici signifie souvent qu'Ollama n'est pas lancé.
4. **Génération de tests** : doit afficher un fichier pytest.
5. **Sandbox pytest** : doit afficher `executed=True` (Docker requis).

Le script ne s'arrête pas à la première erreur : il te montre tout ce qui marche et tout ce qui ne marche pas.

---

## 6. Construire l'image Docker de la sandbox

Docker Desktop doit être lancé (icône verte), puis :

```cmd
docker info
docker build -t mentor-sandbox sandbox
docker run --rm mentor-sandbox python -m pytest --version
```

Attendu : `pytest 9.x`.

---

## 7. Lancer les tests

Dans l'ordre. Si une couche échoue, corrige-la avant la suivante.

| Commande | Ce qu'elle vérifie | Attendu |
|---|---|---|
| `python -m pytest tests/test_units.py -v` | garde-fou, analyse statique, validation des tests | tous passent, quelques secondes |
| `python -m pytest tests/test_adapters.py -v` | traduction des formats de Chaimae et Latifa (sans leurs modèles) | tous passent |
| `python -m pytest tests/test_ws.py tests/test_api.py -v` | contrat WebSocket et routes HTTP (modules mock) | tous passent |
| `python -m pytest tests/test_robustesse.py -v` | code vide, syntaxe invalide, code énorme, JSON invalide | tous passent (~30 s) |
| `python -m pytest tests/test_sandbox.py tests/test_flow.py -v` | Docker : isolation, timeout, boucle vérifiée par preuve | passent si Docker tourne |
| `set RUN_REAL=1` puis `python -m pytest tests/test_real_modules.py -v` | vrais modules de Chaimae et Latifa | Chaimae passe ; Latifa passe si l'index et Ollama existent |
| `python -m pytest -v` | tout | sans Docker ni modules réels : les tests concernés sont `SKIPPED`, pas en échec |

Un test `SKIPPED` n'est pas un échec. Il indique la dépendance manquante dans la raison affichée. Pour lancer les tests réels, il faut `set RUN_REAL=1` **dans le même terminal**.

Le test `test_flow.py` est le plus important : il vérifie la boucle complète. Le LLM est simulé pour proposer une correction, et le backend n'accepte cette correction que si la re-exécution des tests réussit. C'est la preuve que l'avatar doit afficher.

---

## 8. Lancer le serveur

Un seul serveur, **sans `--reload`** (il redémarrerait à chaque changement dans `.venv`) :

```cmd
uvicorn app:app --port 8000
```

Dans un second terminal (venv activé) :

| Adresse | Résultat attendu |
|---|---|
| `http://127.0.0.1:8000/` | un JSON qui indique les routes (plus de `Not Found`) |
| `http://127.0.0.1:8000/api/health` | `docker`, et l'état de chaque module (`mode`, `file_found`, `index_built`, `ollama`) |
| `http://127.0.0.1:8000/docs` | la documentation interactive |

Test de bout en bout avec le WebSocket :

```cmd
python manual_ws.py
```

Séquence attendue, dans l'ordre : `static_analysis`, `classify`, `docs`, `tests`, `explain`, puis `test_report`, `message`, `fix`, puis `idle`.

---

## 9. Contrat des événements (pour l'avatar)

| Type | Champs | Rôle |
|---|---|---|
| `status` | `state`, `step` | `thinking` pendant le travail, `idle` à la fin : toujours le dernier |
| `tool_result` | `tool`, `data` | résultat intermédiaire (`classify_defect`, `retrieve`) |
| `test_report` | `executed`, `passed`, `failed`, `exit_code`, `log`, `sha256` | preuve d'exécution. `executed: false` = rien n'a tourné |
| `message` | `speech`, `display_md`, `highlight_lines`, `gesture`, `emotion`, `sources` | ce que dit l'avatar |
| `fix` | `patched_code`, `diff`, `skipped?`, `reason?` | correction. `skipped: true` si aucune correction n'est vérifiable |

Règles pour l'avatar :

- lire `speech` à voix haute, afficher `display_md` à l'écran ;
- pointer uniquement les `highlight_lines` ;
- ne jamais annoncer « tests réussis » sans `test_report` avec `executed: true` et `sha256` non vide.

Dans `vite.config.js` de l'avatar, ajoute un proxy vers le backend :

```js
proxy: { '/ws': { target: 'ws://localhost:8000', ws: true }, '/api': 'http://localhost:8000' }
```

---

## 10. Dépannage

| Symptôme | Cause | Solution |
|---|---|---|
| `source` n'est pas reconnu | commande Linux | `.venv\Scripts\activate.bat` |
| `Errno 10048` au lancement | un autre serveur tient le port 8000 | ferme les anciens terminaux, ou `netstat -ano \| findstr :8000` |
| `Reloading...` en boucle | `--reload` surveille `.venv` | lancer sans `--reload` |
| `No module named ...` | mauvais dossier ou venv non activé | `cd backend`, puis `.venv\Scripts\activate.bat` |
| `Docker introuvable` dans un rapport | Docker Desktop éteint | le lancer, attendre l'icône verte |
| `Timeout` sur un test | boucle infinie dans le code testé : le comportement est voulu | le conteneur est tué automatiquement |
| `InconsistentVersionWarning` | version de scikit-learn différente | `python -m pip install scikit-learn==1.9.1` |
| `[ECHEC] Latifa retrieve` | `rag/store` absent | `python -m rag.ingest` à la racine |
| `[ECHEC] Latifa explain` | Ollama éteint ou modèle absent | `ollama serve` puis `ollama pull llama3.2:3b` |
| `Aucun test valide généré` | le LLM n'a pas produit un test correct | normal parfois : relance, ou vérifie Ollama |
| `Tests non exécutés` dans `fix` | Docker absent | voir section 6 |

---

## 11. Points à valider avec l'équipe

Ces points viennent de la lecture du code des autres parties. Ils ne bloquent pas le backend, mais ils changent les résultats.

1. **Libellés des défauts différents.** Chaimae prédit `wrong_comparison`, `wrong_logic`, `wrong_variable`. Latifa attend `wrong_condition`, `missing_none_check`, `mutable_default`, `wrong_return`. Le backend traduit `wrong_comparison` et `wrong_logic` vers `wrong_condition` (dans `adapters.py`). Les autres classes restent sans fiche documentaire. Il faut une seule liste de libellés, partagée. Le fichier `contracts/labels.json` mentionné dans le schéma n'existe pas dans le dépôt.
2. **Le baseline de Chaimae se trompe souvent.** Sur un code correct, il prédit encore un défaut (`wrong_operator`, confiance 0,34). Son README le dit : il étiquette presque tout comme défectueux. L'explication de Latifa peut donc parler d'un bug inexistant. Le backend le reflète honnêtement dans `confidence` et `abstain`. Le vrai correctif est le modèle CodeBERT entraîné.
3. **Les correctifs viennent du LLM.** Un correctif n'est accepté que si les tests générés passent après. Les tests sont eux-mêmes générés par le LLM : un test faux peut donc valider un mauvais correctif. C'est la limite à écrire dans le rapport.
4. **Le modèle par défaut de Latifa est `llama3.2:3b`.** L'avatar utilisait `llama3.2:1b` : il est trop faible pour écrire des tests corrects. Adopte le même modèle partout.

---

## 12. Checklist avant la démo

- [ ] `python check_modules.py` : Chaimae, Latifa (retrieve et explain), génération de tests et sandbox en `[OK]`
- [ ] `python -m pytest -v` : tout passe, sauf les tests `SKIPPED` dont la raison est acceptée
- [ ] `set RUN_REAL=1` puis `python -m pytest tests/test_real_modules.py -v` : passe
- [ ] `/api/health` : `docker: true`, `index_built: true`, `ollama: true`
- [ ] `python manual_ws.py` : finit par `idle`, avec un `test_report` `executed: true` et un `sha256`
- [ ] L'avatar se connecte à `ws://localhost:8000/ws`
