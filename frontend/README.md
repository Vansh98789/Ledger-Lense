# LedgerLens Frontend

The web client for [LedgerLens](../README.md), a financial document Q&A system. Users upload PDFs such as 10-Qs and earnings releases, wait for them to be indexed, and ask questions in plain English. Answers come back with page citations, a confidence label, and a thumbs up/down control that feeds the evaluation loop.

Built with Next.js 16 (App Router), React 19, TypeScript, and Tailwind CSS 4.

## Features

- Email and password sign up and sign in with JWT sessions
- Drag-and-drop PDF upload with live ingestion status (`QUEUED`, `EXTRACTING`, `COMPLETED`, `FAILED`)
- Multi-document scoping for each question
- Answers with page-level source citations and a `HIGH` / `MEDIUM` / `LOW` confidence badge
- Per-answer feedback linked to a Langfuse trace, so a bad rating can be traced to the exact retrieval and generation run

## Quickstart

Requirements: Node.js 20 or later, and the [backend](../backend) running on port 8000.

```bash
cd frontend
cp .env.local.example .env.local   # PowerShell: Copy-Item .env.local.example .env.local
npm install
npm run dev
```

Open <http://localhost:3000>.

### Configuration

| Variable | Default | Description |
|---|---|---|
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000` | Backend base URL, without a trailing slash |

`NEXT_PUBLIC_` variables are embedded in the browser bundle. Never put secrets in them.

### Scripts

| Command | Description |
|---|---|
| `npm run dev` | Start the dev server |
| `npm run build` | Create a production build |
| `npm run start` | Serve the production build |
| `npm run lint` | Run ESLint |

## Project structure

```
frontend/
├── app/            Routes (landing, auth, dashboard, chat), layout, global CSS
├── components/     Shared UI (Logo)
├── lib/api.ts      Typed API client and session helpers
└── docs/           Architecture documentation
```

## Pages

| Route | Access | Description |
|---|---|---|
| `/` | Public | Landing page |
| `/auth/signup`, `/auth/signin` | Public | Account creation and login |
| `/dashboard` | Signed in | Upload documents and track indexing |
| `/chat` | Signed in | Ask questions about selected documents |

## Documentation

- [Architecture](docs/ARCHITECTURE.md): data flow, state management, API contract, design decisions and trade-offs, known limitations
- [Root README](../README.md): the backend RAG pipeline and its evaluation results

## Deployment

Deploy to Vercel with **Root Directory** set to `frontend` and `NEXT_PUBLIC_API_URL` set to your backend URL. The backend must allow your frontend origin in its CORS settings.

## Notes for contributors

This project uses a Next.js version with changes from earlier releases. Before changing framework-level code, read the bundled docs in `node_modules/next/dist/docs/`. See [AGENTS.md](AGENTS.md).
