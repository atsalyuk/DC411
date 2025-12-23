# DC 411

**Conversational Government Concierge for Washington, DC**

DC 411 is an AI-powered assistant that helps residents and businesses navigate DC government services, agencies, and regulations. Ask anything in natural language and get accurate, cited answers.

## Features

- Natural language Q&A about any DC government topic
- Identifies correct agencies and explains what to do
- Every answer is grounded in official DC sources
- Knowledge graph connecting agencies, services, documents, and regulations
- Generates artifacts (email drafts, checklists) with user approval

## Quick Start

### Prerequisites

- Python 3.11+
- Docker & Docker Compose
- Cerebras API key (for GLM-4.6)
- OpenAI API key (for embeddings)

### Setup

1. **Clone and configure environment**

```bash
cd DC411
cp .env.example .env
# Edit .env with your API keys
```

2. **Start PostgreSQL**

```bash
docker-compose up -d
```

3. **Install dependencies**

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -e ".[dev]"
```

4. **Seed the database**

```bash
python scripts/seed_agencies.py
```

5. **Run the API**

```bash
uvicorn dc411.main:app --reload
```

6. **Test it out**

```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Who handles business licenses in DC?"}'
```

## Architecture

```
┌─────────────────┐     ┌─────────────────┐
│   Web Chat UI   │────▶│    REST API     │
└─────────────────┘     └────────┬────────┘
                                 │
                    ┌────────────▼────────────┐
                    │     Intent Router       │
                    └────────────┬────────────┘
                                 │
          ┌──────────────────────┼──────────────────────┐
          │                      │                      │
┌─────────▼─────────┐  ┌─────────▼─────────┐  ┌─────────▼─────────┐
│  Knowledge Graph  │  │   Vector Store    │  │  Agency Directory │
│   (PostgreSQL)    │  │    (pgvector)     │  │   (PostgreSQL)    │
└───────────────────┘  └───────────────────┘  └───────────────────┘
                                 │
                    ┌────────────▼────────────┐
                    │   Reasoning Engine      │
                    │   (Cerebras GLM-4.6)    │
                    └────────────┬────────────┘
                                 │
                    ┌────────────▼────────────┐
                    │   Grounded Response     │
                    │   with Citations        │
                    └─────────────────────────┘
```

## Tech Stack

| Component | Technology |
|-----------|------------|
| Backend | Python + FastAPI |
| Database | PostgreSQL + pgvector |
| LLM | Cerebras Inference + GLM-4.6 |
| Embeddings | OpenAI text-embedding-3-small |
| Frontend | Next.js + React (coming soon) |

## API Endpoints

- `POST /chat` - Send a message, get a grounded response
- `GET /agencies` - List all DC agencies
- `GET /agencies/{id}` - Get agency details
- `GET /health` - Health check

## Project Structure

```
dc411/
├── src/dc411/
│   ├── api/           # FastAPI routes
│   ├── models/        # Pydantic schemas
│   ├── services/      # Business logic
│   ├── llm/           # LLM integration
│   ├── knowledge/     # Graph & vector search
│   └── db/            # Database layer
├── data/seed/         # Initial data
├── scripts/           # Utility scripts
└── tests/             # Test suite
```

## License

MIT

