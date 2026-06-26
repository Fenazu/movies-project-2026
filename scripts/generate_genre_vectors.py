"""
Reads Mocks_DE-DS_DE-DS_mock.csv, computes a genre probability vector for
each movie using TF-IDF (sklearn) and uploads the result to BigQuery as the
DS-AI_mock table.

Schema produced:
  entity_id   STRING  — Wikidata QID (e.g. "Q25188")
  entity_name STRING  — Movie title (e.g. "Inception")
  genre_vector JSON   — {"genre": probability, ...} values sum to ~1.0
  top_genre   STRING  — genre with highest probability

Usage:
    python scripts/generate_genre_vectors.py
"""

import csv
import json
from pathlib import Path

import numpy as np
from sklearn.preprocessing import MultiLabelBinarizer, normalize
from google.cloud import bigquery

PROJECT = "data-ai-mentorship-2026"
DATASET = "movies"
TARGET_TABLE = f"{PROJECT}.{DATASET}.DS-AI_mock"

CSV_PATH = Path(__file__).parent.parent / "docs" / "Mocks_DE-DS_DE-DS_mock.csv"


def load_movies(path: Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))



def compute_genre_vectors(movies: list[dict]) -> list[dict]:
    genre_lists = [
        [g.strip() for g in m["genre"].split(";")]
        for m in movies
    ]
    mlb = MultiLabelBinarizer()
    matrix = mlb.fit_transform(genre_lists).astype(float)
    prob_matrix = normalize(matrix, norm="l1")
    genre_names = list(mlb.classes_)

    records = []
    for i, movie in enumerate(movies):
        probs = prob_matrix[i]
        genre_vector = {
            genre_names[j]: round(float(probs[j]), 4)
            for j in range(len(genre_names))
        }
        top_genre = max(genre_vector, key=genre_vector.__getitem__)
        records.append({
            "entity_id": movie["qid"],
            "entity_name": movie["title"],
            "release_year": int(movie["release_date"][:4]),
            "director": movie["director"],
            "genre_vector": json.dumps(genre_vector, ensure_ascii=False),
            "top_genre": top_genre,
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
    movies = load_movies(CSV_PATH)
    print(f"Loaded {len(movies)} movies from {CSV_PATH.name}")

    records = compute_genre_vectors(movies)

    print("\nSample output:")
    for r in records[:3]:
        print(f"  {r['entity_id']} | {r['entity_name']}")
        print(f"    genre_vector: {r['genre_vector']}")
        print(f"    top_genre:    {r['top_genre']}")

    upload_to_bigquery(records)


if __name__ == "__main__":
    main()
