# migrations

Alembic migrations for the relational database (`app.db`, `app.auth`,
`app.acquisition.jobs.orm`, `app.ai.skills.cbt.services.orm`).

## Running

```sh
cd apps/intelligence
export DATABASE_URL=postgresql+psycopg://user:pass@host:5432/dbname   # or set it in .env
alembic upgrade head
```

`docker-entrypoint.sh` runs this automatically before starting `uvicorn` in
every deployed environment.

## Creating a new migration

After changing an ORM model (`app/auth/models/orm.py`,
`app/acquisition/jobs/orm.py`, `app/ai/skills/cbt/services/orm.py`, or
adding a new one — remember to import it in `app/db/models.py` too):

```sh
alembic revision --autogenerate -m "describe the change"
```

Then read the generated file before committing it — autogenerate is a
starting point, not a guarantee (it doesn't reliably detect column type
changes or renames).

## Why migrations only ever target PostgreSQL

Development and tests use a local SQLite database created via
`Base.metadata.create_all()` (see `app/main.py`'s lifespan) — deliberately
**not** through Alembic, so contributors never need a running Postgres
instance to run the app or its test suite. These migrations are only ever
applied against the real production database, and are written using
plain, portable `sqlalchemy` types (no Postgres-only extensions) even
though they're never run against SQLite, in case a future contributor
does want a migration-driven local Postgres setup.
