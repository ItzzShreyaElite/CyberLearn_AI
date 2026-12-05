# 🛡️ CyberLearn AI

Intelligent Cybersecurity Learning & Awareness Assistant — a Streamlit-based
educational platform demonstrating practical AI applications in cybersecurity
training.

## Features

| Module | Description |
|---|---|
| 🤖 AI Cyber Tutor | Conversational LLM tutor with safety guardrails |
| 🎣 Phishing Analyzer | Regex heuristics + AI explanation, Low/Medium/High risk |
| 🔑 Password Safety | 100% local scoring, entropy, actionable feedback |
| 🌐 URL Checker | Structural analysis + optional VirusTotal reputation |
| 🧠 Quiz Generator | LLM-authored MCQs with strict JSON validation |
| 📄 PDF Assistant | Full RAG: HF embeddings → ChromaDB → grounded answers |
| 📈 Progress | Session-scoped tracking with weak-topic detection |

## Quick Start

```bash
# 1. Clone / create the folder
mkdir CyberLearn_AI && cd CyberLearn_AI

# 2. Create a virtual environment (recommended)
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure keys
cp .env.example .env
# Edit .env — set LLM_PROVIDER and add the matching key.

# 5. Run
streamlit run app.py