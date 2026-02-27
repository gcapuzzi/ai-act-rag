# Slearnt – AI-Powered Accelerator Application Assistant

**Slearnt** is a Retrieval-Augmented Generation (RAG) chatbot that guides startup founders through the application process of a startup accelerator. It answers FAQ questions, analyzes uploaded CVs, engages founders with targeted questions, and produces a structured assessment score.

> **Transparency Note:** This repository accompanies the [article](https://euaiact.pro/en/blog/ai-chatbot-startup-accelerator/). It uses a fictional accelerator (Slearnt) as the deployment context. The EU AI Act analysis applies to any similar real-world scenario.

> **AI Act Note:** This system is developed as a prototype within the Hyperledger Mentorship Program 2024. The conversational component is classified as a _limited-risk AI system_ (Article 52 – transparency obligations). The scoring/assessment component may qualify as a _high-risk AI system_ (Annex III – education/employment AI tools) and requires human oversight before any binding decision is made.

---

## Features

- 💬 **RAG-powered FAQ chatbot** — answers questions about the accelerator program (duration, cohorts, fees, equity) using a knowledge base loaded at startup
- 📄 **CV upload & analysis** — founders upload their PDF CV; the bot analyzes it and asks targeted follow-up questions
- 🧠 **Motivational probing** — the bot asks about founder motivation, background, and startup idea
- 🎯 **Application scoring** — after sufficient conversation, returns a 0–100 score and a verdict (`Strong Fit`, `Possible Fit`, `Not a Fit`)
- 🌐 **Self-contained frontend** — served directly by the FastAPI backend; no separate server needed

---

## Tech Stack

| Layer       | Technology                      |
| ----------- | ------------------------------- |
| Backend     | Python 3.11+, FastAPI, Uvicorn  |
| LLM         | OpenAI `gpt-4o-mini`            |
| Embeddings  | OpenAI `text-embedding-3-small` |
| Vector DB   | ChromaDB (local persistent)     |
| PDF Parsing | PyMuPDF                         |
| Frontend    | HTML5, CSS3, Vanilla JS         |

---

## Project Structure

```
llm_rag_ai_act/
├── app/
│   ├── api/routes/       # FastAPI route handlers
│   ├── core/             # Configuration loader
│   ├── models/           # Pydantic schemas
│   └── services/         # Business logic (RAG, LLM, PDF, scoring)
├── data/
│   └── knowledge_base.txt
├── frontend/             # Static HTML/CSS/JS
├── chroma_db/            # Auto-created – ChromaDB persistent storage
├── .env.example          # Environment variable template
├── config.yaml           # Application configuration
├── main.py               # Entry point
├── requirements.txt
├── README.md
└── LICENSE
```

---

## Installation & Setup

### 1. Clone / navigate to the project

```bash
cd llm_rag_ai_act
```

### 2. Create a virtual environment

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

```bash
copy .env.example .env   # Windows
# or
cp .env.example .env     # macOS / Linux
```

Open `.env` and set your OpenAI API key:

```
OPENAI_API_KEY=sk-...your-key-here...
```

### 5. Run the application

```bash
python main.py
```

On first startup, the bot ingests `data/knowledge_base.txt` into a local ChromaDB database. You will see:

```
INFO  Knowledge base ingestion complete (N chunks).
INFO  Uvicorn running on http://127.0.0.1:8000
```

### 6. Open the frontend

Navigate to [http://localhost:8000](http://localhost:8000) in your browser.

---

## Usage

1. **Ask freely** – type any question about the accelerator program in the chat box
2. **Upload your CV** – click the 📎 icon to attach a PDF CV; the bot will analyze it
3. **Answer the bot's questions** – it will probe your motivation and background
4. **Receive your assessment** – after a few turns, a score card appears with your application probability score

---

## AI Act Compliance Notes

| Requirement            | Implementation                                                            |
| ---------------------- | ------------------------------------------------------------------------- |
| Transparency (Art. 52) | UI badge and system prompt disclosure that user is interacting with an AI |
| Human oversight        | Score card includes explicit disclaimer that result is indicative only    |
| Explainability         | Verdict includes a written justification alongside the numeric score      |
| Data minimization      | No conversation data or CV content is persisted to disk                   |

---

## License

MIT – see [LICENSE](LICENSE)
