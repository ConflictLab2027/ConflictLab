
# Conflict Lab

### AST-Based Conflict Detection and SLM-Assisted Resolution in Multi-Agent Software Development

**Project type:** Academic Research and Software Development  
**Version:** 0.1.0  
**Development status:** M01–M16 implemented (100% weighted scope, formal acceptance pending)  
**Platform:** Windows  
**Repository:** Private  

---

## Local submission

Open the [M16 index](docs/submission/README.md) for the report, diagrams, defense slides, operator and developer guides, API reference, demo script and viva. The [Windows distribution](dist/ConflictLab-M16.zip) and [checksum](dist/ConflictLab-M16.zip.sha256) include no personal projects. The application retains static validation and preview-only integration. Human verification, formal acceptance and publication are pending.

See the [Windows installation and demo guide](WINDOWS.md) and the [current handover](docs/HANDOVER.md) for the verified workflow. Earlier development notes below are historical.

## 1. Project Overview

Conflict Lab is a research-oriented software platform designed
to investigate, detect, analyze, and resolve code conflicts
arising in multi-agent software development environments.

The proposed system combines Abstract Syntax Tree (AST)
analysis, deterministic conflict detection, Small Language
Models (SLMs), automated validation, and controlled code
merging within a unified experimental platform.

The project aims to evaluate whether structural code analysis
combined with local AI-assisted resolution can improve
conflict handling compared with conventional text-based
approaches.

---

## 2. Problem Statement

Multiple software development agents may independently modify
the same source code, resulting in overlapping changes,
structural inconsistencies, semantic conflicts, and integration
failures.

Traditional text-based conflict detection may not adequately
capture the structural relationships between code changes.

Conflict Lab investigates an alternative approach using
AST-based analysis and SLM-assisted conflict resolution,
supported by automated validation and reproducible experiments.

---

## 3. Project Objectives

- Simulate independent software development agents.
- Detect changes between different source code versions.
- Analyze Python source code using Abstract Syntax Trees.
- Identify and classify code conflicts.
- Generate structured conflict reports.
- Investigate SLM-assisted conflict resolution.
- Validate proposed resolutions through automated checks.
- Perform controlled code merging.
- Compare alternative conflict resolution approaches.
- Evaluate accuracy, reliability, execution time, and
  computational resource consumption.
- Support reproducible research experiments.

---

## 4. Planned Features

- Interactive web-based dashboard
- Project and workspace management
- Multi-agent development simulation
- Source code editor
- AST visualization and analysis
- Structural change detection
- Automated conflict detection
- Conflict classification
- SLM-assisted conflict resolution
- Resolution validation
- Automated testing
- Controlled code merging
- Experiment management
- Performance monitoring
- Benchmark comparison
- Research analytics
- Result visualization
- Research report generation

These features represent the planned system scope and are
not yet fully implemented.

---

## 5. Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python 3.12 |
| Development Environment | PyCharm |
| Environment Management | Anaconda |
| Backend Framework | FastAPI |
| Application Server | Uvicorn |
| Frontend | HTML, CSS, JavaScript |
| Code Editor | Monaco Editor |
| Database | SQLite |
| Structural Analysis | Python AST |
| Text Comparison | Python difflib |
| Local AI Runtime | Ollama |
| Initial SLM | Qwen2.5-Coder 1.5B |
| Testing | Pytest |
| API Testing | FastAPI TestClient |
| Data Analysis | Pandas, NumPy |
| Visualization | Plotly |
| System Monitoring | psutil |
| Configuration | Pydantic Settings |
| Version Control | Git |
| Repository Hosting | GitHub |

---

## 6. Proposed System Architecture

```text
User Interface
      |
      v
FastAPI Backend
      |
      v
Workspace and Agent Management
      |
      v
AST Analysis Engine
      |
      v
Change Detection Engine
      |
      v
Conflict Detection Engine
      |
      v
SLM-Assisted Resolution Engine
      |
      v
Validation and Testing Engine
      |
      v
Controlled Merge Engine
      |
      v
Research Analytics and Reporting
```

This architecture represents the intended system design.
The application foundation, dashboard and repository workspace management are implemented.

---

## 7. Project Structure

```text
ConflictLab/
|
|-- backend/
|   |-- api/
|   |-- services/
|   |-- agents/
|   |-- ast_engine/
|   |-- change_detector/
|   |-- conflict_detector/
|   |-- resolver/
|   |-- validator/
|   |-- merge_engine/
|   |-- config.py
|   |-- logger.py
|   `-- main.py
|
|-- frontend/
|   |-- pages/
|   |-- components/
|   |-- styles/
|   |-- scripts/
|   `-- assets/
|
|-- research/
|   |-- benchmarks/
|   |-- ground_truth/
|   |-- experiments/
|   |-- baselines/
|   |-- metrics/
|   |-- results/
|   `-- figures/
|
|-- tests/
|   |-- unit/
|   |-- integration/
|   |-- end_to_end/
|   `-- fixtures/
|
|-- workspaces/
|   |-- original/
|   |-- agent_a/
|   |-- agent_b/
|   `-- resolution/
|
|-- docs/
|-- data/
|-- logs/
|
|-- scripts/
|   |-- Setup_Windows.bat
|   |-- Start_Windows.bat
|   `-- health_check.py
|
|-- .env.example
|-- .gitignore
|-- environment.yml
|-- requirements.txt
|-- verify_environment.py
`-- README.md
```

---

## 8. System Requirements

### Initial Development Targets

- Windows 64-bit operating system
- Python 3.12
- Approximately 8 GB RAM or higher
- At least 10 GB of available storage
- Anaconda
- Git
- Modern web browser

### Recommended Configuration

- 16 GB RAM or higher
- Multi-core processor
- Dedicated NVIDIA GPU for local AI inference
- Sufficient storage for AI models and experiments

Actual AI requirements depend on model size, quantization,
context length, and inference configuration.

---

## 9. Reference Development Hardware

| Component | Specification |
|---|---|
| Processor | AMD Ryzen 7 7735HS |
| CPU Cores | 8 |
| CPU Threads | 16 |
| Installed RAM | Approximately 16 GB |
| Dedicated GPU | NVIDIA GeForce RTX 4050 Laptop GPU |
| GPU Memory | Approximately 6 GB |
| Integrated GPU | AMD Radeon Graphics |
| NVIDIA Driver | 551.76 |
| Driver CUDA Compatibility | 12.4 |
| Architecture | AMD64 |

GPU-accelerated model inference has not yet been benchmarked.

---

## 10. Installation

### Prerequisites

Install Git and Anaconda before running the setup script.

Obtain access to the private project repository and open
the project root directory.

### Automatic Setup

Run:

```cmd
scripts\Setup_Windows.bat
```

The setup script prepares the Python environment, installs
dependencies, initializes required directories, and verifies
the initial application configuration.

### Manual Setup

```cmd
conda create --name conflictlab python=3.12 -y
conda activate conflictlab
python -m pip install -r requirements.txt
python -m pip check
```

Create a local configuration file if it does not exist:

```cmd
if not exist .env copy .env.example .env
```

Run the environment diagnostic:

```cmd
python scripts\health_check.py
```

---

## 11. Running Conflict Lab

### Automatic Launcher

Double-click:

```text
scripts/Start_Windows.bat
```

Alternatively, execute it from the project root.

### Manual Execution

```cmd
conda activate conflictlab
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Open the following address in a browser:

```text
http://127.0.0.1:8000
```

### API Documentation

```text
http://127.0.0.1:8000/docs
```

### Health Endpoint

```text
http://127.0.0.1:8000/health
```

Press Ctrl+C in the server terminal to stop the application.

The current version provides an interactive dashboard and persistent repository and workspace APIs.

---

## 12. Environment Verification

Run:

```cmd
python scripts\health_check.py
```

The diagnostic system checks:

- Operating system and hardware
- Python version and environment
- Git availability
- Required dependencies
- Project structure
- SQLite functionality
- Application configuration
- Logging initialization
- Backend API functionality
- Preliminary Ollama availability

### Initial Diagnostic Results

| Result | Count |
|---|---:|
| Passed | 41 |
| Warnings | 1 |
| Failed | 0 |
| Total | 42 |

**Status: Development Environment Ready**

The recorded warning concerns untested AI model availability
and performance.

A separate Starlette HTTPX deprecation warning was observed
during API testing. Both API endpoint tests passed.

---

## 13. Proposed Research Methodology

The project will investigate conflict detection and resolution
through controlled and reproducible experiments.

The planned methodology includes:

1. Preparing benchmark source code.
2. Generating independent agent modifications.
3. Establishing ground-truth conflict labels.
4. Performing text-based baseline analysis.
5. Performing AST-based structural analysis.
6. Generating conflict resolution candidates.
7. Applying automated validation.
8. Comparing experimental approaches.
9. Recording performance metrics.
10. Analyzing and reporting experimental results.

### Proposed Evaluation Metrics

- Conflict detection accuracy
- Precision
- Recall
- F1-score
- Resolution success rate
- Test pass rate
- Execution time
- Inference latency
- CPU utilization
- RAM consumption
- GPU memory consumption

The final experimental design and metric definitions will
be documented before conducting formal research experiments.

No research performance claims are made at this stage.

---

## 14. Historical development status

### Milestone 01 - Environment and Project Foundation

- [x] Python installation
- [x] Python PATH configuration
- [x] Git installation
- [x] Development environment
- [x] Conda environment
- [x] Project dependencies
- [x] Project folder structure
- [x] Application configuration
- [x] Application logging
- [x] Automatic Windows setup script
- [x] One-click application launcher
- [x] Environment health checks

All twelve numbered implementation tasks have been implemented.

Final milestone acceptance, repository publication to the
private GitHub repository, documentation, and outstanding
verification checks remain in progress.

---

## 15. Security and Repository Policy

- Never commit confidential environment variables.
- Never commit API keys or credentials.
- Exclude generated application logs.
- Exclude local application databases.
- Exclude downloaded AI model weights.
- Exclude machine-specific IDE configuration.
- Review research artifacts before committing them.
- Maintain reproducible dependency configurations.
- Keep the repository private unless publication is approved.

---

## 16. Historical limitations at M03

- The dashboard and repository management interfaces are implemented; later research interfaces remain pending.
- AST analysis is not yet implemented.
- Conflict detection and resolution engines are planned.
- Persistent SQLite integration is implemented.
- Local AI inference has not yet been validated.
- GPU-accelerated inference has not been benchmarked.
- Formal research experiments have not yet been conducted.
- Fresh-machine setup reproducibility remains unverified.
- Setup repeatability and graceful shutdown require
  additional confirmation.

---

## 17. Documentation

Detailed project documentation will be maintained in docs/.

Planned documentation includes:

- ROADMAP.md
- ARCHITECTURE.md
- DECISIONS.md
- PROGRESS.md
- HANDOVER.md
- USER_GUIDE.md
- TEST_REPORT.md

---

## 18. Contributors

Conflict Lab Research and Development Team

Contributor details will be finalized in the project
documentation.

---

## 19. License and Usage

This project is currently maintained as a private academic
research and development project.

A formal software license has not yet been selected.

---

**Conflict Lab**

Structural Analysis | Intelligent Resolution |
Reproducible Research


---

## Historical progress at M03

- M01: 12/12 tasks implemented.
- M02: 16/16 tasks implemented.
- M03: 16/16 tasks implemented.
- Weighted implementation progress: 13%.
- Final M03 regression: 17/17 suites passed.
- Outstanding acceptance evidence is recorded in docs/TEST_REPORT.md.

### Development documentation

- [Progress](docs/PROGRESS.md)
- [Roadmap](docs/ROADMAP.md)
- [Architectural decisions](docs/DECISIONS.md)
- [Test report](docs/TEST_REPORT.md)
- [Developer handover](docs/HANDOVER.md)
