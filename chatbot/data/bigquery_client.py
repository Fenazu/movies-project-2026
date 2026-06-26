import os
from google.cloud import bigquery

_client = None


def get_client() -> bigquery.Client:
    global _client
    if _client is None:
        _client = bigquery.Client(project=os.getenv("GCP_PROJECT_ID", "data-ai-mentorship-2026"))
    return _client


def _dataset() -> str:
    return os.getenv("BQ_DATASET", "movies")


def _table(name: str) -> str:
    project = os.getenv("GCP_PROJECT_ID", "data-ai-mentorship-2026")
    return f"`{project}.{_dataset()}.{name}`"


def resolve_entity_id(name: str) -> list[dict]:
    escaped_name = name.replace("\\", "\\\\").replace(":", "\\:")
    query = f"""
        SELECT entity_id, entity_name, release_year, director
        FROM {_table('DS-AI_mock')}
        WHERE SEARCH(entity_name, @name)
        ORDER BY release_year
    """
    job_config = bigquery.QueryJobConfig(
        query_parameters=[bigquery.ScalarQueryParameter("name", "STRING", escaped_name)]
    )
    return [dict(row) for row in get_client().query(query, job_config=job_config).result()]


def get_neighbors(entity_id: str) -> list[dict]:
    query = f"""
        SELECT e.entity_name, e.release_year, e.director, n.similarity, n.rank
        FROM {_table('neighbors_mock')} n
        JOIN {_table('DS-AI_mock')} e ON e.entity_id = n.neighbor_id
        WHERE n.entity_id = @entity_id
        ORDER BY n.rank
    """
    job_config = bigquery.QueryJobConfig(
        query_parameters=[bigquery.ScalarQueryParameter("entity_id", "STRING", entity_id)]
    )
    return [dict(row) for row in get_client().query(query, job_config=job_config).result()]


def get_movies_by_genre(top_genre: str) -> list[dict]:
    query = f"""
        SELECT entity_id, entity_name, release_year, director, top_genre
        FROM {_table('DS-AI_mock')}
        WHERE LOWER(top_genre) = LOWER(@top_genre)
        ORDER BY release_year DESC
        LIMIT 15
    """
    job_config = bigquery.QueryJobConfig(
        query_parameters=[bigquery.ScalarQueryParameter("top_genre", "STRING", top_genre)]
    )
    return [dict(row) for row in get_client().query(query, job_config=job_config).result()]


def get_genre_vectors(entity_ids: list[str]) -> list[dict]:
    query = f"""
        SELECT entity_id, entity_name, genre_vector, top_genre
        FROM {_table('DS-AI_mock')}
        WHERE entity_id IN UNNEST(@entity_ids)
    """
    job_config = bigquery.QueryJobConfig(
        query_parameters=[
            bigquery.ArrayQueryParameter("entity_ids", "STRING", entity_ids)
        ]
    )
    return [dict(row) for row in get_client().query(query, job_config=job_config).result()]
