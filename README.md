<div align="center">

# 🧬 MutXplorer

### An Integrated Machine Learning Platform for Mutation Hotspot Detection in Coding and Non-Coding Genomic Regions

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.103%2B-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-18.3-61DAFB?logo=react&logoColor=white)](https://react.dev)
[![XGBoost](https://img.shields.io/badge/XGBoost-1.7%2B-FF6600?logo=xgboost&logoColor=white)](https://xgboost.readthedocs.io)
[![SHAP](https://img.shields.io/badge/SHAP-0.44%2B-FF4B4B)](https://shap.readthedocs.io)
[![DuckDB](https://img.shields.io/badge/DuckDB-0.9%2B-FFF000?logo=duckdb&logoColor=black)](https://duckdb.org)
[![Docker](https://img.shields.io/badge/Docker-Ready-2496ED?logo=docker&logoColor=white)](https://docker.com)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE.md)

[**Live Demo**](#) · [**API Docs**](http://localhost:5000/docs) · [**Report Bug**](https://github.com/your-org/mutxplorer/issues) · [**Request Feature**](https://github.com/your-org/mutxplorer/issues)

</div>

---

## 📋 Table of Contents

- [Overview](#-overview)
- [Key Features](#-key-features)
- [Architecture](#-architecture)
- [Tech Stack](#-tech-stack)
- [Quick Start](#-quick-start)
  - [Prerequisites](#prerequisites)
  - [Installation](#installation)
  - [Running the Application](#running-the-application)
- [Project Structure](#-project-structure)
- [ML Pipeline](#-ml-pipeline)
- [API Reference](#-api-reference)
- [Configuration](#-configuration)
- [Docker Deployment](#-docker-deployment)
- [Contributing](#-contributing)
- [License](#-license)

---

## 🔬 Overview

**MutXplorer** is a full-stack bioinformatics platform that leverages hybrid ensemble machine learning to detect mutation hotspots across **both coding and non-coding regions** of the human genome. It integrates curated public genomic databases (ClinVar, COSMIC, gnomAD) with a Random Forest + XGBoost ensemble model, delivering **interpretable, SHAP-explained predictions** through a modern React dashboard.

> Designed for computational biologists and cancer genomics researchers who need a fast, reproducible, and scientifically transparent tool for large-scale variant analysis.

### What problem does it solve?

| Challenge | MutXplorer Solution |
|-----------|---------------------|
| Separate tools for coding vs non-coding analysis | Single unified ML model handles both |
| Black-box ML predictions | Every prediction explained with SHAP values |
| Slow annotation workflows | DuckDB-backed sub-second query engine |
| Manual report generation | Automated PDF + BioMedLM natural language summaries |
| Reproducibility | Fully containerised with Docker |

---

## ✨ Key Features

### 🤖 Machine Learning
- **Hybrid Ensemble Model** — Random Forest + XGBoost for robust hotspot prediction
- **Unified Coding/Non-Coding Analysis** — distinct feature sets per region type:
  - *Coding*: amino acid changes, protein domain location, conservation scores
  - *Non-Coding*: k-mer frequencies, GC content, splice-site distance, regulatory element overlap
- **SHAP Explainability** — per-prediction feature importance with summary, bar, and dependence plots
- **Async Large-Scale VCF Processing** — chunked background processing for files with >100 mutations

### 🗄️ Data & Database
- **DuckDB-Backed Query Engine** — analytical SQL on genomic data with sub-second latency
- **ClinVar Integration** — pre-loaded pathogenicity annotations for tens of thousands of variants
- **On-the-Fly Enrichment** — Ensembl & NCBI Entrez API fallback for live gene metadata
- **Result Caching** — in-memory cache for frequently queried genes (near-instant repeat lookups)

### 📊 Visualisation & Reporting
- **Interactive Genomic Track Viewer** — D3.js rendered mutation landscape plots
- **Plotly Dashboards** — scatter plots with confidence-coloured hotspot markers
- **PDF Report Generation** — downloadable reports with SHAP plots and statistical summaries
- **BioMedLM Summaries** — biomedical LLM-generated natural language interpretation of results

### 🔐 Platform
- **JWT Authentication** — secure user workspaces with persistent analysis history
- **Async FastAPI Backend** — handles concurrent requests with Uvicorn + Gunicorn
- **Docker + Nginx** — production-grade deployment in a single command

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                         MutXplorer Platform                         │
│                                                                     │
│  ┌──────────────┐     HTTP/JWT      ┌──────────────────────────┐   │
│  │   React UI   │ ◄────────────────► │       FastAPI            │   │
│  │  (Vite/TS)   │                   │   main.py  (port 5000)   │   │
│  │  port 3000   │                   └──────────┬───────────────┘   │
│  └──────────────┘                              │                    │
│                                    ┌───────────▼───────────────┐   │
│                                    │       Core Pipeline        │   │
│                                    │                            │   │
│                         ┌──────────┤  vcf_parser               │   │
│                         │          │  feature_engineer          │   │
│                         │          │  ml_models (RF + XGB)      │   │
│                         │          │  shap_visualizer           │   │
│                         │          │  report_generator          │   │
│                         │          │  pdf_generator             │   │
│                         │          │  biogpt_wrapper            │   │
│                         │          └──────────┬─────────────────┘   │
│                         │                     │                    │
│              ┌──────────▼──────┐  ┌──────────▼──────────────────┐ │
│              │  External APIs  │  │       DuckDB Storage         │ │
│              │                 │  │                              │ │
│              │  Ensembl REST   │  │  mutations table             │ │
│              │  NCBI Entrez   │  │  users / analyses tables     │ │
│              │  ClinVar FTP   │  │  ClinVar annotation cache    │ │
│              └─────────────────┘  └──────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────┘
```

### Backend Analysis Pipeline

```mermaid
graph TD
    A[User Request] --> B{Cache Hit?}
    B -- Yes --> C[Return Cached Result]
    B -- No --> D[Validate Gene / Parse VCF]
    D --> E[Fetch Gene Metadata\nEnsembl / NCBI]
    E --> F[Query DuckDB\nClinVar Variants]
    F --> G[Feature Engineering\ncoding + non-coding features]
    G --> H[Hybrid ML Model\nRandom Forest + XGBoost]
    H --> I[SHAP Value Extraction\nTop-3 Feature Attribution]
    I --> J[BioMedLM Summary\nNatural Language Report]
    J --> K[Assemble AnalysisResult]
    K --> L[Cache & Return JSON]
    L --> M[React Dashboard\nPlotly + SHAP Plots + PDF]
```

---

## 🛠️ Tech Stack

### Backend
| Component | Technology | Version |
|-----------|-----------|---------|
| API Framework | FastAPI + Uvicorn | ≥ 0.103 |
| ML Engine | scikit-learn + XGBoost | ≥ 1.3 / 1.7 |
| Explainability | SHAP | ≥ 0.44 |
| Database | DuckDB | ≥ 0.9 |
| NLP Summaries | BioMedLM (transformers) | ≥ 4.30 |
| Bioinformatics | Biopython | ≥ 1.81 |
| Reporting | ReportLab | ≥ 4.0 |
| Auth | python-jose + passlib | ≥ 3.3 / 1.7 |
| Production | Gunicorn + Nginx | ≥ 21.2 |

### Frontend
| Component | Technology | Version |
|-----------|-----------|---------|
| Framework | React + TypeScript | 18.3 |
| Build Tool | Vite | 5.4 |
| UI Components | Radix UI + shadcn/ui | - |
| Visualisation | Plotly.js + Recharts | 3.3 / 2.15 |
| State / Data | TanStack Query | 5.83 |
| Animations | Framer Motion | 12.33 |
| Forms | React Hook Form + Zod | 7.61 / 3.25 |
| Styling | Tailwind CSS | 3.4 |

---

## 🚀 Quick Start

### Prerequisites

| Requirement | Minimum Version |
|-------------|----------------|
| Python | 3.10+ |
| Node.js | 18+ |
| npm | 9+ |
| Git | any |
| Docker *(optional)* | 24+ |

### Installation

**1. Clone the repository**
```bash
git clone https://github.com/your-org/mutxplorer.git
cd mutxplorer
```

**2. Set up the Python environment**
```bash
# Create and activate virtual environment
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

**3. Configure environment variables**
```bash
cp .env.example .env
# Edit .env with your settings (see Configuration section)
```

**4. Install frontend dependencies**
```bash
cd frontend
npm install
cd ..
```

### Running the Application

#### Option A — One-command launcher (recommended)
```bash
python start.py
```
This automatically:
- Bootstraps the DuckDB schema
- Starts FastAPI backend on `http://localhost:5000`
- Starts React frontend on `http://localhost:3000`
- Opens the browser

#### Option B — Windows batch launcher
```bat
START_MUTXPLORER.bat
```

#### Option C — Manual (separate terminals)

*Terminal 1 — Backend:*
```bash
uvicorn main:app --host 0.0.0.0 --port 5000 --reload
```

*Terminal 2 — Frontend:*
```bash
cd frontend
npm run dev
```

#### Option D — Docker Compose
```bash
docker-compose up --build
```

Once running, visit:
- **Frontend** → `http://localhost:3000`
- **API Docs (Swagger)** → `http://localhost:5000/docs`
- **API Docs (ReDoc)** → `http://localhost:5000/redoc`

---

## 📁 Project Structure

```
mutxplorer/
├── main.py                    # FastAPI application entry point
├── start.py                   # Unified startup launcher
├── START_MUTXPLORER.bat       # Windows one-click launcher
├── run_app.ps1                # PowerShell launcher
├── requirements.txt           # Python dependencies
├── Dockerfile                 # Container definition
├── docker-compose.yml         # Multi-service orchestration
├── deployment.yaml            # Kubernetes manifest
├── nginx.conf                 # Production reverse proxy config
│
├── backend/                   # Backend package
│   ├── api/                   # Route handlers
│   ├── db/                    # DuckDB connection & bootstrap
│   ├── data_ingestion/        # ClinVar / Ensembl data loaders
│   ├── features/              # Feature extraction logic
│   ├── ml/                    # Model training & inference
│   └── models/                # Pydantic response schemas
│
├── modules/                   # Core analysis modules
│   ├── vcf_parser.py          # VCF file parsing
│   ├── feature_engineer.py    # Feature extraction (coding + non-coding)
│   ├── ml_models.py           # Random Forest + XGBoost predictor
│   ├── shap_visualizer.py     # SHAP plot generation
│   ├── report_generator.py    # BioMedLM summary generation
│   ├── pdf_generator.py       # PDF report builder
│   ├── genomic_visualizer.py  # D3.js track data generator
│   ├── data_retriever.py      # Ensembl / NCBI API client
│   ├── database.py            # DuckDB ORM helpers
│   ├── cache_manager.py       # In-memory result cache
│   ├── task_manager.py        # Async task queue
│   ├── motif_scanner.py       # Regulatory motif analysis
│   └── security.py            # JWT auth helpers
│
├── frontend/                  # React TypeScript SPA
│   ├── src/
│   │   ├── components/        # UI component library
│   │   ├── pages/             # Route-level page components
│   │   ├── hooks/             # Custom React hooks
│   │   └── lib/               # API client & utilities
│   ├── package.json
│   └── vite.config.ts
│
├── models/                    # Trained ML model artifacts
│   ├── trained_models.pkl     # Serialised RF + XGBoost
│   ├── shap_explainer.pkl     # Pre-fitted SHAP explainer
│   └── feature_info.json      # Feature metadata
│
├── scripts/
│   ├── setup/                 # DB migration & setup scripts
│   ├── train_model.py         # Model training script
│   ├── populate_clinvar.py    # ClinVar data loader
│   └── generate_sample_vcf.py # Test data generator
│
├── data/
│   ├── benchmarks/            # Benchmark datasets
│   ├── sample_vcf/            # Example VCF files
│   └── training/              # Training data
│
├── docs/                      # Project documentation
│   ├── HOW_TO_RUN.md
│   ├── SETUP_POSTGRESQL.md
│   └── REACT_FRONTEND_SETUP.md
│
├── notebooks/
│   └── model_training.ipynb   # Exploratory training notebook
│
├── tests/                     # Test suite
├── example/                   # Sample analysis inputs
├── templates/                 # Jinja2 HTML templates (static fallback)
├── static/                    # Static assets
└── uml diagrams/              # Architecture & design diagrams
```

---

## 🤖 ML Pipeline

### Feature Engineering

MutXplorer extracts a unified feature vector for each variant. The feature set changes based on region type:

**Shared features**
| Feature | Description |
|---------|-------------|
| `allele_frequency` | Population frequency from ClinVar/gnomAD |
| `quality_score` | Variant call quality (QUAL field) |
| `conservation_score` | PhyloP / GERP conservation score |
| `gc_content` | GC% in a 100-bp window around the variant |

**Coding-region additional features**
| Feature | Description |
|---------|-------------|
| `amino_acid_change_severity` | Encoded severity of substitution |
| `protein_domain_overlap` | Whether variant falls in a known domain |
| `sift_score` | SIFT deleteriousness score |
| `polyphen_score` | PolyPhen-2 deleteriousness score |

**Non-coding additional features**
| Feature | Description |
|---------|-------------|
| `kmer_frequency` | k-mer enrichment in 50-bp flank |
| `distance_to_splice_site` | Bp distance to nearest splice junction |
| `regulatory_element_overlap` | Promoter / enhancer / TFBS overlap flag |
| `motif_disruption_score` | JASPAR motif disruption probability |

### Model Training

```bash
# Train the hybrid ensemble model
python scripts/train_model.py

# Or with Docker
./train_model_docker.ps1
```

The training pipeline:
1. Loads labelled variant data from `data/training/`
2. Performs 5-fold stratified cross-validation
3. Fits Random Forest and XGBoost individually
4. Creates a soft-voting ensemble
5. Fits a SHAP `TreeExplainer` on the final model
6. Saves artifacts to `models/`

### Model Performance

| Metric | Value |
|--------|-------|
| Accuracy | Evaluated per dataset |
| Sensitivity | Validated against TCGA |
| Specificity | Validated against PCAWG |
| AUC-ROC | Reported per gene class |

> Run `scripts/debug/validate_system.py` to reproduce benchmark results on your local data.

---

## 📡 API Reference

All endpoints require JWT authentication unless noted. Obtain a token via `POST /api/token`.

### Authentication

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/register` | Register a new user account |
| `POST` | `/api/token` | Login and receive JWT access token |

### Analysis

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/analyze/gene?gene_name=TP53` | Run full pipeline for a gene symbol |
| `POST` | `/api/analyze/vcf` | Upload and analyse a VCF file (sync) |
| `POST` | `/api/analyze/vcf/async` | Upload large VCF for async processing |
| `GET` | `/api/task/{task_id}` | Poll async task status & results |

### Visualisation & Reports

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/generate-shap-plots` | Generate SHAP explanation plots |
| `POST` | `/api/generate-genomic-track` | Generate D3.js genomic track HTML |
| `POST` | `/api/generate-pdf-report` | Generate downloadable PDF report |
| `GET` | `/api/download-report/{filename}` | Download a previously generated report |

### User Workspace

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/save-analysis` | Save analysis to user history |
| `GET` | `/api/my-analyses` | Retrieve user's analysis history |

### System

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | Health check (`{"status": "healthy"}`) |
| `GET` | `/api/cache/stats` | Cache hit/miss statistics |
| `POST` | `/api/cache/clear` | Flush the result cache |

> 📖 Full interactive API documentation available at `http://localhost:5000/docs` (Swagger UI) or `http://localhost:5000/redoc` (ReDoc)

---

## ⚙️ Configuration

Copy `.env.example` to `.env` and configure:

```env
# ── Security ─────────────────────────────────────────
SECRET_KEY=your-secret-key-min-32-chars
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# ── Database ─────────────────────────────────────────
DATABASE_PATH=./mutxplorerduckdb/mutxplorer.duckdb

# ── ML / BioMedLM ────────────────────────────────────
USE_BIOMEDLM=true          # Set to false to disable LLM summaries
MODEL_PATH=./models/trained_models.pkl
SHAP_EXPLAINER_PATH=./models/shap_explainer.pkl

# ── External APIs ────────────────────────────────────
ENSEMBL_API_BASE=https://rest.ensembl.org
NCBI_API_KEY=                # Optional: increases NCBI rate limit

# ── Server ───────────────────────────────────────────
BACKEND_HOST=0.0.0.0
BACKEND_PORT=5000
ENVIRONMENT=development      # development | production
```

> ⚠️ **Never commit `.env` to version control.** The file is already in `.gitignore`.

---

## 🐳 Docker Deployment

### Development
```bash
docker-compose up --build
```

### Production
```bash
# Set environment variables
export SECRET_KEY="your-production-secret"
export ENVIRONMENT=production

# Build and run
docker-compose -f docker-compose.yml up -d
```

Services started by `docker-compose.yml`:

| Service | Port | Description |
|---------|------|-------------|
| `backend` | 5000 | FastAPI + Uvicorn |
| `frontend` | 80 | React SPA served by Nginx |

### Kubernetes
```bash
kubectl apply -f deployment.yaml
```

---

## 🧪 Running Tests

```bash
# Run the full test suite
pytest tests/ -v

# Run with coverage report
pytest tests/ --cov=modules --cov-report=html

# Validate the full system pipeline
python scripts/debug/validate_system.py

# Verify API endpoints
python scripts/debug/verify_api.py

# Verify ML pipeline
python scripts/debug/verify_ml.py
```

---

## 🤝 Contributing

We welcome contributions! Please see [CONTRIBUTING.md](CONTRIBUTING.md) for detailed guidelines.

**Quick guide:**
1. Fork the repository
2. Create a feature branch: `git checkout -b feature/my-feature`
3. Commit your changes: `git commit -m 'feat: add my feature'`
4. Push to the branch: `git push origin feature/my-feature`
5. Open a Pull Request

Please follow [Conventional Commits](https://www.conventionalcommits.org/) and ensure all tests pass before submitting.

For bug reports and feature requests, please use [GitHub Issues](https://github.com/your-org/mutxplorer/issues).

---

## 📜 License

This project is licensed under the MIT License — see [LICENSE.md](LICENSE.md) for details.

---

## 📚 References & Acknowledgements

- [ClinVar](https://www.ncbi.nlm.nih.gov/clinvar/) — National Center for Biotechnology Information
- [Ensembl REST API](https://rest.ensembl.org/) — European Bioinformatics Institute
- [COSMIC](https://cancer.sanger.ac.uk/cosmic) — Catalogue of Somatic Mutations in Cancer
- [gnomAD](https://gnomad.broadinstitute.org/) — Genome Aggregation Database
- [SHAP](https://github.com/shap/shap) — Lundberg & Lee, NeurIPS 2017
- [BioMedLM](https://pubmed.ncbi.nlm.nih.gov/) — Stanford CRFM biomedical language model
- [XGBoost](https://xgboost.readthedocs.io/) — Chen & Guestrin, KDD 2016

---

<div align="center">

**Built for the genomics research community.**

*If MutXplorer helps your research, please consider ⭐ starring the repository.*

</div>