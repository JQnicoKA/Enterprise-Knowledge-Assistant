# Infrastructure layer

Adapters that implement the domain **ports**. Nothing here is imported by the
domain or application layers; wiring happens at the composition root.

## Modules

| Module | Implements | Notes |
|--------|-----------|-------|
| `database/` | `DocumentRepository` | SQLAlchemy 2.0 async (`asyncpg`). ORM models (`models.py`) are mapped to/from domain entities in `mappers.py`. `engine.py` owns the async engine + session factory. |
| `cache/` | `Cache` | `RedisCache` (production) and `InMemoryCache` (tests/local). |

## Database

- **Models vs domain:** ORM models live here; the domain stays framework-free.
  `mappers.py` converts both ways (`DocumentMetadata` is stored as JSON/JSONB).
- **Portable types:** `types.JSONColumn` is `JSONB` on PostgreSQL, generic `JSON`
  elsewhere; `Uuid` is native on PostgreSQL, `CHAR(32)` on SQLite.
- **Sessions:** `Database.session_factory` yields short-lived `AsyncSession`s.
  The repository runs one transaction per operation; a cross-operation Unit of
  Work is added at the composition root in a later step.

### Migrations (Alembic)

Migrations target **PostgreSQL** (production/CI). Tests build the schema with
`metadata.create_all` on SQLite instead.

```bash
make migrate                      # alembic upgrade head
make migration m="add x table"    # autogenerate a revision
alembic downgrade -1              # roll back one revision
```

The DB URL is taken from application settings (`migrations/env.py`), not from
`alembic.ini`.

## Testing strategy

Repository integration tests run on **in-memory SQLite** locally and against a
**real PostgreSQL** in CI — same tests, selected via the `EKA_TEST_DATABASE_URL`
environment variable (see `tests/conftest.py`).
