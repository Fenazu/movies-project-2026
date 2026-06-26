"""
Enriquece filmes_genero_probabilidades.csv com colunas director e release_year
consultando a API SPARQL do Wikidata pelos QIDs do CSV.
"""
import csv
import time
import requests

INPUT_CSV = "filmes_genero_probabilidades.csv"
OUTPUT_CSV = "filmes_genero_probabilidades_enriched.csv"

SPARQL_ENDPOINT = "https://query.wikidata.org/sparql"
HEADERS = {"User-Agent": "movies-project-2026/1.0 (enrichment script)"}
BATCH_SIZE = 150


def query_wikidata(qids: list[str]) -> dict[str, dict]:
    values = " ".join(f"wd:{qid}" for qid in qids)
    query = f"""
    SELECT ?item ?directorLabel (YEAR(MIN(?date)) AS ?year) WHERE {{
      VALUES ?item {{ {values} }}
      OPTIONAL {{ ?item wdt:P57 ?director. }}
      OPTIONAL {{ ?item wdt:P577 ?date. }}
      SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en". }}
    }}
    GROUP BY ?item ?directorLabel
    """
    resp = requests.get(
        SPARQL_ENDPOINT,
        params={"query": query, "format": "json"},
        headers=HEADERS,
        timeout=60,
    )
    resp.raise_for_status()
    data = resp.json()

    results: dict[str, dict] = {}
    for row in data["results"]["bindings"]:
        qid = row["item"]["value"].split("/")[-1]
        director = row.get("directorLabel", {}).get("value", "")
        year = row.get("year", {}).get("value", "")
        # Se já existe entrada, mantém (pode haver múltiplos diretores)
        if qid not in results:
            results[qid] = {"director": director, "release_year": year}
        elif director and not results[qid]["director"]:
            results[qid]["director"] = director
    return results


def main():
    with open(INPUT_CSV, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    entity_ids = [r["entity_id"] for r in rows]
    print(f"Total de filmes: {len(entity_ids)}")

    metadata: dict[str, dict] = {}
    total_batches = (len(entity_ids) + BATCH_SIZE - 1) // BATCH_SIZE

    for i in range(0, len(entity_ids), BATCH_SIZE):
        batch = entity_ids[i : i + BATCH_SIZE]
        batch_num = i // BATCH_SIZE + 1
        print(f"Lote {batch_num}/{total_batches} ({len(batch)} filmes)...", end=" ", flush=True)
        try:
            batch_result = query_wikidata(batch)
            metadata.update(batch_result)
            print(f"OK ({len(batch_result)} encontrados)")
        except Exception as e:
            print(f"ERRO: {e}")
        time.sleep(1)  # respeita rate limit do Wikidata

    found = sum(1 for eid in entity_ids if metadata.get(eid, {}).get("director"))
    print(f"\nMetadados: {len(metadata)} filmes retornados, {found} com diretor preenchido")

    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
        fieldnames = ["entity_id", "entity_name", "director", "release_year", "genre_vector", "top_genre"]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            eid = row["entity_id"]
            meta = metadata.get(eid, {})
            writer.writerow({
                "entity_id": eid,
                "entity_name": row["entity_name"],
                "director": meta.get("director", ""),
                "release_year": meta.get("release_year", ""),
                "genre_vector": row["genre_vector"],
                "top_genre": row["top_genre"],
            })

    print(f"Arquivo salvo: {OUTPUT_CSV}")


if __name__ == "__main__":
    main()
