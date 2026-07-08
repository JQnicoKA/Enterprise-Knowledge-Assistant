# 📖 Guide complet — Enterprise Knowledge Assistant (EKA)

> Ce guide est fait pour **comprendre l'intégralité du projet**, même sans être expert.
> On part des concepts, puis on descend progressivement dans le code. Prends ton temps,
> chaque section est autonome.

---

## Table des matières

1. [C'est quoi ce projet, en une phrase](#1-cest-quoi-ce-projet-en-une-phrase)
2. [Les concepts à connaître (expliqués simplement)](#2-les-concepts-à-connaître-expliqués-simplement)
3. [La grande idée : la Clean Architecture](#3-la-grande-idée--la-clean-architecture)
4. [Arborescence du dépôt, commentée](#4-arborescence-du-dépôt-commentée)
5. [Les couches du code, une par une](#5-les-couches-du-code-une-par-une)
6. [Le pipeline d'ingestion (ajouter du savoir)](#6-le-pipeline-dingestion-ajouter-du-savoir)
7. [Le pipeline RAG (poser une question)](#7-le-pipeline-rag-poser-une-question)
8. [Tour des adaptateurs d'infrastructure](#8-tour-des-adaptateurs-dinfrastructure)
9. [L'API HTTP et la sécurité](#9-lapi-http-et-la-sécurité)
10. [Le "composition root" : là où tout se branche](#10-le-composition-root--là-où-tout-se-branche)
11. [Observabilité (métriques)](#11-observabilité-métriques)
12. [Évaluation de la qualité](#12-évaluation-de-la-qualité)
13. [Le frontend](#13-le-frontend)
14. [Configuration (les réglages)](#14-configuration-les-réglages)
15. [Les tests : stratégie et exécution](#15-les-tests--stratégie-et-exécution)
16. [Le "mode hors-ligne" : pourquoi tout tourne sans clé](#16-le-mode-hors-ligne--pourquoi-tout-tourne-sans-clé)
17. [Déploiement](#17-déploiement)
18. [Parcours guidé : "je veux lire le code"](#18-parcours-guidé--je-veux-lire-le-code)
19. [Glossaire](#19-glossaire)
20. [FAQ](#20-faq)

---

## 1. C'est quoi ce projet, en une phrase

**EKA est un moteur de questions/réponses branché sur *tes* documents.**

Tu lui donnes des documents (PDF, pages web, dépôts GitHub…). Ensuite tu poses une
question en langage naturel, et il te répond **en s'appuyant uniquement sur ces
documents**, en **citant ses sources**.

> 🧠 **Analogie.** Un chatbot classique (type LLM seul) répond "de mémoire" : il peut
> inventer (on dit *halluciner*). EKA, c'est un étudiant à qui on autorise **d'ouvrir
> ses notes** avant de répondre. Il cherche les bons passages, puis rédige une réponse
> à partir de ce qu'il a trouvé, en indiquant la page. C'est ça, le **RAG**.

Ce n'est pas une démo : c'est une **plateforme de niveau production** — architecture
propre, tests, sécurité, monitoring, déploiement Kubernetes. Le tout est **exécutable
hors-ligne** (sans clé d'API, sans Docker) pour apprendre et développer facilement.

---

## 2. Les concepts à connaître (expliqués simplement)

### RAG (Retrieval-Augmented Generation)

Trois mots, trois étapes :
- **Retrieval** (récupération) : retrouver, dans tes documents, les passages utiles à
  la question.
- **Augmented** (augmenté) : on *augmente* la question avec ces passages (le "contexte").
- **Generation** (génération) : un LLM rédige la réponse à partir de ce contexte.

### Embedding (vecteur sémantique)

Un **embedding** transforme un texte en une **liste de nombres** (un *vecteur*, ex.
384 nombres). L'astuce : deux textes de sens proche ont des vecteurs proches.

> 🧭 **Analogie.** Imagine une carte où chaque texte est un point. "capitale de la
> France" et "Paris est la capitale française" tombent au même endroit ; "recette de
> banane" est à l'autre bout de la carte. Chercher devient : "quels points sont proches
> de ma question ?".

### Base vectorielle (vector database)

Une base de données spécialisée pour **stocker des vecteurs** et retrouver très vite
les plus proches d'un vecteur donné. Ici : **Qdrant**.

### Recherche lexicale (BM25)

La recherche "à l'ancienne" par **mots-clés** : elle compte les mots communs entre la
question et un document (avec des pondérations intelligentes). Excellente quand un mot
exact compte (un identifiant, un nom propre).

### Recherche hybride + RRF

On combine **vectoriel** (sens) et **BM25** (mots exacts) : c'est la **recherche
hybride**. Pour fusionner les deux classements, on utilise **RRF** (Reciprocal Rank
Fusion) : plutôt que d'additionner des scores incomparables, on additionne des
**rangs** (1er, 2e, 3e…). Robuste et standard.

### Reranking (re-classement)

Après avoir récupéré ~10 candidats, un **reranker** les réordonne finement selon leur
pertinence réelle pour *cette* question, et on garde le top 2-3. C'est l'étape
"qualité" avant de générer.

### LLM (Large Language Model)

Le modèle qui **rédige** la réponse (OpenAI, Claude/Anthropic, Ollama…). Dans EKA il ne
répond **que** à partir du contexte fourni, et doit **citer** ses sources (`[1]`, `[2]`).

### Chunking (découpage)

Un gros document est découpé en **morceaux** (*chunks*) de taille raisonnable, car on
ne peut pas (et ne veut pas) donner 300 pages au LLM. Chaque chunk est embeddé et
indexé séparément.

---

## 3. La grande idée : la Clean Architecture

C'est **le** principe d'organisation du code. Retiens une seule règle :

> **La règle de dépendance : le code pointe toujours vers l'intérieur.**
> Le cœur métier ne connaît personne ; les détails techniques (base de données,
> frameworks) sont à l'extérieur et dépendent du cœur — jamais l'inverse.

On a **4 couches** (comme des poupées russes) :

```mermaid
flowchart TD
    subgraph API["api — couche HTTP (FastAPI)"]
      R[Routers/endpoints]
      C[Composition root]
    end
    subgraph APP["application — cas d'usage"]
      UC[AskQuestion, IngestDocument, IndexDocument]
    end
    subgraph DOM["domain — cœur métier (aucun framework)"]
      E[Entités & value objects]
      P[Ports = interfaces]
    end
    subgraph INFRA["infrastructure — adaptateurs techniques"]
      DB[(PostgreSQL)]
      VS[(Qdrant)]
      CA[(Redis)]
      LLM[LLM providers]
      LO[Loaders PDF/Web/…]
    end
    CORE["core — transverse (config, logging, erreurs)"]

    API --> APP --> DOM
    INFRA -. implémente les ports .-> P
    API -. utilise .-> CORE
    APP -. utilise .-> CORE
    INFRA -. utilise .-> CORE
```

### Ports & Adapters (le point clé à comprendre)

- Un **port** est une **interface** (un contrat) définie dans le `domain`. Exemple :
  "un `LLM` doit savoir `generate(prompt) -> réponse`". Le port ne dit **pas comment**.
- Un **adaptateur** est une **implémentation concrète** de ce contrat, dans
  l'`infrastructure`. Exemple : `OpenAILLM`, `OllamaLLM`, `AnthropicLLM`, `ExtractiveLLM`.

> 🔌 **Analogie.** Le port, c'est la **prise électrique murale** (une forme standard).
> L'adaptateur, c'est l'appareil qu'on branche dessus. Ton grille-pain ne sait pas
> quelle centrale produit l'électricité — il a juste besoin d'une prise conforme.
> Ici, le cas d'usage `AskQuestion` ne sait pas s'il parle à OpenAI ou à un stub
> hors-ligne : il parle au **port `LLM`**. On peut **changer l'appareil sans toucher au
> mur**.

**Pourquoi c'est génial ?**
1. On peut **tester** sans vraie base ni vraie IA (on branche des faux = *fakes*).
2. On peut **remplacer** une techno (passer d'OpenAI à Claude) **sans toucher** au
   métier.
3. Le **cœur** reste stable même si les technos autour changent.

Les ports vivent dans `src/eka/domain/ports/` :
`llm.py`, `embedder.py`, `vector_store.py`, `retriever.py`, `reranker.py`,
`repositories.py`, `cache.py`, `chunker.py`, `loader.py`, `chunk_provider.py`.

---

## 4. Arborescence du dépôt, commentée

```
Enterprise-Knowledge-Assistant/
├── src/eka/                  ← LE BACKEND Python (le cœur du projet)
│   ├── core/                 ← transverse : config, logging, exceptions
│   ├── domain/               ← cœur métier PUR (aucun framework)
│   │   ├── entities.py       ← objets avec identité (Document, Chunk, Answer…)
│   │   ├── value_objects.py  ← objets immuables (Embedding, Citation, IDs…)
│   │   ├── services.py       ← logique pure (construction du contexte, confiance)
│   │   ├── ingestion/        ← nettoyage + découpage (pur)
│   │   └── ports/            ← LES INTERFACES (contrats)
│   ├── application/          ← cas d'usage (orchestration)
│   │   └── use_cases/        ← AskQuestion, IngestDocument, IndexDocument
│   ├── infrastructure/       ← adaptateurs concrets (implémentent les ports)
│   │   ├── database/         ← PostgreSQL (SQLAlchemy)
│   │   ├── repositories/     ← stockage des documents
│   │   ├── cache/            ← Redis + cache mémoire
│   │   ├── loaders/          ← PDF, DOCX, Markdown, Web, GitHub
│   │   ├── embeddings/       ← Hashing (offline) + Sentence-Transformers
│   │   ├── vector_store/     ← Qdrant
│   │   ├── retrieval/        ← vector, BM25, hybride, reranking
│   │   └── llm/              ← OpenAI, Anthropic, Ollama, Extractive (offline)
│   ├── observability/        ← métriques Prometheus + décorateurs "metered"
│   ├── evaluation/           ← mesure de la qualité (Ragas-like)
│   ├── api/                  ← FastAPI : app, endpoints, sécurité, container
│   └── main.py               ← point d'entrée (uvicorn)
├── tests/                    ← tests unitaires + intégration (+ fakes réutilisables)
├── migrations/               ← migrations de base de données (Alembic)
├── frontend/                 ← l'interface Next.js (React + Tailwind + TypeScript)
├── monitoring/               ← config Prometheus + dashboard Grafana
├── evaluation/               ← jeu de données d'exemple + README
├── deploy/                   ← Kubernetes (k8s/) + Helm (helm/)
├── docker/                   ← entrypoint de l'image API
├── Dockerfile                ← image de l'API
├── docker-compose.yml        ← stack locale (infra + app + monitoring)
├── pyproject.toml            ← dépendances + config outils (ruff, mypy, pytest)
└── docs/                     ← architecture.md, deployment.md
```

---

## 5. Les couches du code, une par une

### 5.1 `core` — les préoccupations transverses

Ce que tout le monde utilise, sans que ça appartienne au métier.

- **`config.py`** — *tous* les réglages, validés au démarrage.
  On utilise `pydantic-settings` : chaque réglage vient d'une **variable
  d'environnement**. Les réglages sont regroupés (`postgres`, `redis`, `qdrant`,
  `llm`, `security`). Exemple : `EKA_POSTGRES__HOST=db`. Si un réglage est invalide,
  l'appli **refuse de démarrer** (principe *fail-fast*). Objet `Settings` unique et
  mis en cache via `get_settings()`.
- **`logging.py`** — logs **structurés** (structlog). En prod : du **JSON** (une ligne
  = un événement, facile à ingérer). En dev : lisible en couleur. Un `request_id` est
  automatiquement ajouté à chaque ligne d'une même requête (traçabilité).
- **`exceptions.py`** — une **hiérarchie d'erreurs** métier (`EKAError` → `NotFoundError`,
  `ValidationError`, `AuthenticationError`…). Chaque erreur porte un `code` stable et
  un `http_status`. L'API sait ainsi transformer **n'importe quelle** erreur en une
  réponse JSON cohérente.

### 5.2 `domain` — le cœur métier (le plus important)

**Aucun import de framework ici.** Que du Python standard (`dataclasses`). C'est ce qui
rend le métier durable et testable.

- **Value objects** (`value_objects.py`) — objets **immuables**, comparés par valeur :
  `DocumentId`, `ChunkId`, `Embedding` (le vecteur), `DocumentMetadata`, `Citation`
  (avec son marqueur `[n]`), `TokenUsage` (tokens + coût), les enums `SourceType`,
  `DocumentStatus`.
- **Entités** (`entities.py`) — objets **avec identité et cycle de vie** :
  - `Document` : la *racine d'agrégat*. Il possède ses `Chunk` et **impose des règles**
    (machine à états `PENDING → PROCESSING → INDEXED/FAILED` ; on ne peut pas passer
    directement de PENDING à INDEXED).
  - `Chunk`, `Query`, `ScoredChunk` (un chunk + un score), `Answer` (texte + citations
    + confiance + latence + coût).
- **Services** (`services.py`) — logique **pure** : `ContextBuilder` (assemble les
  chunks en un contexte numéroté `[1] … [2] …`), `estimate_confidence`,
  `invalid_citation_markers` (détecte une citation `[5]` qui n'existe pas).
- **Ingestion** (`ingestion/`) — `TextCleaner` (nettoyage) et
  `RecursiveCharacterChunker` (découpage intelligent) — voir §6.
- **Ports** (`ports/`) — les **contrats** (voir §3).

### 5.3 `application` — les cas d'usage (orchestration)

Un **cas d'usage** = un scénario métier complet. Il **orchestre** les ports, sans
connaître les technos concrètes.

- `AskQuestionUseCase` — le pipeline RAG (voir §7).
- `IngestDocumentUseCase` — charge → nettoie → découpe → crée le `Document` (voir §6).
- `IndexDocumentUseCase` — embedde les chunks → les envoie dans Qdrant → marque
  `INDEXED`.

Autour : `dto.py` (objets d'entrée), `prompts.py` (le prompt système anti-hallucination
qui impose les citations), `serialization.py` (sérialiser une `Answer` pour le cache).

### 5.4 `infrastructure` — les adaptateurs

Les **implémentations concrètes** des ports. C'est là que vivent SQLAlchemy, Qdrant,
httpx, pypdf, etc. Chaque sous-dossier = une famille d'adaptateurs (voir §8).

### 5.5 `api` — la livraison HTTP

FastAPI : l'`app`, les `routers` (endpoints), la sécurité, et surtout le **container**
(composition root) qui **assemble tout** (voir §10).

---

## 6. Le pipeline d'ingestion (ajouter du savoir)

**But :** transformer une source brute (fichier, URL…) en chunks **indexés et
recherchables**.

```mermaid
flowchart LR
    S[Source: PDF / DOCX / MD / Web / GitHub] --> L[Loader]
    L --> RAW[Texte brut + métadonnées]
    RAW --> CL[TextCleaner<br/>nettoyage]
    CL --> CH[Chunker<br/>découpage + overlap]
    CH --> DOC[Document + Chunks<br/>statut PENDING]
    DOC --> REPO[(PostgreSQL)]
    DOC --> EMB[Embedder]
    EMB --> QD[(Qdrant)]
    DOC --> IDX[statut INDEXED]
```

**Étape par étape (avec les fichiers) :**

1. **Chargement** — un `DocumentLoader` (dans `infrastructure/loaders/`) lit la source
   et produit un `RawDocument` (texte + métadonnées). Le `LoaderRegistry` choisit le bon
   loader selon le type (`markdown` → `MarkdownLoader`, `web` → `WebLoader`, etc.).
2. **Nettoyage** — `TextCleaner` (`domain/ingestion/cleaning.py`) normalise le texte
   (Unicode, fins de ligne, caractères de contrôle) **sans casser l'indentation** (utile
   pour du code source).
3. **Découpage** — `RecursiveCharacterChunker` (`domain/ingestion/chunking.py`) coupe le
   texte en morceaux d'environ 1000 caractères, **aux frontières naturelles**
   (paragraphe, phrase, mot) avec un **overlap** (chevauchement) pour ne pas perdre le
   contexte entre deux chunks. Chaque chunk garde ses **offsets exacts** (position dans
   le texte) → ce qui fiabilise les citations plus tard.
4. **Construction du `Document`** — `IngestDocumentUseCase` crée l'entité `Document`
   (statut `PENDING`) et ses `Chunk`, puis les **persiste** via le port
   `DocumentRepository` (→ PostgreSQL).
5. **Indexation** — `IndexDocumentUseCase` :
   - passe le document en `PROCESSING`,
   - calcule les **embeddings** des chunks (port `Embedder`),
   - les **upsert** dans Qdrant (port `VectorStore`),
   - passe le document en `INDEXED` (ou `FAILED` en cas d'erreur).
6. **Rafraîchissement BM25** — l'index lexical est reconstruit à partir du repository.

Côté HTTP, tout ça est déclenché par `POST /documents` (JSON) ou
`POST /documents/upload` (fichier) — l'orchestration ingestion+indexation vit dans
`Container.ingest_and_index()`.

---

## 7. Le pipeline RAG (poser une question)

**But :** transformer une question en réponse **fondée et citée**.

```mermaid
flowchart LR
    Q[Question] --> EMBQ[Embedding de la question]
    Q --> BM[BM25 lexical]
    EMBQ --> VEC[Recherche vectorielle Qdrant]
    VEC --> HY[Fusion hybride RRF]
    BM --> HY
    HY --> RR[Reranking]
    RR --> CTX[Construction du contexte<br/>1..n avec sources]
    CTX --> LLM[LLM génère la réponse]
    LLM --> ANS[Réponse + citations + confiance + latence + coût]
```

**Étape par étape** (tout est dans `AskQuestionUseCase`,
`application/use_cases/ask_question.py`) :

1. **Cache ?** Si un cache est branché (Redis), on regarde si cette question (+ ses
   paramètres) a déjà une réponse. Si oui → on la renvoie immédiatement.
2. **Retrieval** — le `HybridRetriever` lance **en parallèle** :
   - le `VectorRetriever` : embedde la question, interroge Qdrant (sens) ;
   - le `BM25Retriever` : recherche par mots-clés (exactitude) ;
   puis **fusionne** les deux classements avec **RRF**.
3. **Reranking** — le `Reranker` (par défaut `LexicalReranker`, offline) réordonne les
   candidats et on garde le top `final_k`.
4. **Contexte** — `ContextBuilder` assemble les meilleurs chunks en un bloc numéroté
   `[1] (source: …) …` et fabrique la liste des `Citation`.
5. **Génération** — le port `LLM` reçoit le **prompt système** (interdit d'inventer,
   obligation de citer) + le contexte + la question, et rédige la réponse.
6. **Validation des citations** — on repère les `[n]` qui ne correspondent à aucune
   source (hallucination) → log d'alerte.
7. **Réponse** — on renvoie une `Answer` : texte, **citations**, **score de confiance**,
   **temps de réponse**, modèle, **coût** (tokens). Et on met en cache.

Déclenché par `POST /ask`.

> 💡 **Point clé de conception.** `AskQuestionUseCase` ne connaît **ni Qdrant, ni
> OpenAI**. Il ne parle qu'aux ports `Retriever`, `Reranker`, `LLM`. C'est le
> *composition root* (§10) qui décide quelles implémentations brancher. C'est
> exactement pour ça qu'on peut tout faire tourner **hors-ligne en test**.

---

## 8. Tour des adaptateurs d'infrastructure

Chaque adaptateur **implémente un port** du domaine.

| Dossier | Port implémenté | Implémentations | À retenir |
|---|---|---|---|
| `database/` + `repositories/` | `DocumentRepository` | `SqlAlchemyDocumentRepository` | PostgreSQL async ; les modèles ORM sont **séparés** du domaine (conversion via `mappers.py`). |
| `cache/` | `Cache` | `RedisCache`, `InMemoryCache` | Cache des réponses ; `InMemoryCache` sert en test/offline. |
| `loaders/` | `DocumentLoader` | `Pdf`, `Docx`, `Markdown`, `Web`, `Github`, `LoaderRegistry` | Le réseau (Web/GitHub) passe par une interface `HttpClient` → testable **hors-ligne**. |
| `embeddings/` | `Embedder` | `HashingEmbedder` (offline), `SentenceTransformerEmbedder` (extra `ml`) | Le hashing permet de tourner **sans télécharger de modèle**. |
| `vector_store/` | `VectorStore` | `QdrantVectorStore` | Mode `in_memory()` pour les tests ; le *payload* Qdrant contient tout pour reconstruire une citation. |
| `retrieval/` | `Retriever`, `Reranker`, `ChunkProvider` | `Vector`, `BM25`, `Hybrid`, `LexicalReranker`, `CrossEncoderReranker` | BM25 est un vrai Okapi BM25 en Python pur. |
| `llm/` | `LLM` | `OpenAILLM`, `AnthropicLLM`, `OllamaLLM`, `ExtractiveLLM` | `create_llm(settings)` choisit selon `EKA_LLM__PROVIDER`. |

**Deux idées récurrentes :**
- **Injection de client** — les adaptateurs "cloud" (OpenAI, Anthropic) acceptent un
  `client` injecté → en test on passe un **faux client** et tout se teste **sans SDK,
  sans clé, sans réseau**.
- **Séparation ORM ↔ domaine** — le `Document` du métier n'est pas la table SQL. On
  convertit dans les deux sens (`mappers.py`) pour que le domaine reste **pur**.

---

## 9. L'API HTTP et la sécurité

FastAPI, sous le préfixe `/api/v1`.

| Endpoint | Rôle |
|---|---|
| `POST /ask` | Poser une question (pipeline RAG) |
| `POST /documents` | Ingérer une source URL (web/github) ou du texte |
| `POST /documents/upload` | Ingérer un fichier (PDF/DOCX/MD) |
| `GET /documents` | Lister les documents |
| `GET /documents/{id}` | Détail d'un document |
| `DELETE /documents/{id}` | Supprimer (DB + vecteurs) |
| `POST /documents/{id}/reindex` | Ré-indexer un document |
| `POST /reindex` | Reconstruire l'index lexical (BM25) |
| `GET /health` | Liveness (le process répond) |
| `GET /health/ready` | Readiness (DB/Redis/Qdrant joignables → 200/503) |
| `GET /metrics` | Métriques Prometheus |

**Mécanique interne :**
- **Middleware** (`api/middleware.py`) : ajoute un `X-Request-ID`, mesure le temps de
  réponse, émet un log d'accès et enregistre les **métriques HTTP**.
- **Gestion d'erreurs** (`api/errors.py`) : toute erreur devient une **enveloppe JSON**
  cohérente `{code, message, details, request_id}`.
- **Schémas** (`api/models.py`) : les objets d'entrée/sortie (Pydantic) + les
  *mappers* domaine → réponse HTTP.

**Sécurité** (`api/security.py` + `api/deps.py`) :
- **Clé API** : si `EKA_SECURITY__API_KEYS` contient des clés, il faut envoyer l'en-tête
  `X-API-Key`. Si la liste est **vide → auth désactivée** (pratique en local).
- **Rate limiting** : `EKA_SECURITY__RATE_LIMIT_PER_MINUTE` limite le nombre de requêtes
  par clé/IP (fenêtre glissante). `0 → désactivé`.
- `/health` et `/metrics` ne sont **pas** protégés.

---

## 10. Le "composition root" : là où tout se branche

C'est **le seul endroit** où l'on choisit les implémentations concrètes.
Fichier : `src/eka/api/container.py`.

Le `Container` :
1. construit les adaptateurs (`create_database`, `RedisCache`, `create_embedder`,
   `QdrantVectorStore`, `create_llm`…),
2. les **emballe dans des décorateurs de métriques** (`MeteredEmbedder`, `MeteredLLM`…),
3. assemble les **retrievers** (Vector + BM25 → Hybrid) et les **cas d'usage**,
4. gère le cycle de vie (`startup`/`shutdown`) et la **santé** (`health()`).

Deux façons de le construire :
- `Container.from_settings(settings)` → **production** (vraies technos).
- `build_test_container(...)` (dans `tests/support/`) → **test** (SQLite en mémoire,
  Qdrant `:memory:`, cache mémoire, LLM `extractive`).

> 🧩 **C'est LE point qui rend l'architecture concrète.** Les endpoints ne dépendent que
> du `Container` (via `api/deps.py`). Changer une techno = changer une ligne dans le
> composition root, **sans toucher** aux cas d'usage ni au domaine.

---

## 11. Observabilité (métriques)

Package `src/eka/observability/`.

- **`metrics.py`** définit les compteurs/histogrammes **Prometheus** : nombre de
  requêtes HTTP + latence, questions posées, erreurs par code, temps d'**embedding**,
  de **retrieval**, de **LLM**, **tokens** et **coût** LLM, ingestion. (CPU/mémoire
  viennent gratuitement des collecteurs par défaut, sous Linux.)
- **`metered.py`** contient des **décorateurs** (`MeteredEmbedder`, `MeteredRetriever`,
  `MeteredVectorStore`, `MeteredLLM`) qui **implémentent les mêmes ports** et mesurent
  le temps/coût **autour** de l'appel réel.

> 🎯 **Pourquoi des décorateurs ?** Pour ne **pas** polluer le domaine avec Prometheus.
> Le métier reste pur ; la mesure est ajoutée "par-dessus", au composition root. C'est
> le *Decorator pattern* au service de l'observabilité.

`GET /metrics` expose tout ça. Dossier `monitoring/` : config Prometheus + **dashboard
Grafana** (JSON) prêt à l'emploi.

---

## 12. Évaluation de la qualité

Package `src/eka/evaluation/`. Comment savoir si le RAG répond **bien** ?

Métriques (heuristiques, déterministes, **sans LLM juge** → tournent hors-ligne) :
- **answer_relevancy** : la réponse est-elle *dans le sujet* de la question ?
- **faithfulness** : la réponse est-elle *ancrée* dans le contexte récupéré (pas
  d'invention) ?
- **context_precision** : les passages récupérés sont-ils pertinents ? *(nécessite une
  réponse de référence)*
- **context_recall** : le contexte couvre-t-il la bonne réponse ?
- **latency_ms** et **cost_usd_total**.

Le `RagEvaluator` exécute un **jeu de données** de questions, calcule ces scores et
produit un **rapport** (`JSON`, `Markdown`, et un mini **dashboard HTML**). CLI :
`python -m eka.evaluation --dataset evaluation/sample_dataset.json --output ./eval-out`.

> Les fonctions de métriques ont une **signature commune** → on peut brancher un backend
> **Ragas/DeepEval** (LLM-as-judge) plus fidèle via l'extra `eval`, sans changer le
> runner.

---

## 13. Le frontend

Dossier `frontend/` — **Next.js 14 (App Router) + React + Tailwind + TypeScript**.

- **`src/lib/`** : `types.ts` (copie des modèles du backend) et `api.ts` (**le seul**
  point d'accès à l'API, typé). Toute l'UI passe par là.
- **Chat** (`ChatPanel` + hook `useChat`) : envoie à `/ask`, affiche la réponse avec
  **citations `[n]`**, **score de confiance**, **temps de réponse**, modèle, coût.
  Historique conservé dans le navigateur (localStorage).
- **Upload** (`UploadPanel`) : fichier, texte/markdown, ou URL (web/github).
- **Admin** (`/admin`) : liste des documents, suppression, réindexation.

Configuration : `NEXT_PUBLIC_API_BASE_URL` (URL du backend) et `NEXT_PUBLIC_API_KEY`
(optionnelle → en-tête `X-API-Key`).

```bash
cd frontend && npm install && npm run dev   # http://localhost:3000
```

---

## 14. Configuration (les réglages)

Tout passe par des **variables d'environnement** préfixées `EKA_`. Les groupes
imbriqués utilisent `__`. Copie `.env.example` en `.env`.

| Variable | Rôle | Défaut |
|---|---|---|
| `EKA_ENVIRONMENT` | local/dev/staging/prod/test | `local` |
| `EKA_LLM__PROVIDER` | `extractive`/`openai`/`anthropic`/`ollama` | `extractive` |
| `EKA_LLM__MODEL` | modèle (ex. `gpt-4o-mini`, `claude-opus-4-8`) | `gpt-4o-mini` |
| `EKA_LLM__EMBEDDING_PROVIDER` | `hashing`/`sentence_transformer` | `hashing` |
| `EKA_POSTGRES__HOST` / `__PASSWORD` | base de données | `localhost` / `eka` |
| `EKA_QDRANT__HOST` | base vectorielle | `localhost` |
| `EKA_REDIS__HOST` | cache | `localhost` |
| `EKA_SECURITY__API_KEYS` | liste JSON de clés (vide = ouvert) | `[]` |
| `EKA_SECURITY__RATE_LIMIT_PER_MINUTE` | limite (0 = off) | `0` |

Le fichier central : `src/eka/core/config.py`. **Un réglage invalide empêche le
démarrage** (fail-fast).

---

## 15. Les tests : stratégie et exécution

- **Tests unitaires** (`tests/unit/`) : une brique isolée (une fonction, une entité).
- **Tests d'intégration** (`tests/integration/`) : plusieurs briques ensemble (repo +
  DB, pipeline RAG complet, endpoints HTTP).
- **`tests/support/`** : des **fakes** réutilisables (faux LLM, faux retriever, faux
  cache, faux client HTTP…) + des **factories** (créer un `Chunk`/`Document` en 1 ligne)
  + `build_test_container` (le composition root de test).

Commandes :
```bash
make check        # ruff (lint) + mypy (typage) + pytest (tests + couverture)
make test         # juste les tests
.venv/bin/pytest tests/unit/domain -q   # un sous-ensemble
```

> **Stratégie DB** : les tests repository tournent sur **SQLite en mémoire** en local
> (rapide, sans Docker) et sur un **vrai PostgreSQL en CI** — *mêmes tests*, bascule via
> la variable `EKA_TEST_DATABASE_URL`.

---

## 16. Le "mode hors-ligne" : pourquoi tout tourne sans clé

C'est une décision de conception forte : **tout le pipeline RAG fonctionne sans réseau,
sans clé d'API, sans Docker**. Comment ?

| Besoin | Implémentation offline | Implémentation prod |
|---|---|---|
| LLM | `ExtractiveLLM` (renvoie le meilleur passage, cité `[1]`) | OpenAI / Anthropic / Ollama |
| Embeddings | `HashingEmbedder` (déterministe, stdlib) | Sentence-Transformers |
| Base vectorielle | Qdrant `:memory:` | Qdrant serveur |
| Base SQL | SQLite en mémoire | PostgreSQL |
| Cache | `InMemoryCache` | Redis |

Grâce aux **ports**, ces implémentations sont **interchangeables**. C'est pour ça que
tu peux lancer `make run` sur ta machine (Python 3.11, sans Docker) et que les 170 tests
passent en quelques secondes. Le provider par défaut est `extractive`.

---

## 17. Déploiement

Tout est containerisé. Détails dans `docs/deployment.md` et `deploy/README.md`.

- **Images Docker** : API (`Dockerfile`, multi-stage, non-root, applique les migrations
  au démarrage) + Frontend (`frontend/Dockerfile`, Next.js *standalone*).
- **Docker Compose** : `make stack` lance infra + API + frontend + Prometheus/Grafana
  (via *profiles*).
- **Kubernetes** (`deploy/k8s/`) : ConfigMap, Secret, **Job de migration**, deployments,
  services, **HPA** (autoscaling CPU), Ingress, sondes `/health` & `/health/ready`.
- **Helm** (`deploy/helm/eka/`) : la version paramétrée (migrations en *hook*, autoscaling,
  ingress, secrets).
- **CI/CD** (GitHub Actions) : `ci.yml` (backend lint/types/tests sur PostgreSQL +
  frontend lint/build + `helm lint`) et `release.yml` (build & push des images vers GHCR
  sur tag `v*`, puis `helm upgrade`).

Flux de release :
```mermaid
flowchart LR
    tag[git tag v*] --> ci[CI verte] --> build[build images] --> ghcr[(GHCR)] --> helm[helm upgrade] --> k8s[(Kubernetes)]
```

---

## 18. Parcours guidé : "je veux lire TOUT le code"

Cette section liste **chaque fichier de code du projet**, dans un **ordre de lecture
optimal**. Le principe directeur : **on lit toujours le contrat avant l'implémentation,
et le cœur pur avant la plomberie technique** (c'est la règle de dépendance de la Clean
Architecture appliquée à la lecture).

Le parcours est découpé en **21 sessions** courtes. Fais-en une ou deux par jour, dans
l'ordre. Pour chaque fichier : *ce que c'est* + *ce qu'il faut y regarder*.

> 📝 **Conventions de lecture**
> - Les `__init__.py` ne font (presque) que **ré-exporter** des symboles du package :
>   survole-les, ils te montrent "l'API publique" du dossier.
> - Astuce éditeur : `chemin:ligne` est souvent cliquable. Ouvre un **port**, puis saute
>   vers ses **implémentations**.
> - Ne cherche pas à tout retenir : vise à savoir **où** se trouve chaque responsabilité.

---

### 🧭 Session 0 — Orientation (le tour du propriétaire)

But : voir les frontières et le point d'entrée avant de plonger.

1. `pyproject.toml` — la carte d'identité : dépendances, extras (`ml`, `openai`,
   `anthropic`, `eval`), et la config des outils (`ruff`, `mypy`, `pytest`). Repère les
   sections `[project.dependencies]` et `[project.optional-dependencies]`.
2. `src/eka/__init__.py` — juste la version et la docstring qui décrit les couches.
3. `src/eka/main.py` — le point d'entrée. `app = create_app()` (l'objet ASGI) et
   `main()` (lance uvicorn). Court : lis-le en entier.

Après cette session : tu sais *comment* l'appli démarre et *où* sont les dépendances.

---

### ⚙️ Session 1 — `core` : les fondations transverses

But : comprendre config, logs et erreurs — utilisés partout ensuite.

4. `src/eka/core/exceptions.py` — la **hiérarchie d'erreurs** (`EKAError` et ses
   enfants). Note le `code` et le `http_status` sur chaque classe : c'est ce qui rend les
   réponses d'erreur cohérentes.
5. `src/eka/core/config.py` — **le fichier de réglages** (`Settings`, groupes
   `PostgresSettings`, `RedisSettings`, `QdrantSettings`, `LLMSettings`,
   `SecuritySettings`). Regarde comment `get_settings()` est mis en cache, et comment les
   secrets (`SecretStr`) et les DSN (`dsn`) sont construits.
6. `src/eka/core/logging.py` — logs structurés (structlog). Retiens : `get_logger()` et
   le fait que le `request_id` se propage via `contextvars`.
7. `src/eka/core/__init__.py` — ré-exports.

---

### 💎 Session 2 — `domain` : les objets de base (value objects)

But : le vocabulaire du métier. **Aucun framework ici.**

8. `src/eka/domain/value_objects.py` — objets **immuables** : `DocumentId`, `ChunkId`,
   `Embedding` (le vecteur + sa `dimension`), `ChunkLocation`, `DocumentMetadata`,
   `TokenUsage` (tokens + coût), `Citation` (avec son `marker` `[n]`), et les enums
   `SourceType`, `DocumentStatus`, `RetrievalMethod`. Regarde les `__post_init__` : ils
   **valident** les invariants (ex. un embedding non vide).
9. `src/eka/domain/exceptions.py` — erreurs spécifiques au domaine
   (`EmptyContentError`, `InvalidStateTransitionError`, `DocumentNotFoundError`) qui
   héritent de celles de `core`.

---

### 🧱 Session 3 — `domain` : entités & services

But : les objets **avec identité** et la logique pure.

10. `src/eka/domain/entities.py` — **le cœur du métier**. Lis dans l'ordre : `Chunk`,
    puis `Document` (la **machine à états** `_ALLOWED_TRANSITIONS`, `mark_processing/
    indexed/failed`, `add_chunk` qui vérifie l'appartenance), `Query` (avec `final_k`),
    `ScoredChunk`, `Answer`. C'est le fichier le plus important du domaine.
11. `src/eka/domain/services.py` — logique **pure** : `ContextBuilder.build()` (assemble
    les chunks en contexte numéroté + fabrique les `Citation`), `estimate_confidence`,
    `extract_citation_markers` / `invalid_citation_markers`.
12. `src/eka/domain/__init__.py` — ré-exports du domaine.

---

### ✂️ Session 4 — `domain/ingestion` : nettoyage & découpage

But : comprendre comment un texte devient des chunks.

13. `src/eka/domain/ingestion/models.py` — `LoadRequest` (la demande d'ingestion),
    `RawDocument` (texte brut extrait), `ChunkPiece` (un morceau + ses offsets).
14. `src/eka/domain/ingestion/cleaning.py` — `TextCleaner` : normalisation conservatrice
    (garde l'indentation). Court.
15. `src/eka/domain/ingestion/chunking.py` — `RecursiveCharacterChunker` : **l'algo de
    découpage**. Lis `split()` et `_find_boundary()` : coupe aux frontières naturelles,
    avec overlap, en gardant des offsets **exacts**.
16. `src/eka/domain/ingestion/__init__.py` — ré-exports.

---

### 🔌 Session 5 — `domain/ports` : LES CONTRATS (à lire d'un bloc)

But : c'est **le concept central** (§3). Chaque fichier fait 5–15 lignes utiles : une
interface abstraite. Lis-les tous à la suite, c'est rapide et ça éclaire tout le reste.

17. `src/eka/domain/ports/llm.py` — `LLM.generate(...)` + `LLMResponse`. Commence par
    celui-là (le plus simple).
18. `src/eka/domain/ports/embedder.py` — `Embedder` (dimension + embed).
19. `src/eka/domain/ports/vector_store.py` — `VectorStore` (upsert/search/delete).
20. `src/eka/domain/ports/retriever.py` — `Retriever.retrieve(query)`.
21. `src/eka/domain/ports/reranker.py` — `Reranker.rerank(query, candidates)`.
22. `src/eka/domain/ports/repositories.py` — `DocumentRepository` (add/get/list/delete).
23. `src/eka/domain/ports/cache.py` — `Cache` (get/set/delete/ping).
24. `src/eka/domain/ports/chunker.py` — `Chunker` (import sous `TYPE_CHECKING` : note la
    remarque anti-cycle).
25. `src/eka/domain/ports/loader.py` — `DocumentLoader` (supports + load).
26. `src/eka/domain/ports/chunk_provider.py` — `ChunkProvider` (fournit le corpus BM25).
27. `src/eka/domain/ports/__init__.py` — la liste de tous les ports.

> 💡 À ce stade tu connais **tout le métier** et **tous les contrats**. Le reste, ce sont
> des implémentations de ces contrats.

---

### 🎬 Session 6 — `application` : les cas d'usage (orchestration)

But : voir comment les ports sont **enchaînés** pour réaliser un scénario.

28. `src/eka/application/dto.py` — `AskQuestionInput` (l'objet d'entrée du "ask").
29. `src/eka/application/prompts.py` — le **prompt système** anti-hallucination + le
    gabarit du prompt utilisateur. Lis le texte : il impose les citations.
30. `src/eka/application/use_cases/ingest_document.py` — `IngestDocumentUseCase` :
    load → clean → chunk → `Document`(PENDING) → repo.
31. `src/eka/application/use_cases/index_document.py` — `IndexDocumentUseCase` :
    embed → upsert Qdrant → `INDEXED` (ou `FAILED`).
32. `src/eka/application/use_cases/ask_question.py` — **⭐ le pipeline RAG**. Lis
    `execute()` ligne à ligne : cache → retrieve → rerank → contexte → LLM → validation
    citations → `Answer` → cache. C'est le fichier à comprendre le mieux.
33. `src/eka/application/serialization.py` — `answer_to_dict` / `answer_from_dict` (pour
    mettre une `Answer` en cache).
34. `src/eka/application/use_cases/__init__.py` et `src/eka/application/__init__.py` —
    ré-exports.

> 🎯 Après cette session, tu as compris **le fonctionnement complet** du produit. Tout ce
> qui suit, ce sont les "branchements" concrets.

---

### 🗄️ Session 7 — `infrastructure/database` + `repositories`

But : comment un `Document` du métier est stocké en base (et reconverti).

35. `src/eka/infrastructure/database/base.py` — `Base` déclaratif + convention de nommage
    des contraintes (pour des migrations stables).
36. `src/eka/infrastructure/database/types.py` — `JSONColumn` (JSONB sur PostgreSQL,
    JSON ailleurs).
37. `src/eka/infrastructure/database/models.py` — les **tables** `DocumentModel` /
    `ChunkModel` (≠ des entités du domaine !).
38. `src/eka/infrastructure/database/mappers.py` — **la conversion** ORM ↔ domaine
    (`document_to_model`, `document_to_domain`…). C'est ici que le domaine reste pur.
39. `src/eka/infrastructure/database/engine.py` — `Database` (moteur async, sessions,
    `ping`, `create_all`) + `create_database(settings)`.
40. `src/eka/infrastructure/repositories/document_repository.py` —
    `SqlAlchemyDocumentRepository` : l'**implémentation** du port `DocumentRepository`.
    Note "une transaction par opération".
41. Les `__init__.py` de `database/` et `repositories/`.

---

### 🧠 Session 8 — `infrastructure/cache`

But : le port `Cache` en deux versions.

42. `src/eka/infrastructure/cache/memory_cache.py` — `InMemoryCache` (dict + TTL) :
    la version offline/test.
43. `src/eka/infrastructure/cache/redis_cache.py` — `RedisCache` (redis.asyncio).
44. `src/eka/infrastructure/cache/__init__.py`.

---

### 📥 Session 9 — `infrastructure/loaders`

But : comment chaque type de source devient du texte. Lis du plus simple au plus complexe.

45. `src/eka/infrastructure/loaders/base.py` — petits helpers (titre depuis le nom de
    fichier / le heading markdown).
46. `src/eka/infrastructure/loaders/http.py` — `HttpClient` (Protocol) + `HttpxClient` +
    l'extracteur HTML→texte. **La couche réseau isolée** (→ testable offline).
47. `src/eka/infrastructure/loaders/markdown_loader.py` — le plus simple.
48. `src/eka/infrastructure/loaders/pdf_loader.py` — via `pypdf`.
49. `src/eka/infrastructure/loaders/docx_loader.py` — via `python-docx`.
50. `src/eka/infrastructure/loaders/web_loader.py` — fetch + HTML→texte.
51. `src/eka/infrastructure/loaders/github_loader.py` — tarball de l'API GitHub +
    `tarfile` (sans `git`). Regarde `_parse_uri` et le filtrage par extension.
52. `src/eka/infrastructure/loaders/registry.py` — `LoaderRegistry` : **le composite** qui
    implémente lui-même `DocumentLoader` et dispatche selon le type.
53. `src/eka/infrastructure/loaders/__init__.py`.

---

### 🧬 Session 10 — `infrastructure/embeddings`

But : transformer du texte en vecteurs.

54. `src/eka/infrastructure/embeddings/hashing_embedder.py` — `HashingEmbedder`
    (déterministe, stdlib) : celui qui permet le mode offline. Lis `_embed()`.
55. `src/eka/infrastructure/embeddings/sentence_transformer_embedder.py` — la version
    sémantique (import **paresseux** de l'extra `ml`).
56. `src/eka/infrastructure/embeddings/factory.py` — `create_embedder(settings)`.
57. `src/eka/infrastructure/embeddings/__init__.py`.

---

### 🧭 Session 11 — `infrastructure/vector_store`

58. `src/eka/infrastructure/vector_store/qdrant_store.py` — `QdrantVectorStore` :
    l'implémentation du port `VectorStore`. Regarde le **payload** (`_chunk_payload`) qui
    stocke tout pour reconstruire un `ScoredChunk`, `in_memory()` (tests), `search()` et
    `_build_filter()`.
59. `src/eka/infrastructure/vector_store/__init__.py`.

---

### 🔎 Session 12 — `infrastructure/retrieval`

But : la recherche (vector + BM25 + hybride + rerank). L'ordre compte.

60. `src/eka/infrastructure/retrieval/tokenization.py` — `tokenize` + `metadata_matches`
    (partagés).
61. `src/eka/infrastructure/retrieval/bm25.py` — `BM25Index` : l'algo **Okapi BM25** en
    Python pur. Lis `build()` et `search()`.
62. `src/eka/infrastructure/retrieval/vector_retriever.py` — `VectorRetriever` (embed la
    query → `VectorStore.search`).
63. `src/eka/infrastructure/retrieval/bm25_retriever.py` — `BM25Retriever` (index
    paresseux depuis un `ChunkProvider`, `refresh()`).
64. `src/eka/infrastructure/retrieval/hybrid_retriever.py` — `HybridRetriever` : **la
    fusion RRF** (lis la boucle de scoring).
65. `src/eka/infrastructure/retrieval/reranking.py` — `LexicalReranker` (offline) +
    `CrossEncoderReranker` (extra `ml`).
66. `src/eka/infrastructure/retrieval/chunk_provider.py` — `RepositoryChunkProvider`
    (fournit le corpus BM25 en paginant le repo).
67. `src/eka/infrastructure/retrieval/__init__.py`.

---

### 🤖 Session 13 — `infrastructure/llm`

But : les 4 fournisseurs de génération.

68. `src/eka/infrastructure/llm/pricing.py` — table de prix + `estimate_cost` (coût des
    appels).
69. `src/eka/infrastructure/llm/extractive_llm.py` — `ExtractiveLLM` (offline) : lis le
    regex qui extrait le premier bloc de contexte.
70. `src/eka/infrastructure/llm/openai_llm.py` — `OpenAILLM` (client injectable → testable
    sans SDK).
71. `src/eka/infrastructure/llm/anthropic_llm.py` — `AnthropicLLM` (Claude ; gère
    `stop_reason == "refusal"`, pas de `temperature`).
72. `src/eka/infrastructure/llm/ollama_llm.py` — `OllamaLLM` (httpx).
73. `src/eka/infrastructure/llm/factory.py` — `create_llm(settings)` (choix du provider).
74. `src/eka/infrastructure/llm/__init__.py` et `src/eka/infrastructure/__init__.py`.

---

### 📈 Session 14 — `observability`

But : comment on mesure sans polluer le métier.

75. `src/eka/observability/metrics.py` — tous les collecteurs Prometheus + les helpers
    (`observe_http_request`, `record_question`, `record_error`, `record_ingestion`).
76. `src/eka/observability/metered.py` — **les décorateurs** `MeteredEmbedder/Retriever/
    VectorStore/LLM` : ils implémentent les mêmes ports et mesurent autour.
77. `src/eka/observability/__init__.py`.

---

### 🌐 Session 15 — `api` : la couche HTTP (dans l'ordre des dépendances)

But : voir comment tout est exposé et **assemblé**.

78. `src/eka/api/schemas.py` — schémas partagés (`HealthResponse`, `ErrorResponse`,
    `ComponentStatus`).
79. `src/eka/api/models.py` — les modèles Pydantic requête/réponse (`AskRequest`,
    `AskResponse`, `IngestRequest`, `DocumentResponse`…) + les **mappers** domaine→HTTP.
80. `src/eka/api/security.py` — `verify_api_key` + `RateLimiter` (fenêtre glissante).
81. `src/eka/api/middleware.py` — le middleware ASGI : `request_id`, temps de réponse,
    **métriques HTTP**.
82. `src/eka/api/errors.py` — les *exception handlers* → enveloppe JSON uniforme.
83. `src/eka/api/deps.py` — les **dépendances FastAPI** : `get_container`,
    `require_api_key`, `rate_limit`.
84. `src/eka/api/container.py` — **⭐ LE composition root**. Lis `from_settings()` puis
    `assemble()` : tu vois *qui* est branché à *quoi*, l'emballage "metered", et
    `health()` / `ingest_and_index()` / `reindex()`.
85. `src/eka/api/routers/health.py` — `/health` (liveness) et `/health/ready` (503 si une
    dépendance est down).
86. `src/eka/api/routers/ask.py` — `/ask` : ~15 lignes, appelle le cas d'usage.
87. `src/eka/api/routers/documents.py` — `/documents*` (ingestion, upload, list, get,
    delete, reindex).
88. `src/eka/api/routers/admin.py` — `/reindex` (rebuild BM25).
89. `src/eka/api/routers/metrics.py` — `/metrics` (format Prometheus).
90. `src/eka/api/routers/__init__.py` — regroupe les routers.
91. `src/eka/api/app.py` — **la factory** `create_app()` : middleware, handlers, montage
    des routers, lifespan (startup/shutdown du container). Relis `main.py` juste après.
92. `src/eka/api/__init__.py`.

---

### 📊 Session 16 — `evaluation`

But : comment on mesure la **qualité** du RAG.

93. `src/eka/evaluation/models.py` — `EvaluationSample`, `CaseResult`, `EvaluationReport`.
94. `src/eka/evaluation/metrics.py` — les métriques heuristiques (faithfulness,
    relevancy, precision, recall).
95. `src/eka/evaluation/evaluator.py` — `RagEvaluator` : exécute les échantillons +
    agrège.
96. `src/eka/evaluation/datasets.py` — `load_samples` (JSON).
97. `src/eka/evaluation/report.py` — export JSON / Markdown / **HTML** (le dashboard).
98. `src/eka/evaluation/__main__.py` — la CLI `python -m eka.evaluation`.
99. `src/eka/evaluation/__init__.py`.

---

### 🧪 Session 17 — les tests (comment on prouve que ça marche)

But : les tests sont la **meilleure doc exécutable**. Commence par l'outillage.

100. `tests/support/factories.py` — fabriquer un `Chunk`/`Document` en une ligne.
101. `tests/support/fakes.py` — **tous les faux** (FakeLLM, FakeRetriever, FakeReranker,
     FakeEmbedder, FakeVectorStore, InMemoryDocumentRepository, FakeHttpClient,
     FakeChunkProvider). C'est ici qu'on voit à quel point les ports rendent testable.
102. `tests/support/container.py` — `build_test_container` (le composition root de test,
     tout en mémoire).
103. `tests/conftest.py` — les *fixtures* pytest (settings, database SQLite, client HTTP).

Puis lis les tests **dans l'ordre des couches** (chacun illustre un fichier vu plus haut) :

104. Domaine : `tests/unit/domain/test_value_objects.py`, `test_entities.py`,
     `test_services.py`, `test_cleaning.py`, `test_chunking.py`.
105. Application : `tests/unit/application/test_ask_question.py` (⭐ le RAG avec des fakes),
     `test_ingest_document.py`, `test_index_document.py`, `test_serialization.py`.
106. Infra : `tests/unit/infrastructure/test_mappers.py`, `test_memory_cache.py`,
     `test_redis_cache.py`, `test_hashing_embedder.py`,
     `tests/unit/infrastructure/loaders/*`, `tests/unit/infrastructure/retrieval/*`,
     `tests/unit/infrastructure/llm/*`.
107. API/sécurité : `tests/unit/api/test_security.py`, `tests/unit/test_config.py`.
108. Évaluation : `tests/unit/evaluation/test_metrics.py`,
     `test_report_and_datasets.py`.
109. **Intégration** (de vraies briques ensemble) :
     `tests/integration/test_retrieval_pipeline.py` (⭐ RAG bout-en-bout offline),
     `test_api_documents.py`, `test_api_security.py`, `test_api_metrics.py`,
     `test_document_repository.py`, `test_qdrant_store.py`, `test_database_engine.py`,
     `test_evaluation_pipeline.py`, `test_health.py`.

---

### 🛢️ Session 18 — migrations (Alembic)

110. `alembic.ini` — la config (le DSN vient des settings, pas d'ici).
111. `migrations/env.py` — l'environnement Alembic **async** (branché sur `Base.metadata`).
112. `migrations/script.py.mako` — le gabarit d'une nouvelle migration.
113. `migrations/versions/0001_initial.py` — la **première migration** : les tables
     `documents` et `chunks`.

---

### 🖥️ Session 19 — le frontend (Next.js)

But : l'interface. On lit d'abord le "contrat" (types + client API), puis l'UI.

114. `frontend/src/lib/types.ts` — les types TS qui **reflètent** les modèles du backend.
115. `frontend/src/lib/api.ts` — **le client API typé** : le seul point d'accès au backend
     (fetch, `ApiError`, en-tête `X-API-Key`).
116. `frontend/src/hooks/useChat.ts` — l'état du chat + l'historique (localStorage).
117. Les composants d'affichage (du plus petit au plus gros) :
     `ConfidenceBadge.tsx`, `Sources.tsx`, `MessageBubble.tsx`, `Header.tsx`,
     `ChatPanel.tsx`, `UploadPanel.tsx`, `DocumentsTable.tsx`.
118. Les pages App Router : `frontend/src/app/layout.tsx` (racine + header),
     `app/page.tsx` (chat), `app/admin/page.tsx` (admin), `app/globals.css` (Tailwind).
119. Config front : `frontend/{package.json, tsconfig.json, next.config.mjs,
     tailwind.config.ts, postcss.config.mjs, .eslintrc.json}`.

---

### 🚢 Session 20 — packaging & déploiement

But : comment on emballe et on met en ligne. (Config, pas de logique métier.)

120. `Dockerfile` (image API, multi-stage) + `docker/entrypoint.sh` (migrations puis
     uvicorn).
121. `frontend/Dockerfile` (Next.js standalone).
122. `docker-compose.yml` — infra + app (profile `app`) + monitoring (profile
     `monitoring`).
123. `.env.example` + `Makefile` — les réglages d'exemple et les raccourcis (`make check`,
     `run`, `up`, `stack`…).
124. `monitoring/` — `prometheus/prometheus.yml` + `grafana/**` (datasource, provider,
     dashboard `eka.json`).
125. `deploy/k8s/*` — les manifests Kubernetes (namespace, configmap, secret, migration
     Job, deployments/services API+front, HPA, ingress).
126. `deploy/helm/eka/**` — le chart Helm paramétré (values + templates).
127. `.github/workflows/ci.yml` et `release.yml` — la CI/CD.

---

### ✅ Récapitulatif du parcours

| Sessions | Ce que tu maîtrises |
|---|---|
| 0–1 | Démarrage, config, logs, erreurs |
| 2–5 | **Tout le domaine** + **tous les ports** (le cœur conceptuel) |
| 6 | Les cas d'usage → **le produit dans son ensemble** |
| 7–13 | Chaque adaptateur technique (DB, cache, loaders, embeddings, Qdrant, retrieval, LLM) |
| 14–16 | Observabilité, API/branchement, évaluation |
| 17 | Les tests (la doc exécutable) |
| 18–20 | Migrations, frontend, déploiement |

> 🎓 **Le secret** : une fois les sessions 2 à 6 digérées, **tu comprends le projet**.
> Le reste (7 à 20) n'est "que" des implémentations concrètes de contrats que tu connais
> déjà. C'est exactement l'intérêt de la Clean Architecture : un petit cœur à comprendre,
> et beaucoup de périphérie interchangeable.

---

## 19. Glossaire

- **RAG** — Retrieval-Augmented Generation : répondre en s'appuyant sur des documents.
- **Embedding** — vecteur de nombres représentant le *sens* d'un texte.
- **Chunk** — morceau de document, unité de recherche.
- **Vector store** — base de données de vecteurs (Qdrant).
- **BM25** — algorithme de recherche par mots-clés.
- **RRF** — Reciprocal Rank Fusion : fusionner des classements par leurs rangs.
- **Reranker** — réordonne finement les candidats.
- **Port** — interface (contrat) dans le domaine.
- **Adapter** — implémentation concrète d'un port (infrastructure).
- **Use case** — cas d'usage : un scénario métier orchestré.
- **Composition root** — l'endroit unique qui assemble les implémentations.
- **DTO** — Data Transfer Object : objet de transport entre couches.
- **Entity / Value object** — objet avec identité / objet immuable comparé par valeur.
- **Fail-fast** — échouer tout de suite si la config est mauvaise.
- **Fake** — fausse implémentation pour les tests.
- **Migration** — évolution versionnée du schéma de base (Alembic).
- **HPA** — Horizontal Pod Autoscaler : autoscaling Kubernetes.

---

## 20. FAQ

**Pourquoi séparer `domain` et `infrastructure` si strictement ?**
Pour que le métier survive aux changements de techno et reste **testable** sans base ni
IA. C'est le principe d'inversion des dépendances (le "D" de SOLID).

**Pourquoi une recherche *hybride* et pas juste vectorielle ?**
Le vectoriel comprend le *sens* mais rate parfois un mot exact (un identifiant, un nom).
BM25 attrape l'exact. Ensemble (via RRF), ils sont bien meilleurs que chacun seul.

**Pourquoi les citations sont-elles si importantes ?**
Pour la **confiance**. Une réponse d'IA sans source n'est pas vérifiable. EKA impose au
LLM de citer, et vérifie même que les `[n]` cités existent réellement.

**Comment passer d'OpenAI à Claude ?**
Une variable : `EKA_LLM__PROVIDER=anthropic` (+ `EKA_LLM__ANTHROPIC_API_KEY`). Aucun code
métier à toucher. Idem pour Ollama (local) ou `extractive` (offline).

**Où est le "cerveau" du RAG ?**
Dans `application/use_cases/ask_question.py`. C'est le chef d'orchestre ; il ne connaît
que des ports.

**Comment j'ajoute un nouveau type de source (ex. Notion) ?**
1. Écrire un `NotionLoader(DocumentLoader)` dans `infrastructure/loaders/`.
2. L'ajouter au `LoaderRegistry`.
3. C'est tout — le reste du pipeline ne change pas.

**Comment j'ajoute une nouvelle métrique de monitoring ?**
Déclarer le collecteur dans `observability/metrics.py`, puis l'incrémenter (souvent dans
un décorateur `metered.py` ou un endpoint).

**Le projet marche-t-il vraiment sans rien installer d'externe ?**
Oui : `pip install -e ".[dev]"` puis `make run`. Provider `extractive`, SQLite/Qdrant en
mémoire pour les tests. Aucune clé, aucun Docker requis.

---

> 🎓 **Pour aller plus loin :** lis `docs/architecture.md` (schémas), `docs/deployment.md`
> (topologie), et les README par module (`src/eka/infrastructure/*/README.md`,
> `monitoring/`, `evaluation/`, `frontend/`, `deploy/`). Puis suis le
> [parcours guidé §18](#18-parcours-guidé--je-veux-lire-le-code).
