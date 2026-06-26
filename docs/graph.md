# Chatbot Graph — Fluxo de Execução (ReAct)

## Diagrama

```mermaid
flowchart TD
    START([START]):::terminal --> CI

    CI(["**classify_intent**\n─────────────\nLLM · saída estruturada\nidentifica intenção e filme"]):::llm

    CI -->|out_of_scope| END_NODE([END]):::terminal
    CI -->|in_scope| ER

    ER(["**entity_resolver**\n─────────────\nReAct\nverifica existência e\ndesambiguação"]):::llm
    ER -->|tool_call| ERT["**entity_resolver_tools**\n─────────────\nresolve_entity"]:::bq
    ERT -->|ToolMessage| ER
    ER -->|sem tool_calls| PE

    PE(["**parse_entity**\n─────────────\nextrai entity_id\ndas mensagens"]):::internal
    PE -->|não resolvido| END_NODE
    PE -->|entity_id ok| REC

    REC(["**recommend**\n─────────────\nReAct\nbusca e formata\nrecomendações"]):::llm
    REC -->|tool_call| RT["**recommend_tools**\n─────────────\nget_similar_movies"]:::bq
    RT -->|ToolMessage| REC
    REC -->|resposta final| END_NODE

    classDef llm      fill:#c5b8f7,stroke:#7c6dc9,color:#1a1a2e,font-size:13px
    classDef bq       fill:#b8e0f7,stroke:#5a9fc9,color:#1a1a2e,font-size:13px
    classDef internal fill:#d4edda,stroke:#5a9c6d,color:#1a1a2e,font-size:13px
    classDef terminal fill:#4a90d9,stroke:#2c6ba0,color:#fff,font-size:14px
```

---

## Nós do grafo

| Nó | Tipo | Responsabilidade |
|---|---|---|
| `classify_intent` | LLM · saída estruturada | Classifica a pergunta como `in_scope` ou `out_of_scope`. Extrai o nome do filme quando in_scope. Responde diretamente quando out_of_scope |
| `entity_resolver` | ReAct | Chama `resolve_entity` para verificar se o filme existe no catálogo. Trata not_found e ambiguidade |
| `entity_resolver_tools` | ToolNode | Executa `resolve_entity` |
| `parse_entity` | Lógica | Extrai o `entity_id` do resultado da tool. Roteia para `recommend` se resolvido, ou END se não |
| `recommend` | ReAct | Chama `get_similar_movies` e formula a resposta em linguagem natural |
| `recommend_tools` | ToolNode | Executa `get_similar_movies` |

---

## Tools disponíveis por agente

| Tool | Agente | Entrada | Saída | Tabela BQ |
|---|---|---|---|---|
| `resolve_entity` | `entity_resolver` | `name: str` | `entity_id` único, lista de candidatos se ambíguo, ou mensagem de not found | `DS-AI_mock` |
| `get_similar_movies` | `recommend` | `entity_id: str` | `list[dict]` com `entity_name`, `release_year`, `director`, `similarity`, `rank` | `neighbors_mock` + `DS-AI_mock` |

---

## Saída estruturada do `classify_intent`

```json
// in_scope
{"intent": "in_scope", "movie_name": "Inception", "response": null}

// out_of_scope
{"intent": "out_of_scope", "movie_name": null, "response": "Só consigo recomendar filmes com base em gênero. Tente: quais filmes são parecidos com Inception?"}
```

---

## Estado do grafo

```python
class ChatState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    entity_id: Optional[str]   # preenchido pelo parse_entity após resolve_entity retornar QID único
    movie_name: Optional[str]  # preenchido pelo classify_intent quando in_scope
```
