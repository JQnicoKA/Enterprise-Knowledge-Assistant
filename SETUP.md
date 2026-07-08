# ⚙️ Installation & reproduction sur une nouvelle machine

Ce fichier documente **tout** ce qu'il faut pour remonter le projet à l'identique,
y compris la configuration **100 % locale** (Ollama + embeddings sémantiques +
extraction PDF robuste) mise en place pendant le développement.

> 🧠 **Rappel du concept.** Le dépôt Git contient le **code** et la **liste** des
> dépendances — pas les paquets installés, ni les modèles IA, ni les secrets, ni les
> données. Sur une nouvelle machine, tu ré-exécutes donc les installations ci-dessous
> (c'est mécanique et scripté, pas à réinventer).

---

## 0. Prérequis à installer sur la machine

| Outil | Pourquoi | Vérifier |
|-------|----------|----------|
| **Python 3.11+** | le backend | `python3 --version` |
| **Node 20+** | le frontend | `node --version` |
| **Docker Desktop** | Postgres + Redis + Qdrant | `docker info` |
| **Ollama** *(optionnel)* | LLM local | `curl localhost:11434/api/tags` |

---

## 1. Récupérer le code + installer le backend

```bash
git clone <URL_DU_DEPOT> Enterprise-Knowledge-Assistant
cd Enterprise-Knowledge-Assistant

python3 -m venv .venv
# Choisis les extras selon ce que tu veux :
#  - minimal (offline)      : ".[dev]"
#  - + PDF robuste          : ".[dev,pdf]"
#  - + embeddings sémantiques (Ollama/qualité) : ".[dev,ml,pdf]"
.venv/bin/pip install -e ".[dev,ml,pdf]"
```

> ⏳ L'extra `ml` télécharge **torch + sentence-transformers** (quelques centaines de Mo).
> Les versions sont **épinglées** dans `pyproject.toml` (transformers 4.x + numpy 1.x)
> pour éviter les bugs des versions trop récentes — rien à régler à la main.

---

## 2. Installer le frontend

```bash
cd frontend
npm install
cd ..
```

---

## 3. (Optionnel) Ollama pour un LLM 100 % local

```bash
# Installer Ollama : app depuis https://ollama.com/download  (ou `brew install ollama`)
ollama pull llama3.2:3b     # léger/rapide (~2 Go)  — ou `llama3.1` (8B, meilleure qualité)
curl http://localhost:11434/api/tags   # doit répondre du JSON
```

---

## 4. Configurer `.env`

```bash
cp .env.example .env
```

Puis, pour la config **locale de qualité** (Ollama + sémantique), mets dans `.env` :
```bash
EKA_LLM__PROVIDER=ollama
EKA_LLM__MODEL=llama3.2:3b
EKA_LLM__EMBEDDING_PROVIDER=sentence_transformer
```

> Pour un démarrage **minimal hors-ligne** (sans Ollama ni `ml`), laisse simplement
> les valeurs par défaut (`provider=extractive`, `embedding_provider=hashing`).

---

## 5. Démarrer les bases de données + créer le schéma

```bash
make up          # Postgres + Redis + Qdrant (Docker)
make migrate     # crée les tables
```

---

## 6. Lancer l'application

```bash
# Terminal 1 — backend
make run

# Terminal 2 — frontend
cd frontend && npm run dev
```

Ouvre 👉 **http://localhost:3000**, importe un document, pose une question.

---

## 🔁 Commandes utiles

| Commande | Effet |
|----------|-------|
| `make up` / `make down` | démarrer / arrêter les bases (Docker) |
| `make migrate` | appliquer les migrations |
| `make reset` | ⚠️ **effacer toutes les données** et recréer un schéma propre |
| `make run` | backend (dev) sur :8000 |
| `make monitoring` / `make monitoring-down` | Prometheus (:9090) + Grafana (:3001, admin/admin) |
| `make check` | lint + typage + tests |
| `make stack` | tout en Docker (API + front + bases + monitoring) |

> ⚠️ **Changement de moteur d'embeddings** (`hashing` ↔ `sentence_transformer`) : les
> dimensions des vecteurs diffèrent (256 vs 384). Après un tel changement, fais
> `make reset` puis ré-ingère tes documents, sinon Qdrant renverra une erreur de
> dimension.

---

## 📦 Ce qui N'est PAS reproduit automatiquement (à refaire par machine)

- Les paquets Python (`pip install`, étape 1) et Node (`npm install`, étape 2).
- Ollama et son modèle (étape 3).
- Le fichier `.env` (secrets/config — volontairement hors Git) → à recréer (étape 4).
- Les **données** ingérées (tes documents) → à ré-importer via l'UI.

Tout le reste (code, dépendances déclarées, images Docker des bases) est récupéré
automatiquement par `git clone`, `pip install` et `make up`.
