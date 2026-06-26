"""
Computes the neighbors_mock table from DS-AI_mock using cosine similarity
between genre_vectors. Run once when DS hasn't produced the neighbors table yet.

Usage:
    python scripts/compute_neighbors_mock.py
"""

import json
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from google.cloud import bigquery

PROJECT = "data-ai-mentorship-2026"
DATASET = "movies"
SOURCE_TABLE = f"{PROJECT}.{DATASET}.DS-AI_mock"
TARGET_TABLE = f"{PROJECT}.{DATASET}.neighbors_mock"
TOP_K = 3

client = bigquery.Client(project=PROJECT)


def main():
    # 1. Read entities
    print(f"Reading from {SOURCE_TABLE}...")
    rows = list(client.query(f"SELECT entity_id, genre_vector FROM `{SOURCE_TABLE}`").result())

    entities = [
        {"entity_id": row.entity_id, "vector": row.genre_vector}
        for row in rows
    ]

    # 2. Build a shared genre space (union of all genres across all films)
    all_genres = sorted({genre for e in entities for genre in e["vector"]})
    print(f"Genres found: {all_genres}")

    # 3. Build matrix: one row per film, one column per genre
    entity_ids = [e["entity_id"] for e in entities]
    matrix = np.array([
        [e["vector"].get(g, 0.0) for g in all_genres]
        for e in entities
    ])

    # 4. Compute all pairwise cosine similarities in one call
    sim_matrix = cosine_similarity(matrix)  # shape: (n_films, n_films)

    # 5. For each film, rank the others and keep top-K
    neighbors = []
    for i, entity_id in enumerate(entity_ids):
        scores = [
            {"neighbor_id": entity_ids[j], "similarity": float(sim_matrix[i, j])}
            for j in range(len(entity_ids))
            if i != j
        ]
        scores.sort(key=lambda x: x["similarity"], reverse=True)

        for rank, s in enumerate(scores[:TOP_K], start=1):
            neighbors.append({
                "entity_id": entity_id,
                "neighbor_id": s["neighbor_id"],
                "similarity": round(s["similarity"], 4),
                "rank": rank,
            })

    # 6. Write to BigQuery
    schema = [
        bigquery.SchemaField("entity_id", "STRING"),
        bigquery.SchemaField("neighbor_id", "STRING"),
        bigquery.SchemaField("similarity", "FLOAT"),
        bigquery.SchemaField("rank", "INTEGER"),
    ]
    job_config = bigquery.LoadJobConfig(
        schema=schema,
        write_disposition="WRITE_TRUNCATE",
    )
    client.load_table_from_json(neighbors, TARGET_TABLE, job_config=job_config).result()
    print(f"Written {len(neighbors)} rows to {TARGET_TABLE}")
    print(f"({len(entities)} films × top-{TOP_K} neighbors each)")


if __name__ == "__main__":
    main()
