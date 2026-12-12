from datetime import datetime

from airflow import DAG
from airflow.operators.bash import BashOperator

PY = "/home/airflow/pipeline_venv/bin/python"
DBT = "/home/airflow/pipeline_venv/bin/dbt"
DBT_DIR = "/opt/airflow/retail_dbt"

with DAG(
    dag_id="retail_analytics_daily",
    start_date=datetime(2026, 1, 1),
    schedule="0 6 * * *",
    catchup=False,
    tags=["retail", "dbt"],
) as dag:
    generate = BashOperator(
        task_id="generate_source_data",
        bash_command=f"{PY} /opt/airflow/data_generator/generate.py "
                     f"--out-dir /opt/airflow/data/raw",
    )
    load = BashOperator(
        task_id="load_raw_to_snowflake",
        bash_command=f"{PY} /opt/airflow/ingestion/load_to_snowflake.py "
                     f"--input-dir /opt/airflow/data/raw",
    )
    dbt_deps = BashOperator(
        task_id="dbt_deps",
        bash_command=f"{DBT} deps --project-dir {DBT_DIR} --profiles-dir {DBT_DIR}",
    )
    dbt_build = BashOperator(
        task_id="dbt_build",
        bash_command=f"{DBT} build --project-dir {DBT_DIR} --profiles-dir {DBT_DIR}",
    )

    generate >> load >> dbt_deps >> dbt_build