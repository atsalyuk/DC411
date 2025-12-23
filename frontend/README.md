# DC 411 Frontend

Next.js chat interface for DC 411.

## Setup

```bash
cd frontend
npm install
npm run dev
```

The frontend runs on http://localhost:3000 and proxies API requests to http://localhost:8000.

## Development

Make sure the backend is running:

```bash
# From project root
uvicorn dc411.main:app --reload
```

Then start the frontend:

```bash
cd frontend
npm run dev
```

## Features

- Chat interface with natural language input
- Citation panel showing source links
- Suggested actions (visit website, call)
- Confidence indicators
- Responsive design

