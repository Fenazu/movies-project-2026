"""
Reads filmes_genero_probabilidades_enriched.csv and uploads it to BigQuery
as the DS-AI_mock table, replacing any existing data (WRITE_TRUNCATE).

Usage:
    python scripts/upload_ds_ai_mock.py
"""

import csv
import json
from pathlib import Path

from google.cloud import bigquery

PROJECT = "data-ai-mentorship-2026"
DATASET = "movies"
TARGET_TABLE = f"{PROJECT}.{DATASET}.DS-AI_mock"

CSV_PATH = Path(__file__).parent.parent / "filmes_genero_probabilidades_enriched.csv"


def load_records(path: Path) -> list[dict]:
    records = []
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            try:
                release_year = int(row["release_year"]) if row["release_year"] else None
            except ValueError:
                release_year = None
            records.append({
                "entity_id": row["entity_id"],
                "entity_name": row["entity_name"],
                "release_year": release_year,
                "director": row["director"],
                "genre_vector": json.loads(row["genre_vector"]),
                "top_genre": row["top_genre"],
            })
    return records


def upload_to_bigquery(records: list[dict]) -> None:
    client = bigquery.Client(project=PROJECT)
    schema = [
        bigquery.SchemaField("entity_id", "STRING"),
        bigquery.SchemaField("entity_name", "STRING"),
        bigquery.SchemaField("release_year", "INTEGER"),
        bigquery.SchemaField("director", "STRING"),
        bigquery.SchemaField("genre_vector", "JSON"),
        bigquery.SchemaField("top_genre", "STRING"),
    ]
    job_config = bigquery.LoadJobConfig(
        schema=schema,
        write_disposition="WRITE_TRUNCATE",
    )
    job = client.load_table_from_json(records, TARGET_TABLE, job_config=job_config)
    job.result()
    print(f"Uploaded {len(records)} rows to {TARGET_TABLE}")


def main():
    print(f"Reading {CSV_PATH.name}...")
    records = load_records(CSV_PATH)
    print(f"Loaded {len(records)} movies")
    upload_to_bigquery(records)


if __name__ == "__main__":
    main()
