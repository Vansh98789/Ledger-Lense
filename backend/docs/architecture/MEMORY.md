# Chat Memory

One session per user. Recent turns are kept verbatim, older turns are folded into a summary.

```mermaid
sequenceDiagram
    participant C as Client
    participant API as POST /api/chat
    participant DB as chat tables
    participant L as LLM
    C->>API: query
    API->>DB: load summary + messages after last_summarized_at
    API->>L: answer with summary + recent turns
    L-->>API: answer, confidence, citations
    API->>DB: save user + assistant messages
    API-->>C: response + trace_id
    API--)L: background: summarize older turns
    L--)DB: update summary, last_summarized_at
```

| Item | Value |
|---|---|
| Recent window | Last 5 messages stay verbatim |
| Summary trigger | 6 or more unsummarized messages (`RECENT_WINDOW + SUMMARIZE_THRESHOLD`) |
| Summary size | Under 150 words, keeps entities, metrics and figures |
| Runs | `BackgroundTasks`, never blocks the response |
| Full history | `GET /api/chat/history` returns every raw message |

Tables: [`chat_sessions`, `chat_messages`](../../app/db/README.md).
`confidence` can also be `CONVERSATIONAL` for non-document replies.
