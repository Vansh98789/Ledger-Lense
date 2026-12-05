# Router

`router_node` (`app/router_node.py`) decides whether a message needs the document agent.

```mermaid
flowchart LR
    M[Message + memory] --> L[LLM, structured output]
    L -- CONVERSATIONAL --> C[Direct reply]
    L -- AGENT --> A[Agent loop]
    L -. parse error .-> A
```

| Route | For | Cost |
|---|---|---|
| `CONVERSATIONAL` | Greetings, thanks, "what can you do?" | One LLM call, no retrieval |
| `AGENT` | Anything that could be in a document | Retrieval, tools, calculator |

Failure-safe: if the output is unparseable or the structured call fails, it routes to `AGENT`, so a document question is never answered without grounding.

Prompt: `prompts/v1/router_node.txt`. Traced with Langfuse `@observe`.
