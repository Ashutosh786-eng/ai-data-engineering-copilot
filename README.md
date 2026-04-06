# Data Engineering Copilot

> AI-powered copilot for analyzing, optimizing, and debugging data pipelines. Built for Azure Data Factory, Synapse Analytics, and Logic Apps.

![Python](https://img.shields.io/badge/Python-3.12-blue?logo=python&logoColor=white)
![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-009688?logo=fastapi&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Ready-2496ED?logo=docker&logoColor=white)
![Tests](https://img.shields.io/badge/Tests-163%20Passing-brightgreen?logo=pytest&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-yellow)

---

## Screenshots

| Dashboard | DAG Visualization |
|:---------:|:-----------------:|
| ![Dashboard](https://mercedes-benz.devinenterprise.com/attachments/f0e05a8d-697b-4b98-a39e-7dd22a4f331a/localhost_3000_150515.png) | ![DAG View](https://mercedes-benz.devinenterprise.com/attachments/6a0320ff-60ab-4b93-807a-91e2d63104c4/localhost_3000_150541.png) |

| Cost Analysis | Auto-Debug |
|:-------------:|:----------:|
| ![Cost Analysis](https://mercedes-benz.devinenterprise.com/attachments/31fa9bff-48d2-4dac-bd9f-1119a0ffe201/localhost_3000_150600.png) | ![Auto-Debug](https://mercedes-benz.devinenterprise.com/attachments/203d7cba-e9d2-4d8c-9ccf-10a0d9ebce30/localhost_3000_150641.png) |

---

## Table of Contents

- [Features](#features)
- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [Getting Started](#getting-started)
- [Docker Deployment](#docker-deployment)
- [Azure Cloud Deployment](#azure-cloud-deployment)
- [How It Works](#how-it-works)
- [API Reference](#api-reference)
- [Testing](#testing)
- [Demo Scenarios](#demo-scenarios)
- [Project Structure](#project-structure)
- [Configuration](#configuration)
- [Contributing](#contributing)
- [License](#license)

---

## Features

### Core Capabilities
| Feature | Description |
|---------|-------------|
| **Pipeline Upload & Parsing** | Upload JSON definitions of ADF, Synapse, and Logic App pipelines with auto-detection |
| **DAG Visualization** | Interactive force-directed graph view of pipeline activities and dependencies using D3.js |
| **Inefficiency Detection** | Identify redundant transformations, missing indexes, bad joins, and costly operations |
| **Optimization Suggestions** | AI-powered recommendations with impact levels and detailed explanations |
| **SQL & PySpark Code Generation** | Generate optimized code from natural language descriptions |
| **Chat Interface** | Context-aware conversational AI for pipeline questions |
| **Pipeline Comparison** | Side-by-side diff of two pipeline versions with highlighted changes |
| **Export Optimized JSON** | Download pipeline with all applied optimizations |

### Advanced Features
| Feature | Description |
|---------|-------------|
| **Auto-Debug** | Root cause analysis for pipeline failures across 8 error categories (timeout, connectivity, auth, OOM, deadlock, schema drift, data type, throttling) with fix steps and prevention tips |
| **Cost Optimization** | Azure-specific cost analysis for ADF, Synapse, and Logic Apps with monthly estimates, savings projections, and service tier recommendations |
| **Query Performance Analyzer** | Anti-pattern detection for SQL (10 patterns) and PySpark (9 patterns) with complexity analysis and performance scoring (0-100) |

---

## Architecture

```
                    +-------------------+
                    |    React 18 UI    |
                    |  (D3.js, Axios)   |
                    +--------+----------+
                             |
                        REST API (JSON)
                             |
                    +--------v----------+
                    |  FastAPI Backend   |
                    |  (Python 3.12)    |
                    +--------+----------+
                             |
              +--------------+--------------+
              |              |              |
     +--------v---+  +-------v----+  +------v-------+
     |  Services   |  |  LLM Layer |  |   Database   |
     |             |  |            |  |              |
     | - Parser    |  | OpenAI API |  | SQLite /     |
     | - Analyzer  |  | + Fallback |  | PostgreSQL   |
     | - Optimizer |  | Rules      |  |              |
     | - DAG       |  +------------+  +--------------+
     | - Debugger  |
     | - Cost      |
     | - Perf      |
     | - CodeGen   |
     | - Compare   |
     | - Export    |
     +-------------+
```

### Request Flow

```
User uploads JSON --> Parser (auto-detect type) --> Store in DB
                                                        |
                            +---------------------------+
                            v                           v
                     DAG Builder              Analysis Engine
                   (D3.js graph)          (15+ rule-based checks)
                                                   |
                                                   v
                                          Optimization Engine
                                        (AI-enhanced suggestions)
```

1. **Upload** - Parser detects pipeline type (ADF/Synapse/Logic App), extracts activities, dependencies, and policies, stores in database
2. **Analyze** - Rule engine scans for anti-patterns, AI enhances with contextual insights, returns health score (0-100) + categorized issues
3. **Optimize** - Identifies parallelization opportunities, incremental loading candidates, caching options with prioritized recommendations
4. **Debug** - Pattern matcher identifies error category with confidence level, provides root cause + fix steps + prevention
5. **Cost Analysis** - Estimates monthly costs using Azure pricing data, compares current vs. optimized costs

---

## Tech Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| **Frontend** | React 18, D3.js, React Router, Axios | Interactive UI with DAG visualization |
| **Backend** | Python 3.12, FastAPI, SQLAlchemy, Pydantic | REST API with type-safe data validation |
| **AI** | OpenAI API (GPT-4) | Contextual analysis with rule-based fallback |
| **Database** | SQLite (dev) / PostgreSQL (prod) | Pipeline and session storage |
| **Testing** | pytest, FastAPI TestClient | 163 unit + integration tests |
| **Deployment** | Docker (multi-stage), nginx | Production-ready containerization |

---

## Getting Started

### Prerequisites

- Python 3.10+
- Node.js 18+
- npm

### Quick Start

```bash
# Clone the repository
git clone <your-repo-url>
cd data-engineering-copilot

# Backend
cd backend
python -m venv venv
source venv/bin/activate    # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # Optional: add OPENAI_API_KEY for AI features
uvicorn app.main:app --reload --port 8000

# Frontend (in a new terminal)
cd frontend
npm install
npm start
```

- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Docs (Swagger)**: http://localhost:8000/docs

> **Note**: The app works fully without an OpenAI API key using built-in rule-based analysis. Set `OPENAI_API_KEY` in `.env` for enhanced AI-powered features.

---

## Docker Deployment

### Production

```bash
# Optional: set OpenAI API key
export OPENAI_API_KEY=your-key-here

# Build and run
docker-compose up --build

# Frontend at http://localhost (nginx)
# Backend API at http://localhost:8000
```

Production setup includes:
- Multi-stage Docker builds for optimized image sizes
- nginx serving frontend with gzip compression and security headers
- Non-root user execution in backend container
- Health checks on both services
- Automatic restart policies

### Development (with hot reload)

```bash
docker-compose -f docker-compose.dev.yml up --build

# Frontend at http://localhost:3000 (with hot reload)
# Backend at http://localhost:8000 (with auto-reload)
```

---

## Azure Cloud Deployment

### 1. Build and Push to Azure Container Registry

```bash
az acr login --name <registry-name>

docker-compose build
docker tag data-engineering-copilot-backend <registry-name>.azurecr.io/copilot-backend:latest
docker tag data-engineering-copilot-frontend <registry-name>.azurecr.io/copilot-frontend:latest
docker push <registry-name>.azurecr.io/copilot-backend:latest
docker push <registry-name>.azurecr.io/copilot-frontend:latest
```

### 2. Deploy to Azure Container Apps

```bash
az containerapp create \
  --name copilot-backend \
  --resource-group <rg-name> \
  --image <registry-name>.azurecr.io/copilot-backend:latest \
  --target-port 8000 \
  --env-vars OPENAI_API_KEY=<key> DATABASE_URL=<db-url>

az containerapp create \
  --name copilot-frontend \
  --resource-group <rg-name> \
  --image <registry-name>.azurecr.io/copilot-frontend:latest \
  --target-port 80
```

### 3. Production Environment Variables

```bash
OPENAI_API_KEY=<your-key>
OPENAI_MODEL=gpt-4
DATABASE_URL=postgresql://user:pass@host:5432/copilot
CORS_ORIGINS=https://your-domain.com
```

---

## How It Works

### Pipeline Parsing
The parser auto-detects pipeline type from JSON structure and extracts:
- **ADF**: Activities, dependencies, retry policies, type properties, inputs/outputs
- **Synapse**: Stored procedures, notebook references, linked services, Spark pools
- **Logic Apps**: Triggers, actions, runAfter dependencies, HTTP connectors

### Analysis Engine
A two-layer analysis approach:
1. **Rule-based**: 15+ checks for missing retry policies, full-table copies, sequential bottlenecks, missing timeouts, excessive HTTP calls, and more
2. **AI-enhanced**: GPT-4 provides contextual analysis tailored to the specific pipeline structure

The health score (0-100) reflects: critical issues (-20 each), warnings (-10 each), info (-3 each).

### Cost Estimation
Uses Azure pricing data to estimate monthly costs:

| Service | Pricing Model |
|---------|--------------|
| **ADF** | Orchestration ($1/1K runs) + Data Movement ($0.25/DIU-hour) + DataFlow ($0.268/vCore-hour) |
| **Synapse** | Dedicated Pool ($1.20/100 DWU-hour) + Serverless ($5/TB) + Spark ($0.16/vCore-hour) |
| **Logic Apps** | Standard ($0.000025/execution) + Connectors ($0.000125/call) |

### Auto-Debug Engine
Pattern matching against 8 error categories with regex-based detection:

| Category | Example Errors |
|----------|---------------|
| Timeout | Connection timeout, operation exceeded time limit |
| Connectivity | Connection refused, host unreachable |
| Authentication | Login failed, invalid credentials |
| Memory | OutOfMemoryError, GC overhead limit |
| Concurrency | Deadlock, lock timeout |
| Schema | Column not found, invalid schema |
| Data Type | Conversion failed, type mismatch |
| Throttling | Rate limit exceeded, too many requests |

Each match provides: root cause analysis, step-by-step fix instructions, and prevention recommendations.

---

## API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/pipelines` | Upload a pipeline JSON |
| `GET` | `/api/pipelines` | List all pipelines |
| `GET` | `/api/pipelines/{id}` | Get pipeline details |
| `DELETE` | `/api/pipelines/{id}` | Delete a pipeline |
| `GET` | `/api/pipelines/{id}/dag` | Get DAG visualization data |
| `GET` | `/api/pipelines/{id}/analyze` | Analyze pipeline for issues |
| `GET` | `/api/pipelines/{id}/optimize` | Get optimization suggestions |
| `GET` | `/api/pipelines/{id}/export` | Export optimized pipeline JSON |
| `GET` | `/api/pipelines/{id}/costs` | Cost optimization analysis |
| `POST` | `/api/pipelines/{id}/debug` | Auto-debug a pipeline error |
| `POST` | `/api/analysis/performance` | Analyze SQL/PySpark query performance |
| `POST` | `/api/chat/sessions` | Create a chat session |
| `GET` | `/api/chat/sessions` | List chat sessions |
| `POST` | `/api/chat/sessions/{id}/messages` | Send a chat message |
| `POST` | `/api/codegen` | Generate SQL or PySpark code |
| `POST` | `/api/compare` | Compare two pipelines |
| `GET` | `/api/health` | Health check |

Full interactive documentation available at `/docs` (Swagger UI) when the backend is running.

---

## Testing

```bash
cd backend
pip install pytest
python -m pytest tests/ -v
```

**163 tests** covering:

| Test Suite | Tests | Coverage |
|-----------|-------|----------|
| `test_parser.py` | 21 | Pipeline type detection, ADF/Synapse/Logic App parsing |
| `test_analyzer.py` | 13 | Issue detection, health scoring, dependency analysis |
| `test_dag.py` | 13 | Node/edge creation, DAG structure validation |
| `test_debugger.py` | 20 | 8 error pattern categories, activity analysis |
| `test_cost_analyzer.py` | 18 | ADF/Synapse/Logic App cost estimation |
| `test_performance_analyzer.py` | 32 | 10 SQL + 9 PySpark anti-patterns, scoring |
| `test_compare.py` | 14 | Pipeline diffing and comparison |
| `test_export.py` | 7 | Optimized JSON export with policies |
| `test_api.py` | 18 | Integration tests for all API endpoints |
| **Total** | **163** | **All passing** |

---

## Demo Scenarios

Three ready-to-use demo scenarios are included in `demo/scenarios/`:

### 1. Pipeline Optimization (`01_pipeline_optimization.json`)
Upload an unoptimized ADF pipeline with common anti-patterns:
- 5 sequential activities that could be parallelized
- Full-table copies (`SELECT *`) without incremental loading
- Missing retry policies on all activities
- No timeout configurations
- Over-provisioned DataFlow compute

**Expected results**: Analyzer detects 5+ issues, optimizer suggests incremental loading (40-60% savings), parallelization, and retry policies.

### 2. Query Performance Analysis (`02_query_performance.json`)
Three queries with anti-patterns:
- **SQL**: `SELECT *`, leading wildcard `LIKE '%value'`, cursors, multiple JOINs
- **PySpark**: `collect()`, `toPandas()`, Python loops instead of DataFrame ops

**Expected results**: Performance scores between 30-70/100, specific rewrite suggestions for each anti-pattern.

### 3. Auto-Debug Flow (`03_debugging_flow.json`)
Three failure scenarios:
- Database connection timeout (Pre-Login handshake failure)
- Authentication failure (invalid service account credentials)
- Spark OOM error (GC overhead limit exceeded)

**Expected results**: Each error matched to correct category with high confidence, root cause analysis, and fix steps.

---

## Project Structure

```
data-engineering-copilot/
├── backend/
│   ├── app/
│   │   ├── main.py                    # FastAPI entry point with lifespan
│   │   ├── config.py                  # Environment-based configuration
│   │   ├── database.py                # SQLAlchemy setup
│   │   ├── models/                    # Database models
│   │   ├── schemas/                   # Pydantic request/response schemas
│   │   ├── routers/
│   │   │   ├── pipelines.py           # Pipeline CRUD + analysis + debug + costs
│   │   │   ├── analysis.py            # Standalone performance analysis
│   │   │   ├── chat.py                # Chat sessions and messages
│   │   │   ├── codegen.py             # SQL/PySpark code generation
│   │   │   └── compare.py             # Pipeline comparison
│   │   ├── services/
│   │   │   ├── parser.py              # Pipeline JSON parsing
│   │   │   ├── analyzer.py            # Inefficiency detection engine
│   │   │   ├── optimizer.py           # Optimization recommendation engine
│   │   │   ├── dag.py                 # DAG graph construction
│   │   │   ├── debugger.py            # Auto-debug (8 error categories)
│   │   │   ├── cost_analyzer.py       # Azure cost estimation
│   │   │   ├── performance_analyzer.py # SQL/PySpark anti-pattern detection
│   │   │   ├── chat.py                # Chat with LLM context
│   │   │   ├── codegen.py             # Code generation service
│   │   │   ├── compare.py             # Pipeline diff engine
│   │   │   └── export.py              # Optimized JSON export
│   │   └── utils/
│   │       └── llm.py                 # OpenAI API client with fallback
│   ├── tests/                         # 163 unit + integration tests
│   ├── sample_pipelines/              # Sample pipeline JSON files
│   ├── requirements.txt
│   └── Dockerfile                     # Multi-stage (production + development)
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── Sidebar.js             # Navigation sidebar
│   │   │   └── DAGVisualization.js    # D3.js force-directed graph
│   │   ├── pages/
│   │   │   ├── Dashboard.js           # Home dashboard
│   │   │   ├── Upload.js              # Pipeline upload (drag & drop)
│   │   │   ├── PipelineView.js        # DAG, analysis, costs, debug
│   │   │   ├── Chat.js                # Chat interface
│   │   │   ├── CodeGen.js             # Code generator
│   │   │   └── Compare.js             # Pipeline comparison
│   │   └── services/api.js            # Axios API client
│   ├── nginx.conf                     # Production nginx config
│   ├── package.json
│   └── Dockerfile                     # Multi-stage (nginx + dev)
├── demo/scenarios/                    # Demo scenario files
├── docker-compose.yml                 # Production deployment
├── docker-compose.dev.yml             # Development with hot reload
├── .gitignore
└── README.md
```

---

## Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `OPENAI_API_KEY` | _(empty)_ | OpenAI API key for AI-powered features |
| `OPENAI_MODEL` | `gpt-4` | OpenAI model to use |
| `DATABASE_URL` | `sqlite:///copilot.db` | Database connection string |
| `CORS_ORIGINS` | `http://localhost:3000` | Allowed CORS origins (comma-separated) |

---

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

## License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.

---

## Acknowledgements

- [FastAPI](https://fastapi.tiangolo.com/) - High-performance Python web framework
- [React](https://react.dev/) - UI component library
- [D3.js](https://d3js.org/) - Data-driven graph visualization
- [OpenAI](https://openai.com/) - GPT-4 language model API
- [SQLAlchemy](https://www.sqlalchemy.org/) - Python SQL toolkit and ORM

---

<p align="center">
  Built with Python, React, and AI
</p>
