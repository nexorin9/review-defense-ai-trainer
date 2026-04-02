# Review Defense AI Trainer

Simulates a review environment where AI plays the role of review expert, allowing medical staff to practice Q&A rhythms in drills and reduce nervousness during formal reviews. Supports both CLI and HTML dual-mode output.

## Project Overview

This system provides AI training services for hospital accreditation reviews, unannounced inspections, and other review scenarios. By simulating how review experts ask questions, it helps medical staff:

- Familiarize themselves with the rhythm and style of review Q&A
- Learn standard answers to common questions
- Identify weaknesses in their own responses
- Improve their answering skills through practice

## Features

- **Multi-scenario Support**: Supports various review scenarios including hospital accreditation, informant interviews, and on-site inspections
- **Role-based Training**: Supports different roles such as Department Director, Head Nurse, Medical Affairs Director, and Laboratory Director
- **Multiple Difficulty Levels**: Three difficulty levels — Basic (Knowledge), Applied (Comprehension), and Analytical (Analysis)
- **Intelligent Follow-up Questions**: AI review experts ask intelligent follow-up questions based on answer quality
- **Real-time Evaluation**: Evaluates responses across four dimensions: completeness, accuracy, organization, and professionalism
- **Time Pressure Simulation**: Simulates time limits from real reviews to enhance immersion
- **Dialogue History Management**: Supports saving, replaying, and exporting review dialogue records

## Project Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                    Review Defense AI Trainer                         │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐              │
│  │   CLI Mode  │    │   Web Mode  │    │   API Mode  │              │
│  │ (main.py)   │    │ (web.py)    │    │ (FastAPI)  │              │
│  └──────┬──────┘    └──────┬──────┘    └──────┬──────┘              │
│         │                  │                  │                     │
│         └──────────────────┼──────────────────┘                     │
│                            ▼                                        │
│              ┌─────────────────────────┐                            │
│              │    Dialogue Engine      │                            │
│              │  ConversationManager    │                            │
│              │  DialogueGenerator      │                            │
│              │  FollowUpStrategy       │                            │
│              └───────────┬─────────────┘                            │
│                          │                                          │
│         ┌────────────────┼────────────────┐                         │
│         ▼                ▼                ▼                         │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐                 │
│  │  Evaluation │  │  Difficulty │  │    Time     │                 │
│  │    System   │  │   Adapter   │  │  Pressure   │                 │
│  │ AnswerEval  │  │             │  │  Controller │                 │
│  │Improvement  │  │             │  │ TimerCtrl   │                 │
│  └─────────────┘  └─────────────┘  └─────────────┘                 │
│                            │                                        │
│                            ▼                                        │
│              ┌─────────────────────────┐                            │
│              │      LLM Call Layer     │                            │
│              │   (OpenAI/Anthropic)    │                            │
│              └─────────────────────────┘                            │
│                                                                     │
│  ┌─────────────────────────────────────────────┐                   │
│  │                     Data Layer               │                   │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐    │                   │
│  │  │ Knowledge│ │  History  │ │   Role   │    │                   │
│  │  │  Base    │ │  Storage  │ │  Define  │    │                   │
│  │  │ (JSON)   │ │ (SQLite) │ │  (JSON)  │    │                   │
│  │  └──────────┘ └──────────┘ └──────────┘    │                   │
│  └─────────────────────────────────────────────┘                   │
└─────────────────────────────────────────────────────────────────────┘
```

**Module Description:**

| Module | Path | Description |
|--------|------|-------------|
| Dialogue Engine | `src/engine/` | Core dialogue management, LLM calls, follow-up strategies |
| Evaluation System | `src/evaluation/` | Four-dimension scoring, improvement suggestions |
| Difficulty Adapter | `src/engine/difficulty_adapter.py` | Dynamic difficulty adjustment based on history |
| Time Pressure | `src/time_pressure/` | Timer, countdown alerts, pressure evaluation |
| History Management | `src/history/` | SQLite storage, query, replay, export |
| Role Definitions | `src/roles/` | Role-specific Q&A libraries |
| CLI | `src/cli/` | Command-line interface |
| API | `src/api/` | RESTful API service |
| Tools | `src/tools/` | Document extraction, Q&A validation, knowledge base merge |

## Quick Start

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Configure Environment

```bash
cp .env.example .env
# Edit .env and add your API Key
```

## CLI Mode Detailed Usage

### Basic Usage

```bash
# Interactive startup (guided scenario selection)
python src/cli/main.py

# Quick start (specify parameters)
python src/cli/main.py --scenario 等级评审 --role 科主任 --difficulty 应用

# View help
python src/cli/main.py --help
```

### Command-line Arguments

| Argument | Description | Available Values |
|----------|-------------|------------------|
| `--scenario` | Review scenario | `等级评审`, `飞检` |
| `--role` | Role being reviewed | `科主任`, `护士长`, `医务科主任`, `检验科主任`, `信息科主任`, `院感科主任` |
| `--difficulty` | Difficulty level | `基础`, `应用`, `分析` |
| `--time-pressure` | Enable time pressure mode | flag |
| `--time-limit` | Per-question time limit (seconds) | Integer, default 120 |
| `--rounds` | Dialogue rounds | Integer, default 3-5 |
| `--fast` | Fast mode (skip confirmations) | flag |

### Time Pressure Mode

```bash
# Enable time pressure mode
python src/cli/main.py --scenario 等级评审 --role 科主任 --difficulty 应用 --time-pressure

# Custom per-question time limit
python src/cli/main.py --scenario 飞检 --role 护士长 --time-pressure --time-limit 90

# Total time limit mode
python src/cli/main.py --scenario 等级评审 --role 科主任 --time-pressure --total-time 600
```

**Time Pressure Level Display:**
- 🟢 Green: Ample time, answer at comfortable pace
- 🔵 Cyan: Half time elapsed, mind your pace
- 🟡 Yellow: Time is tight, speed up your answer
- 🔴 Red: About to timeout, answer immediately

### History Management Commands

```bash
# View all history records
python src/cli/main.py --history

# View history statistics
python src/cli/main.py --history-stats

# Search history records
python src/cli/main.py --history-search "等级评审"

# Replay historical dialogue
python src/cli/main.py --replay <session_id>

# Export dialogue record
python src/cli/main.py --history-export <session_id> --format json

# Delete history record
python src/cli/main.py --history-delete <session_id>
```

### Evaluation Report Export

```bash
# Export JSON format report after drill
# In CLI interaction, enter "导出报告" or "export"

# Export TXT format
python src/cli/main.py --history-export <session_id> --format txt
```

## Web Mode Detailed Usage

### Start Web Service

```bash
python src/api/web.py
# Access http://localhost:5000
```

### Docker Deployment

```bash
# Start with Docker Compose
docker-compose up -d

# Access http://localhost:5000
```

### Web Interface Features

1. **Scenario Selection**: Choose review type, role, and difficulty
2. **Dialogue Drill**: Multi-round conversation with AI review expert
3. **Real-time Evaluation**: Four-dimension scoring after each round
4. **Radar Chart Display**: Visual display of capability scores
5. **Comprehensive Report**: Complete evaluation report after drill

### API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/scenarios` | GET | Get available scenarios list |
| `/api/sessions` | POST | Create new session |
| `/api/dialogue` | POST | Send answer, get next question |
| `/api/evaluate` | POST | Get evaluation report |
| `/api/health` | GET | Health check |

**API Call Examples:**

```bash
# Create session
curl -X POST http://localhost:5000/api/sessions \
  -H "Content-Type: application/json" \
  -d '{"scenario": "等级评审", "role": "科主任", "difficulty": "应用"}'

# Send answer
curl -X POST http://localhost:5000/api/dialogue \
  -H "Content-Type: application/json" \
  -d '{"session_id": "xxx", "answer": "我们的质量管理制度..."}'

# Get evaluation report
curl -X POST http://localhost:5000/api/evaluate \
  -H "Content-Type: application/json" \
  -d '{"session_id": "xxx"}'
```

## Review Scenarios and Roles

### Scenario Types

| Scenario | Description | Applicable Roles |
|----------|-------------|------------------|
| 等级评审 | Hospital accreditation full simulation | All roles |
| 飞检 | On-site inspection and core system execution | All roles |

### Role Q&A Libraries

| Role | Main Q&A Topics |
|------|-----------------|
| 科主任 | Department management, medical quality, patient safety, discipline development |
| 护士长 | Nursing management, infection control, patient safety, nursing quality |
| 医务科主任 | Medical quality management, core systems, physician management, regulatory compliance |
| 检验科主任 | Laboratory management, quality control, biosafety, equipment management |
| 信息科主任 | Information security, data governance, system maintenance, privacy protection |
| 院感科主任 | Infection monitoring, prevention measures, antibiotic management, training |

### Difficulty Levels

| Difficulty | Question Type | Focus |
|------------|---------------|-------|
| 基础（了解） | Factual questions | Knowledge of systems and processes |
| 应用（理解） | Comprehension questions | Understanding and simple application of systems |
| 分析（分析） | Analytical questions | Comprehensive analysis, problem-solving, decision-making |

## Sample Dialogue Demo

The project provides sample dialogue data demonstrating a complete review Q&A process:

```bash
# View sample dialogue list
cat data/sample_dialogue.json | python -m json.tool --head 50

# View sample evaluation report
cat data/sample_report.json | python -m json.tool --head 50
```

**Sample Dialogue Example:**

```
【Round 1 - Accreditation Review · Department Director · Applied Difficulty】

Reviewer Question:
"Please introduce the main approaches your department uses for continuous medical quality improvement."

User Answer:
"Our department has established a comprehensive medical quality management system, including:
1. Monthly quality analysis meetings to discuss existing problems
2. Designated personnel to monitor medical record quality
3. Regular three-basic training sessions
4. Reporting and analysis of adverse events for improvement"

Evaluation Results:
- Completeness: 7.0 (covers main approaches but could be more systematic)
- Accuracy: 8.0 (descriptions are generally accurate)
- Organization: 7.5 (clear bullet points but could be more structured)
- Professionalism: 7.0 (could cite more regulatory references)
- Total Score: 7.4

Follow-up Question:
"You mentioned monthly quality analysis meetings. Please describe specifically the main content discussed in your most recent meeting. What specific improvement measures were identified?"
```

For detailed examples, see [EXAMPLES.md](EXAMPLES.md).

## Knowledge Base Expansion

The system supports automatic extraction of Q&A pairs from review standard documents:

```bash
# Extract Q&A pairs
python -m src.tools.cli_extractor extract --input 评审标准文档.pdf --output data/custom_qa.json

# Validate Q&A quality
python -m src.tools.cli_extractor validate --input data/custom_qa.json

# Merge knowledge bases
python -m src.tools.cli_extractor merge --inputs data/grading_review_qa.json data/custom_qa.json --output data/merged_qa.json
```

For detailed instructions, see [tools/README.md](tools/README.md).

## FAQ

### Q1: Getting "API Key not configured" error

**A:** Please ensure environment variables are correctly configured:

```bash
cp .env.example .env
# Edit the .env file and add your OpenAI API Key
# For Azure OpenAI, also configure AZURE_OPENAI_* related variables
```

### Q2: Evaluation scores are low, how to improve?

**A:** Suggestions for improving scores:

1. **Completeness**: Cover all aspects of the question when answering; use "First... Second... Finally" structure
2. **Accuracy**: Cite specific systems, regulations, and guidelines as evidence
3. **Organization**: Use numbering, categorization, and other structured expressions
4. **Professionalism**: Use proper technical terminology; avoid colloquial expressions

See scoring guidelines in `data/difficulty_levels.json`.

### Q3: How to export dialogue records?

**CLI Mode:**
- After the drill, enter "导出报告" or "export"
- Use `--history-export <session_id> --format json/txt` command

**Web Mode:**
- Click the "导出报告" button after the drill

### Q4: Cannot input Chinese in time pressure mode?

**A:** If you encounter input issues in time pressure mode:

1. Ensure terminal encoding is set to UTF-8
2. Try increasing per-question time with `--time-limit` parameter
3. Check if system language settings are correct

### Q5: API not accessible after Docker deployment?

**A:** Please troubleshoot as follows:

1. Check if container is running: `docker-compose ps`
2. View container logs: `docker-compose logs -f`
3. Confirm port mapping: `docker-compose port web 5000`
4. Check firewall settings

### Q6: How to add custom Q&A to knowledge base?

**A:** There are two ways:

1. **Manual addition**: Edit `data/grading_review_qa.json` or `data/inspection_qa.json`
2. **Automatic extraction**: Use tools in `src/tools/` to extract from documents

For format details, see the "Expansion Sample Data" section in EXAMPLES.md.

### Q7: Which LLM providers are supported?

**A:** Current version supports:

- OpenAI GPT-4 / GPT-3.5
- Anthropic Claude
- Azure OpenAI Service

Configure different provider API Keys via `.env`.

### Q8: Where is dialogue history saved?

**A:** Default save locations:

- **SQLite database**: `data/review_history.db`
- **CLI history records**: `~/.reviewDefenseTrainer/history/` (user home directory)

Custom paths can be specified via `--db-path` parameter.

## Directory Structure

```
review-defense-ai-trainer/
├── data/                      # Knowledge base and data files
│   ├── grading_review_qa.json    # Accreditation review Q&A
│   ├── inspection_qa.json        # Inspection Q&A
│   ├── difficulty_levels.json     # Difficulty level configuration
│   ├── sample_dialogue.json       # Sample dialogues
│   ├── sample_report.json         # Sample reports
│   └── review_history.db          # SQLite history database
├── src/
│   ├── api/                  # Web API service
│   │   ├── app.py               # Flask application
│   │   ├── models.py            # API data models
│   │   └── routes.py             # API routes
│   ├── cli/                  # CLI interface
│   │   ├── main.py               # CLI main entry
│   │   ├── cli_welcome.py       # Welcome screen
│   │   ├── cli_scenario_selector.py  # Scenario selector
│   │   ├── cli_dialogue_loop.py # Dialogue loop
│   │   └── cli_report_output.py # Report output
│   ├── config/               # Configuration management
│   │   ├── review_scenario.py   # Scenario configuration class
│   │   ├── validators.py        # Configuration validators
│   │   └── loaders.py           # Configuration loaders
│   ├── engine/               # Dialogue engine core
│   │   ├── conversation_manager.py   # Conversation manager
│   │   ├── dialogue_generator.py     # Dialogue generator
│   │   ├── reviewer_prompt_template.py # Prompt templates
│   │   ├── followup_strategy.py      # Follow-up strategy
│   │   ├── difficulty_adapter.py     # Difficulty adapter
│   │   ├── question_classifier.py    # Question classifier
│   │   └── followup_depth_controller.py # Follow-up depth control
│   ├── evaluation/           # Evaluation system
│   │   ├── answer_evaluator.py      # Quality evaluator
│   │   ├── improvement_generator.py  # Improvement generator
│   │   └── score_report_generator.py # Report generator
│   ├── history/              # History management
│   │   ├── history_store.py       # History storage
│   │   ├── history_query.py        # History query
│   │   ├── dialogue_playback.py   # Dialogue playback
│   │   └── dialogue_exporter.py   # Dialogue export
│   ├── roles/                # Role definitions
│   │   ├── department_director.json    # Department Director
│   │   ├── nurse_manager.json          # Head Nurse
│   │   ├── medical_affairs_director.json  # Medical Affairs Director
│   │   └── lab_director.json           # Laboratory Director
│   ├── time_pressure/        # Time pressure simulation
│   │   ├── timer_controller.py       # Timer controller
│   │   ├── time_pressure_notifier.py # Pressure notifier
│   │   └── time_pressure_evaluation.py # Pressure evaluation
│   ├── tools/                # Extension tools
│   │   ├── document_qa_extractor.py  # Document extractor
│   │   ├── qa_validator.py           # Q&A validator
│   │   └── knowledge_merger.py       # Knowledge base merger
│   └── performance/          # Performance optimization
│       ├── dialogue_summarizer.py    # Dialogue summarizer
│       ├── response_cache.py         # Response cache
│       └── question_preloader.py     # Question preloader
├── templates/
│   └── index.html            # Web interface template
├── tools/
│   └── README.md             # Tools documentation
├── .env.example               # Environment variable example
├── requirements.txt           # Python dependencies
├── Dockerfile                 # Docker configuration
├── docker-compose.yml         # Docker Compose configuration
└── README.md                  # This file
```

## License

This project is for learning and research purposes only.

---

## Support the Author

If you find this project helpful, feel free to buy me a coffee! ☕

![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Chain | Address |
|-------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
