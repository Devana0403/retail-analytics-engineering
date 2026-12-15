# Source Systems and Data Flow

## Overview

The retail analytics pipeline uses six synthetic retail datasets generated through Python. These datasets simulate source systems commonly encountered in retail analytics, including customer management, product catalogs, sales transactions, store operations, and inventory management.

The generator introduces controlled data quality issues to validate the pipeline's ability to clean, standardize, and reconcile source data.

## Source datasets

| Dataset | Business entity | Source grain |
|---|---|---|
| Customers | Customer profiles | Customer record; duplicate versions may exist |
| Products | Product catalog | Product |
| Stores | Retail store information | Store |
| Orders | Order headers | Order |
| Order Items | Transaction line items | Order item |
| Inventory | Inventory balances | Snapshot date, store, product |

## Data flow

1. Python generates source CSV files in `data/raw/`.
2. The ingestion script loads the files into the Snowflake RAW schema.
3. dbt staging models standardize data types, normalize attributes, and remove duplicate records where required.
4. dbt snapshots preserve historical customer attributes using SCD Type 2.
5. Dimensional models provide reusable customer, product, store, and calendar entities.
6. Fact models expose completed sales transactions and weekly inventory snapshots.
7. Automated tests validate data integrity, dimensional relationships, historical intervals, and revenue reconciliation.

## Source relationships

- Orders reference customers and stores.
- Order items reference orders and products.
- Inventory records reference stores and products.
- Sales and inventory dates correspond to the calendar dimension.

## Known source data quality issues

| Issue | Handling strategy |
|---|---|
| Duplicate customer records | Retain the most recently updated record |
| Missing customer email addresses | Preserve missing values rather than fabricate information |
| Inconsistent capitalization | Standardize values in staging |
| Duplicate order items | Deduplicate using order item identifiers |
| Missing dimensional references | Detect using not-null and relationship tests |
| Historical customer changes | Preserve versions using dbt snapshots |

## Refresh strategy

The Airflow DAG is scheduled daily at 06:00 UTC while the local orchestration environment is running.

Each execution regenerates source data and reloads the RAW tables before executing dbt transformations and tests.

## Known limitations

- Source data is synthetic rather than connected to commercial systems.
- Full-refresh ingestion is used instead of incremental loading.
- Multi-table ingestion is not atomic.
- Customer history depends on the accuracy of source update timestamps.
- The local Airflow deployment is intended for development and demonstration rather than production operation.

## Security and access

Snowflake ingestion and transformation responsibilities are separated through LOADER and TRANSFORMER roles. Connection credentials are supplied through environment variables and are excluded from version control.