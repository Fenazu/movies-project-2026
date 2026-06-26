from langchain_core.tools import tool
from chatbot.data import bigquery_client as bq


@tool
def resolve_entity(name: str) -> str:
    """Look up a movie by name in the BigQuery catalog (DS-AI_mock table) and return its entity_id.
    Returns a single entity_id if exactly one match is found, a list of candidates (title, year,
    director) if multiple movies share the same name, or a not-found message if no match exists.
    Always call this before get_similar_movies."""
    candidates = bq.resolve_entity_id(name)
    if not candidates:
        return f"Movie '{name}' not found in the catalog."
    if len(candidates) == 1:
        return candidates[0]["entity_id"]
    options = "; ".join(
        f"{c['entity_name']} ({c['release_year']}, dir. {c['director']}) → id={c['entity_id']}"
        for c in candidates
    )
    return f"Multiple matches found: {options}. Ask the user which one they mean before proceeding."


@tool
def get_similar_movies(entity_id: str) -> list[dict]:
    """Return the top similar movies for the given entity_id, ranked by genre similarity."""
    return bq.get_neighbors(entity_id)


@tool
def get_genre_vector(entity_id: str) -> list[dict]:
    """Return the genre vector and top genre for a movie. Use for style recommendations or comparisons."""
    return bq.get_genre_vectors([entity_id])


@tool
def get_movies_by_genre(top_genre: str) -> list[dict]:
    """Return movies that share the same top genre. Call after get_genre_vector to obtain the top_genre value."""
    return bq.get_movies_by_genre(top_genre)
