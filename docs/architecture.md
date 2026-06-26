# Chatbot de Recomendação de Filmes — Documentação de Arquitetura

## Visão Geral

Este documento descreve a arquitetura e o funcionamento do componente de IA do projeto de recomendação de filmes. O chatbot é o consumidor final do pipeline de dados: lê as tabelas de saída produzidas pelo time de Data Science no BigQuery e as usa para responder perguntas do usuário em linguagem natural.

```
Wikipedia API → Batch → BigQuery (raw) → Modelo DS → BigQuery (output) → Chatbot API → Usuário
                                                                                ↑
                                                                          (este projeto)
```

---

## Responsabilidade do time de IA

O time de IA **não treina modelos nem processa dados**. Suas responsabilidades são:

1. Ler as tabelas de saída do time de DS no BigQuery
2. Expor essas tabelas como tools para um agente LLM
3. Formatar a resposta em linguagem natural via LLM

---

## Contrato de dados (DS → IA)

O chatbot depende de duas tabelas no dataset `movies` do BigQuery. Estas tabelas são produzidas e mantidas pelo time de DS.

### `DS-AI_mock` — vetores de gênero

Uma linha por filme.

| Coluna | Tipo | Descrição |
|---|---|---|
| `entity_id` | STRING | Identificador único do filme (Wikidata QID) |
| `entity_name` | STRING | Nome legível (ex.: "Inception") |
| `release_year` | INTEGER | Ano de lançamento — usado para desambiguação de títulos duplicados |
| `director` | STRING | Diretor do filme — usado para desambiguação de títulos duplicados |
| `genre_vector` | JSON | Mapa gênero → peso (multi-hot L1-normalizado). Apenas gêneros presentes no filme, valores somam 1.0 |
| `top_genre` | STRING | Gênero de maior peso |

Exemplo de `genre_vector`:
```json
{"Action": 0.333, "Adventure": 0.0, "Comedy": 0.0, "Drama": 0.0,
 "Fantasy": 0.0, "Romance": 0.0, "Sci-Fi": 0.333, "Thriller": 0.333}
```

> **Método de geração:** os vetores usam codificação **multi-hot com normalização L1** (via `MultiLabelBinarizer`). Cada gênero presente recebe peso igual; o peso final é proporcional ao número de gêneros do filme. TF-IDF foi descartado porque seu componente IDF penalizaria gêneros comuns (como "Drama") que são sinais válidos de similaridade.

### `neighbors_mock` — top-K vizinhos pré-computados

Uma linha por par (filme, vizinho). Evita cálculo de distância em tempo real.

| Coluna | Tipo | Descrição |
|---|---|---|
| `entity_id` | STRING | Filme de origem |
| `neighbor_id` | STRING | Filme vizinho |
| `similarity` | FLOAT | Score de similaridade coseno (maior = mais parecido) |
| `rank` | INTEGER | Posição do vizinho (começa em 1, sem buracos) |

---

## Arquitetura do chatbot

O chatbot é construído com **LangGraph** e usa **3 agentes especializados** em sequência, cada um com responsabilidade isolada. Dois deles seguem o padrão **ReAct** (com tools); o primeiro usa saída estruturada para classificação.

### Estrutura de arquivos

```
movies-project-2026/
├── main.py                  # entrypoint — loop de conversa no terminal
├── chatbot/
│   ├── __init__.py          # exporta build_graph()
│   ├── graph.py             # define e compila o StateGraph com 3 agentes
│   ├── state.py             # ChatState: mensagens + entity_id + movie_name
│   ├── nodes.py             # nós dos 3 agentes + parse_entity + funções de roteamento
│   ├── tools.py             # tools BigQuery decoradas com @tool
│   ├── bigquery_client.py   # queries parametrizadas ao BigQuery
│   └── prompts.py           # prompts individuais para cada agente
├── scripts/
│   ├── generate_genre_vectors.py  # gera DS-AI_mock a partir do CSV mock
│   └── compute_neighbors_mock.py  # gera neighbors_mock a partir de DS-AI_mock
├── docs/
│   ├── architecture.md      # este documento
│   └── graph.md             # diagrama Mermaid do grafo
└── .env                     # variáveis de ambiente (não versionado)
```

### Grafo — 3 agentes em sequência

```
START → classify_intent → entity_resolver ⇄ tools → parse_entity → recommend ⇄ tools → END
```

O diagrama completo está em [`docs/graph.md`](graph.md).

| Nó | Padrão | Tools | Responsabilidade |
|---|---|---|---|
| `classify_intent` | LLM · saída estruturada | nenhuma | Classifica `in_scope` / `out_of_scope`. Extrai nome do filme. Responde diretamente quando fora do escopo |
| `entity_resolver` | ReAct | `resolve_entity` | Verifica se o filme existe. Trata not_found e desambiguação |
| `parse_entity` | Lógica | — | Extrai `entity_id` do resultado da tool e roteia |
| `recommend` | ReAct | `get_similar_movies` | Busca filmes similares e responde em linguagem natural |

### Tools disponíveis por agente

| Tool | Agente | O que faz | Tabela BQ |
|---|---|---|---|
| `resolve_entity` | `entity_resolver` | Busca filme por nome. Retorna QID único, lista de candidatos se ambíguo, ou not found | `DS-AI_mock` |
| `get_similar_movies` | `recommend` | Retorna vizinhos com `entity_name`, `release_year`, `director`, `similarity`, `rank` | `neighbors_mock` + `DS-AI_mock` |

---

## Fluxo de uma pergunta

### Exemplo — pergunta dentro do escopo

**"Filmes parecidos com Inception"**
```
classify_intent  → {intent: "in_scope", movie_name: "Inception"}
entity_resolver  → resolve_entity("Inception") → "Q25188"
parse_entity     → entity_id = "Q25188"
recommend        → get_similar_movies("Q25188") → [
                     {entity_name: "The Matrix",     release_year: 1999, similarity: 0.87},
                     {entity_name: "Shutter Island", release_year: 2010, similarity: 0.71},
                   ]
                 → resposta em linguagem natural
```

### Exemplo — título ambíguo

**"Filmes parecidos com Titanic"**
```
classify_intent  → {intent: "in_scope", movie_name: "Titanic"}
entity_resolver  → resolve_entity("Titanic") → "Multiple matches found:
                     Titanic (1943, dir. Herbert Selpin) → id=Q12345
                     Titanic (1997, dir. James Cameron)  → id=Q44871"
                 → agente pergunta ao usuário qual Titanic (turn termina)

[próximo turn — usuário responde "o de 1997"]
classify_intent  → {intent: "in_scope", movie_name: "Titanic 1997"}
entity_resolver  → resolve_entity("Titanic 1997") → "Q44871"
parse_entity     → entity_id = "Q44871"
recommend        → get_similar_movies("Q44871") → [...]
```

### Exemplo — fora do escopo

**"me dê filmes do Adam Sandler"**
```
classify_intent  → {intent: "out_of_scope",
                    response: "Só consigo recomendar filmes similares a um filme que você escolher,
                               com base no gênero. Tente: quais filmes são parecidos com Inception?"}
                 → END (turn termina com a mensagem de redirecionamento)
```

O LLM nunca recebe SQL nem acessa o BigQuery diretamente — recebe apenas os dados estruturados retornados pelas tools.

---

## Estado do grafo (ChatState)

```python
class ChatState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    entity_id: Optional[str]   # preenchido por parse_entity após resolução bem-sucedida
    movie_name: Optional[str]  # preenchido por classify_intent quando in_scope
```

`entity_id` e `movie_name` persistem no estado entre nós do mesmo turn e são reutilizados pelos agentes seguintes via system prompt.

---

## Variáveis de ambiente

| Variável | Descrição |
|---|---|
| `FUEL_API_KEY` | Chave da API do LLM (via proxy Fuelix) |
| `BASE_URL` | URL base do proxy (`https://proxy.fuelix.ai`) |
| `GCP_PROJECT_ID` | ID do projeto no Google Cloud |
| `BQ_DATASET` | Dataset do BigQuery (default: `movies`) |
| `LANGSMITH_API_KEY` | Chave do LangSmith para tracing (opcional) |
| `LANGSMITH_PROJECT` | Nome do projeto no LangSmith |

---

## Como executar

```bash
# instalar dependências
pip install -r requirements.txt

# configurar variáveis de ambiente
cp .env.example .env
# editar .env com as credenciais

# (uma vez) popular as tabelas mock no BigQuery
python scripts/generate_genre_vectors.py
python scripts/compute_neighbors_mock.py

# rodar o chatbot no terminal
python main.py
```

---

## Dependências

| Pacote | Uso |
|---|---|
| `langgraph` | Orquestração do grafo ReAct |
| `langchain-openai` | Integração com LLM via proxy Fuelix |
| `langchain-core` | Tipos base (mensagens, tools, estado) |
| `google-cloud-bigquery` | Leitura das tabelas do DS |
| `scikit-learn` | Geração dos vetores de gênero (scripts) |
| `numpy` | Operações matriciais (scripts) |
| `python-dotenv` | Carregamento de variáveis de ambiente |
