.PHONY: setup generate load dbt-build test

setup:
	pip install -r requirements.txt

generate:
	python data_generator/generate.py --out-dir data/raw

load:
	python ingestion/load_to_snowflake.py --input-dir data/raw

dbt-build:
	set -a && . ./.env && set +a && cd retail_dbt && dbt deps && dbt build

test:
	pytest