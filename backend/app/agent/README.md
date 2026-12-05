# Agent

LangGraph agent that routes a question, gathers evidence with tools, does math in code, then writes a cited answer.

```mermaid
flowchart TD
    Q[User query] --> R{Router node}
    R -- CONVERSATIONAL --> C[Conversation answer<br/>no tools, no citations]
    R -- AGENT --> A[Agent node<br/>LLM with bound tools]
    A -- tool calls, under 8 steps --> T[Tool node]
    T --> A
    A -- done or step cap --> F[Final answer node]
    F --> OUT[Answer + confidence + citations + tool_steps]
    C --> OUT
```

## Tools

| Tool | Purpose | Scope |
|---|---|---|
| `search_financial_docs(query)` | Hybrid vector + BM25 search, cross-encoder rerank, top 5 | `user_id` + selected `doc_ids` |
| `get_document_page(page_number)` | All chunks of one page (split tables, missing headers) | `user_id` + selected `doc_ids` |
| `calculate_math(expression, label)` | AST-sandboxed arithmetic (`+ - * / // % **`, `round abs min max`) | No `eval`, exponent cap 100 |


## Design decisions

| Decision | Why |
|---|---|
| Math runs in code, never in the LLM | Margins, growth and ratios must be exact and show their formula |
| Tools are built per request with `user_id` baked in | The model cannot query another user's documents |
| Pending calculator calls run before the final answer | The step cap used to drop the last calculation |
| Search by content terms, not page numbers | Queries like "page 5" pulled in unrelated pages |
| Prompt versions in `prompts/v1..v3` | Behavior changes are diffable and evaluable |



## Measured results (ACME multimodal set, 25 cases, prompt `v3`)

| Metric | Result |
|---|---|
| Retrieval hit | 92.0% (23/25) |
| Answer correctness | 88.0% (22/25) |
| Calculator used | 84.0% (21/25) |
| Faithfulness | 60.0% (15/25), mostly judge limits, see the [changelog](../../../evals/step_10_agent_thinking_test/CHANGELOG.md) |
