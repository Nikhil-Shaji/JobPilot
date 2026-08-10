# JobPilot 🚀: Autonomous Event-Driven AI Job Discovery & Application Factory

![Python Version](https://img.shields.io/badge/Python-3.10%2B-blue.svg)
![Architecture](https://img.shields.io/badge/Architecture-Event--Driven%20State%20Machine-green.svg)
![AI Engine](https://img.shields.io/badge/AI%20Engine-Google%20Gemini%20API-orange.svg)
![Target Market](https://img.shields.io/badge/Target%20Market-German%20%2F%20DACH%20Engineering-red.svg)

**JobPilot** is an autonomous, event-driven AI application factory designed to discover, score, research, and generate tailored application packages (Cover Letters & CVs) for the German engineering and student job market. 

Built specifically for candidates pursuing **Working Student (Werkstudent)**, **Master's Thesis (Masterarbeit)**, **University Research (HiWi)**, and **Minijob (538€)** positions in Nuremberg, Erlangen, and across Germany.

---

## 🌟 Key Features

- 🎯 **Dual-Track Pipeline Architecture**:
  - **Track A (Income / Part-Time Focus)**: Evaluates scheduling flexibility (max 20h/week) and enforces a **dynamic 50km Bavarian location radius** (0-15km strict local minijobs; 15-50km extended Werkstudent/HiWi zone).
  - **Track B (Career / Thesis Focus)**: Evaluates technical engineering proficiencies (Electromobility, Battery Storage, NI DAQ, Python, Siemens NX) and academic coursework with nationwide flexible mobility.
- 🐝 **Multi-Agent Swarm Scrapers**: Parallelized worker threads querying FAU Shibboleth SSO portals, Fraunhofer IIS/IISB direct REST APIs, FAU Stellenwerk, and YAML manifest engines concurrently with thread-safe domain rate-limiting.
- 🔍 **Deep RAG "Super-Stalker" Research**: In-memory web crawler scraping primary target domains and DuckDuckGo for recent company news, chair publications, and engineering projects—injecting factual research highlights into Cover Letters with **100% zero-hallucination guardrails**.
- 🤖 **Playwright ATS Auto-Filler Engine**: Multi-lingual form field detector (`first_name`, `nachname`, `email`, `telefon`, `wohnort`) that auto-fills application forms, attaches `Nikhil_Shaji_CV.pdf` and `Cover_Letter.pdf`, and pauses at `READY_FOR_REVIEW` for human-in-the-loop approval.
- 📄 **DACH & ACR Document Generation**: Strictly enforces German *Tabellarischer Lebenslauf* rules, Action-Context-Result (ACR) / Google XYZ bullet points (*"Accomplished [X] as measured by [Y], by doing [Z]"*), and compiles native TeX documents via `pdflatex`.
- 📊 **Real-Time Streamlit Analytics Dashboard**: Live SQLite connection with metrics, priority/state filters, expandable job descriptions, AI text previews, PDF downloads, and one-click submission buttons.

---

## 🏗️ Pipeline Architecture

```mermaid
flowchart TD
    A[Niche Job Collectors: FAU SSO, Fraunhofer REST API, Stellenwerk, Manifests] -->|Concurrent Swarm| B[(SQLite DB: db/jobpilot.sqlite)]
    B -->|State: DISCOVERED| C[Gemini Normalizer: gemini-3.1-flash-lite]
    C -->|State: NORMALIZED| D{Dual-Track Scoring Engine}
    D -->|Track A: Income / Minijob 50km Radius| E[Eligibility Evaluator]
    D -->|Track B: Career / Master's Thesis| E
    E -->|State: QUEUED_FOR_GEN| F[Deep RAG Research: research/company_rag.py]
    F -->|Factual Context Injection| G[AI Document Generator: gemini-3.5-flash]
    G -->|State: COMPILE_READY| H[LaTeX Renderer: pdflatex Engine]
    H -->|State: APPLICATION_READY| I[Playwright ATS Auto-Filler: Phase F]
    I -->|State: READY_FOR_REVIEW| J[Streamlit Dashboard & 1-Click Human Review]
    J -->|State: SUBMITTED| K[Completed Application Payload]
```

---

## 📁 Repository Structure

```
JobPilot/
├── application_generator/     # TeX templates, ACR prompt engine & LaTeX renderer
├── automation/                # Playwright ATS Auto-Filler module (Phase F)
├── collectors/                # Multi-Agent Swarm scrapers (Fraunhofer, Stellenwerk, FAU SSO)
│   ├── manifests/             # YAML job board definitions (Minijob-Zentrale, Zenjob, etc.)
│   └── swarm_manager.py       # Concurrent ThreadPoolExecutor orchestrator & rate limiter
├── config/                    # Global settings & collector parameters
├── context/                   # Context selector & knowledge builder
├── core/                      # Event-driven StateMachine & audit logging engine
├── dashboard/                 # Streamlit web dashboard (app.py)
├── db/                        # SQLite schema, migration scripts, and artifacts
│   ├── schema.sql             # Relational database schema
│   ├── patch_db.py            # V2 database migration script
│   └── patch_db_v3.py         # V3 database migration script
├── knowledge/                 # Master candidate profile database (Ground Truth)
│   ├── education.json         # FAU M.Sc. & Kerala B.Tech coursework
│   ├── experience/            # Markdown context profiles (engineering, logistics, management)
│   ├── preferences.json       # Track A & Track B dual-track preferences
│   ├── profile.json           # Candidate ground-truth profile
│   ├── projects.json          # Featured projects (JobPilot, Sensor Calibration)
│   └── skills.json            # Categorized bilingual skills matrix
├── models/                    # Data models (JobAnalysis, dataclasses)
├── pipeline/                  # Gemini extraction & normalizer engine
├── ranking/                   # Dual-Track scoring engine & skill matcher (scorer.py)
├── research/                  # Deep RAG research module (company_rag.py)
├── utils/                     # Text normalizers & file utilities
├── main.py                    # Autonomous daemon loop
└── README.md                  # System documentation
```

---

## 🛠️ Installation & Setup

### 1. Prerequisites
- **Python 3.10+**
- **MiKTeX / TeX Live** (with `pdflatex` added to your system `PATH`)
- **Node.js / Playwright**

### 2. Clone Repository & Install Dependencies
```powershell
git clone https://github.com/Nikhil-Shaji/JobPilot.git
cd JobPilot
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
playwright install chromium
```

### 3. Environment Configuration
Create a `.env` file in the project root:
```ini
GEMINI_API_KEY=your_google_gemini_api_key_here
FAU_USERNAME=your_fau_sso_username
FAU_PASSWORD=your_fau_sso_password
```

### 4. Initialize Database & Run Migrations
```powershell
python -c "from db.database import init_db; init_db()"
python db/patch_db.py
python db/patch_db_v3.py
```

---

## 🚦 Usage Guide

### 1. Run the Autonomous Pipeline Daemon
Launches the background daemon polling for job discovery, normalization, scoring, RAG research, document generation, TeX compilation, and ATS auto-filling:
```powershell
python main.py
```

### 2. Launch the Streamlit Analytics Dashboard
Launches the interactive web UI connected live to `db/jobpilot.sqlite`:
```powershell
streamlit run dashboard/app.py
```

---

## 🛡️ Privacy & Zero-Hallucination Principles

1. **Strict Candidate Grounding**: All generated application materials are strictly derived from the candidate ground-truth files inside `knowledge/`. The AI generator is explicitly forbidden from inventing skills, degrees, or paper titles.
2. **100% Self-Hosted & Local**: Credentials, local SQLite databases, and generated PDFs remain completely on your local machine.

---

## 📜 License

Distributed under the MIT License. See `LICENSE` for more information.
