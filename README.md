# Retail Analytics Engineering

[![CI](https://github.com/Devana0403/retail-analytics-engineering/actions/workflows/ci.yml/badge.svg)](https://github.com/Devana0403/retail-analytics-engineering/actions/workflows/ci.yml)

An end-to-end analytics engineering pipeline on synthetic retail data. Python generates raw data with known quality problems, loads it into Snowflake, and dbt transforms it into a tested star schema with slowly changing customer dimensions.

## Architecture

```
data_generator/generate.py       Synthetic data (seeded, with injected quality issues)
        |
        v
ingestion/load_to_snowflake.py   Loads CSVs into RETAIL_ANALYTICS.RAW
        |
        v
retail_dbt/
  models/staging/                Cleaning and deduplication (views)
  snapshots/snap_customers.sql   SCD Type 2 history of customers
  models/marts/                  Star schema (tables)
        |
        v
Tests                            Column tests, relationship tests,
                                 and a reconciliation test back to staging
```

![Lineage graph](docs/lineage.png)

## Data model

| Layer | Model | Description |
|---|---|---|
| Staging | `stg_retail__customers` | Deduplicated by `updated_at`; names title-cased, emails lowercased, states uppercased |
| Staging | `stg_retail__orders` | Deduplicated by `order_id`; status normalized |
| Staging | `stg_retail__order_items` | Deduplicated by `order_item_id` |
| Staging | `stg_retail__products`, `stg_retail__stores` | Trimmed and typed |
| Snapshot | `snap_customers` | SCD Type 2 on customer attributes, timestamp strategy on `updated_at` |
| Dimension | `dim_customers` | Customer versions with `valid_from`, `valid_to`, and `is_current` |
| Dimension | `dim_products`, `dim_stores`, `dim_date` | Surrogate keys; date spine covering 2024 to 2027 |
| Fact | `fact_sales` | One row per completed order line (grain: `order_item_id`) |
| Fact | `fact_inventory_weekly` | Inventory periodic snapshot (grain: `snapshot_date`, `store_id`, `product_id`) |

## Design decisions

**Point-in-time customer join.** `fact_sales` joins to `dim_customers` on the order timestamp, so each sale is attributed to the customer version that was valid when it happened.

**First-version `valid_from` set to 1900-01-01.** The generator stamps customer `updated_at` values across the year, which means early orders would fall before any recorded version. The first version of each customer is treated as valid from the beginning of time. In production, I would use the account creation date instead.

**Unrounded revenue.** `net_revenue = quantity * unit_price * (1 - discount_pct)` is kept unrounded so the reconciliation test can compare totals to staging exactly.

**Warehouse-specific SQL.** The project targets Snowflake only. A dual DuckDB target would require dialect-specific macros, such as `to_char` and `to_number`, so I left it out of v1.

**Credentials stay out of the repo.** Connection settings come from `.env`, which is git-ignored. A template is in `env.example`.

**Full-refresh ingestion.** The current pipeline reloads all six raw source tables on each execution. This keeps ingestion simple and reproducible for the synthetic dataset. For larger production workloads, I would introduce incremental ingestion using source watermarks or change data capture, idempotent MERGE operations, and explicit load-completion tracking.

The loader validates successful writes and expected row counts before downstream transformations run. However, a failure after some tables have been loaded can leave RAW partially refreshed. A production implementation would use staged loads and publish a consistent batch only after all source tables have been validated.

## Data quality issues

The generator injects problems that the pipeline is expected to handle:

- About 5% of customers appear twice, with a newer `updated_at` and sometimes a lowercased state.
- About 3% of customers have no email.
- About 1% of order items are duplicated.

Staging deduplicates these, and the tests confirm the results.

## Running the pipeline

Requirements: Python 3.12, a Snowflake account, and a personal access token.

```bash
cp env.example .env          # fill in Snowflake credentials

python3.12 -m venv venv
source venv/bin/activate
cp env.example .env
make setup

Users must configure their Snowflake credentials and execute scripts/snowflake_setup.sql before running the following:

make generate                # write CSVs to data/raw/
make load                    # load RAW tables into Snowflake
make dbt-build               # dbt deps, then dbt build (models and tests)
make test                    # Python unit tests
```

Run `scripts/snowflake_setup.sql` once in Snowflake to create the warehouse, database, schema, and roles before loading.

To generate documentation and the lineage graph:

```bash
cd retail_dbt && dbt docs generate && dbt docs serve
```


## Verification

The pipeline was validated locally against Snowflake and
through automated Python and dbt tests.

| Component | Result |
|---|---|
| Python unit tests | 4/4 passed |
| dbt models | 11/11 built successfully |
| dbt snapshots | 1/1 successful |
| dbt data quality tests | 61/61 passed |
| Total dbt build nodes | 73/73 successful |
| Docker image build | Successful |
| Docker Compose validation | Successful |
| PostgreSQL health check | Passed |
| End-to-end Airflow DAG | Successful |

Latest local dbt build:

```text
Done. PASS=73 WARN=0 ERROR=0 SKIP=0 NO-OP=0 TOTAL=73
```

### Tested environment

- Python 3.12 (local)
- Python 3.11 (Airflow container)
- dbt-core 1.10.23
- dbt-snowflake 1.10.8
- dbt-utils 1.4.2
- Apache Airflow 2.10.4
- PostgreSQL 16

The current implementation uses a tested dependency set.
Migration to a newer supported dbt release is a future
maintenance improvement.



## Continuous integration

GitHub Actions runs on every push and pull request (`.github/workflows/ci.yml`):

- **python-tests:** runs pytest on the data generator and loader.
- **dbt-parse:** parses the dbt project with placeholder credentials, so it needs no warehouse access.
- **docker-build:** builds the Airflow image from `airflow/Dockerfile`.
- **dbt-build-warehouse:** on pushes to `main` only, runs `dbt build` against Snowflake using secrets stored in the `snowflake-dev` environment.


## Status

Built and running:

- Data generation, Snowflake load, staging, SCD2 snapshot, dimensions, facts, and tests.
- Airflow DAG `retail_analytics_daily`, running in Docker and scheduled daily at 06:00 UTC.
- GitHub Actions CI on every push and pull request, including a warehouse build on `main`.

Planned: written docs for source systems, architecture, and AI tool usage.

## Repository layout

```
data_generator/        Synthetic data generator
ingestion/             Snowflake loader
retail_dbt/            dbt project (models, snapshots, tests)
scripts/               Snowflake setup SQL
tests/                 Python and singular dbt tests
docs/                  Lineage screenshot
Makefile               Common commands
requirements.txt       Python dependencies
```


## SCD Type 2 demonstration

The snapshot's history logic was verified by changing one customer in the raw data and rerunning the pipeline:

1. Customer `C000001` was updated in `RAW.CUSTOMERS` from state `CA` to `NY`, with `updated_at` moved to 2026-12-01.
2. `dbt snapshot` closed the `CA` version (`dbt_valid_to` = 2026-12-01) and inserted a new `NY` version with `dbt_valid_to` null.
3. `dim_customers` shows both versions. Only the `NY` version has `is_current` = TRUE.
4. All 26 of this customer's sales still attach to the `CA` version, because every order predates the change. This is the point-in-time join working as intended.

The modified row is kept so the history stays visible. The snapshot table retains both versions. Reloading RAW with `make load` restores the original customer data, but not the snapshot history, which is kept by design.

## Orchestration with Airflow

A daily Airflow DAG (`retail_analytics_daily`, 06:00 UTC) runs the full pipeline: generate source data, load RAW into Snowflake, install dbt packages, and run `dbt build`. Airflow runs in Docker, and the pipeline packages install into a separate virtualenv inside the image, which keeps them apart from Airflow's own dependencies.

Requirements: Docker Desktop, and a filled-in `.env` (see `env.example`).

Start the stack:

```bash
docker compose --profile pipeline up -d --build
```

Open http://localhost:8080 and sign in as `admin`. The password is generated on first start. Find it with:

```bash
docker compose --profile pipeline logs airflow 2>&1 | grep -i "password" | tail -3
```

Trigger a run manually:

```bash
docker compose --profile pipeline exec airflow \
airflow dags unpause retail_analytics_daily

docker compose --profile pipeline exec airflow airflow dags trigger retail_analytics_daily
```

Check recent runs:

```bash
docker compose --profile pipeline exec airflow airflow dags list-runs -d retail_analytics_daily --no-backfill -o table | head -6
```

Stop the stack:

```bash
docker compose --profile pipeline down
```

Notes:

- Airflow schedules runs only while the containers are running. Missed runs are not backfilled (`catchup` is off).
- Each run regenerates the synthetic data and reloads RAW. Because the snapshot uses the timestamp strategy, a reloaded row with an older `updated_at` does not create a new version. See the SCD2 section for an example.
- The compose file sets `FERNET_KEY` to an empty string and uses fixed local credentials for the Airflow metadata database. This is for local development only.



## Data Lineage

The dbt dependency graph illustrates the relationships
between source datasets, staging models, historical
snapshots, dimensions, and fact tables.

![dbt model lineage](docs/lineage.png)

## Pipeline Orchestration

Apache Airflow orchestrates data generation, Snowflake
ingestion, dbt transformations, and data quality validation.

![Successful Airflow DAG execution](docs/airflow_dag.png)

## Documentation

- [Source systems and data flow](docs/source_systems.md)
