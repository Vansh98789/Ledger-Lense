                    User Query
                        │
                        ▼
               [1. Router Node]
         ┌──────────────┼──────────────┐
         ▼                             ▼
    Conversational          Complex / Math / Multi-Hop
   (0 tool calls)           (LangGraph Agent Loop, max 4 steps)
                                       │
                        ┌──────────────▼──────────────┐
                        │  2. Reason & Call Tools     │◀──┐
                        │     (LLM with bound tools)  │   │
                        └──────────────┬──────────────┘   │
                                       │                  │ (If more data /
                        ┌──────────────▼──────────────┐   │  low retrieval
                        │  3. Execute Tools           │───┘  score → rewrite)
                        │   • search_financial_docs   │
                        │   • calculate_math (AST)    │
                        │   • get_document_page       │
                        └──────────────┬──────────────┘
                                       │ (Ready or hit max_steps)
                                       ▼
                        ┌─────────────────────────────┐
                        │  4. Grounding & Math Check  │ ──▶ Final Answer + Citations
                        └─────────────────────────────┘