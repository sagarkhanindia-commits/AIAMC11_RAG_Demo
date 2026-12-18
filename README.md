# 🛠️ SRE Incident Runbook & Postmortem Assistant - Complete RAG System

> **A production-ready Retrieval-Augmented Generation (RAG) & LLM-as-a-Judge system for Site Reliability Engineers and On-Call Responders**

---

## 🎯 What You'll Build

A complete SRE incident triage and runbook assistant that retrieves exact fix steps and past-incident precedents from your operational documents with:

- ✅ **4 Advanced Chunking Strategies** (Token-based, Semantic, Agentic, Recursive)
- ✅ **Vector Database** (FAISS with local `BAAI/bge-small-en-v1.5` embeddings)
- ✅ **Automatic SRE Document Classification** (Runbooks, Postmortems, Google SRE Book, Kubernetes Docs)
- ✅ **Grounded Answers** (No hallucinated CLI flags — cites exact source files & pages)
- ✅ **Live LLM-as-a-Judge Audit** (Scores Faithfulness, Actionability, and Context Relevance on every query)

---

## 🎬 Demo

**Question:** "Pod is stuck in CrashLoopBackOff with exit code 137. What are the exact diagnostic and fix steps?"

**Answer:**
> "Exit code 137 indicates the Linux kernel OOM killer terminated the container. Run:
> ```bash
> kubectl describe pod <pod-name> -n <namespace> | grep -A 10 "Last State"
> kubectl patch deployment <deployment-name> -n <namespace> --type='json' -p='[{"op": "replace", "path": "/spec/template/spec/containers/0/resources/limits/memory", "value": "1Gi"}]'
> ```"
>
> 📄 *Source: [runbook | runbook_k8s_oom_and_drain.pdf | p.1]*
>
> ⚖️ *LLM-as-a-Judge Audit [PASSED SRE AUDIT]: Faithfulness 5/5 | Actionability 5/5 | Context Relevance 5/5*

**Question:** "How do I configure BGP routing on a Cisco ASR 9000?" *(Not in documents)*

**Answer:**
> "The retrieved SRE runbooks, postmortems, and Kubernetes documentation do not contain configuration steps for Cisco ASR 9000 BGP routing."

---

## 🏗️ Architecture
```text
┌───────────────────────────┐
│      SRE PDF Docs         │
│ (Runbooks, Postmortems,   │
│  SRE Book, K8s Guides)    │
└─────────────┬─────────────┘
              │
              ▼
┌───────────────────────────┐     ┌──────────────────────┐
│      Text Chunking        │────▶│      Embeddings      │
│      (4 strategies)       │     │  (bge-small-en-v1.5) │
└───────────────────────────┘     └──────────┬───────────┘
                                             │
                                             ▼
                                  ┌──────────────────────┐
                                  │        FAISS         │
                                  │     Vector Store     │
                                  └──────────┬───────────┘
                                             │
    ┌────────────────────────────────────────┘
    │
    ▼
┌──────────────┐     ┌──────────────┐     ┌──────────────┐     ┌──────────────────┐
│  Incident    │────▶│   Retrieve   │────▶│   Generate   │────▶│  LLM-as-a-Judge  │
│    Query     │     │    (FAISS)   │     │ (gpt-4o-mini)│     │ (Audit & Verify) │
└──────────────┘     └──────────────┘     └──────────────┘     └────────┬─────────┘
                                                                        │
                                                                        ▼
                                                               ┌──────────────────┐
                                                               │ Verified Fix &   │
                                                               │ Source Citations │
                                                               └──────────────────┘
```

---

## 🚀 Quick Start (5 Minutes)

### Prerequisites

- Python 3.10 or higher
- OpenAI API key
- 1GB free disk space

### Installation
```bash
# 1. Navigate to the project folder
cd rag_sre_agent

# 2. Create virtual environment
python -m venv venv

# 3. Activate virtual environment
# Windows PowerShell:
.\venv\Scripts\Activate.ps1
# Windows CMD:
.\venv\Scripts\activate.bat
# Mac/Linux:
source venv/bin/activate

# 4. Install dependencies
pip install pyyaml pypdf python-dotenv tqdm colorama faiss-cpu sentence-transformers pydantic langchain langchain-core langchain-community langchain-openai langchain-experimental langchain-text-splitters
```

> ⚠️ **Important:** Steps 2–3 are NOT optional. Always install into a **brand-new virtual environment** — never into system Python, the conda `base` environment, or a venv you used for another project. Make sure your prompt shows `(venv)` before running `pip install` and select `.\venv\Scripts\python.exe` as your VS Code interpreter.

### Configuration

1. Create a `.env` file in the project root:
```bash
cp .env.example .env
```

2. Edit `.env` and add your OpenAI API key:
```env
OPENAI_API_KEY=sk-your-actual-key-here
```

### Run the System
```bash
# Step 1: Add your SRE PDF files to data/pdfs/ folder

# Step 2: Ingest documents (choose chunking strategy)
python -m app.ingest semantic

# Step 3: Ask incident questions interactively (with live LLM-as-a-Judge audit)
python -m app.main
```

---

## 📚 Chunking Strategies Explained

| Strategy | Command | Best For | Speed |
|----------|---------|----------|-------|
| **Token-based** | `python -m app.ingest token_based` | Precise token control, preventing LLM context overflow | ⚡ Fast |
| **Semantic** | `python -m app.ingest semantic` | General incident Q&A and conceptual SRE book chapters | ⚡ Fast |
| **Agentic** | `python -m app.ingest agentic` | Complex postmortems — isolates Root Cause, Diagnostics, and Fix Steps | 🐌 Slow† |
| **Recursive** | `python -m app.ingest recursive` | Runbooks & Kubernetes docs — keeps CLI commands and code blocks intact | ⚡ Fast |

†Uses an LLM (`gpt-4o-mini`) to split text into self-contained incident sections (~$0.01 per 10 pages).

### Try Different Strategies
```bash
# Token-based: Best for strict token windows
python -m app.ingest token_based
python -m app.main

# Semantic: Recommended default
python -m app.ingest semantic
python -m app.main

# Agentic: Best logical separation (uses API credits)
python -m app.ingest agentic
python -m app.main

# Recursive: Best for CLI commands and YAML snippets
python -m app.ingest recursive
python -m app.main
```

---

## 🎓 Learning Objectives

After completing this project, you will understand:

### Core Concepts
- ✅ **SRE RAG Architecture**: Why exact command retrieval beats generic LLM advice during outages
- ✅ **Embeddings**: Local semantic search with `BAAI/bge-small-en-v1.5` and FAISS
- ✅ **Chunking Strategies**: Splitting runbooks without breaking multi-line `kubectl` or SQL blocks
- ✅ **Grounding & Citations**: Enforcing inline `[doc_type | source | p.page]` citations
- ✅ **LLM-as-a-Judge**: Automated guardrail auditing for Faithfulness, Actionability, and Relevance

### Technical Skills
- ✅ LangChain (`langchain-core`, `langchain-community`, `langchain-openai`, `langchain-experimental`)
- ✅ FAISS vector database persistence and retrieval
- ✅ Pydantic structured outputs (`with_structured_output`) for deterministic LLM evaluation
- ✅ YAML-driven pipeline configuration and CLI ergonomics

---

## 📁 Project Structure
```text
rag_sre_agent/
├── app/
│   ├── __init__.py
│   ├── ingest.py              # SRE PDF ingestion, metadata tagging & FAISS builder
│   ├── main.py                # Interactive on-call CLI with live LLM-as-a-Judge
│   ├── llm_judge.py           # Pydantic-structured SRE Judge evaluator
│   ├── eval_benchmark.py      # Offline regression benchmark runner
│   └── chunking_strategies.py # Token, Semantic, Agentic, and Recursive splitters
├── data/
│   └── pdfs/                  # 📥 Put your SRE PDF files here
├── vectorstore/               # FAISS storage (auto-generated)
├── config.yaml                # Model, chunking, retriever, and Judge settings
├── .env                       # Environment variables (OPENAI_API_KEY)
└── README.md                  # This file
```

---

## 🧪 Example Usage

### Interactive Mode with Live Judge Audit
```bash
python -m app.main
```
```text
🚨 Incident / Runbook Query > We are seeing database connection pool exhaustion in production. What past postmortem precedents and remediation steps apply?

🔍 Searching runbooks, postmortems, & K8s docs...

Based on past incident INC-2026-019 [postmortem | postmortem_2026_db_connection_pool.pdf | p.1]:
1. Terminate idle transactions exceeding 30 seconds on PostgreSQL primary:
   SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE state = 'idle in transaction' AND query_start < now() - interval '30 seconds';
2. Enforce emergency session timeouts:
   ALTER DATABASE prod_orders SET idle_in_transaction_session_timeout = '15s';
3. Restart PgBouncer connection pooler pods:
   kubectl rollout restart deployment/pgbouncer-pooler -n database

⚖️  LLM-AS-A-JUDGE AUDIT [PASSED SRE AUDIT]
   • Faithfulness:      5/5
   • Actionability:     5/5
   • Context Relevance: 5/5
   • Judge Critique:    All SQL and kubectl commands match the retrieved postmortem verbatim with accurate citations.
```

### Testing Grounding
```text
🚨 Incident / Runbook Query > How do I fix a Windows Blue Screen of Death?

🔍 Searching runbooks, postmortems, & K8s docs...

The retrieved SRE documents do not contain information on troubleshooting Windows Blue Screen of Death errors.
```

✅ **The system refuses to hallucinate commands outside its operational knowledge base!**

---

## ⚙️ Configuration

Edit `config.yaml` to customize:
```yaml
embeddings:
  model_name: "BAAI/bge-small-en-v1.5"

llm:
  model_name: "gpt-4o-mini"
  temperature: 0.0

judge:
  enabled: true
  model_name: "gpt-4o-mini"
  min_faithfulness_score: 4

chunking:
  chunk_size: 1000
  chunk_overlap: 200

vectordb:
  persist_directory: "vectorstore/sre_faiss_index"

retriever:
  top_k: 4
```

---

## 🔬 Advanced Features

### 1. Run Offline Evaluation Benchmark
```bash
python -m app.eval_benchmark
```
Runs all test incidents against the FAISS index, scores each response with `SRELLMJudge`, prints average Faithfulness/Actionability/Relevance scores, and saves a full audit report to `eval_report.json`.

### 2. Automatic SRE Metadata Tagging
Files placed in `data/pdfs/` are automatically tagged by category during ingestion:

- `runbook_*.pdf` → `doc_type: runbook`
- `postmortem_*.pdf` → `doc_type: postmortem`
- `google_sre_*.pdf` → `doc_type: google_sre_book`
- `k8s_*.pdf` → `doc_type: kubernetes_docs`

---

## 🎯 Use Cases

Adapt this RAG + LLM-as-a-Judge architecture for:

| Domain | Example Documents | Sample Questions |
|--------|-------------------|------------------|
| **SRE & DevOps** | Runbooks, postmortems, K8s guides | "How do I drain a node without violating PDBs?" |
| **Security Operations** | SOC playbooks, CVE advisories | "What are the containment steps for suspicious IAM role assumption?" |
| **Database Engineering** | Failover SOPs, query tuning guides | "How do we promote a PostgreSQL read replica?" |
| **Cloud Infrastructure** | Terraform drift guides, AWS/GCP SOPs | "How do we safely unlock a stuck Terraform state?" |

---

## 🛠️ Troubleshooting

### Issue: `ModuleNotFoundError: No module named 'langchain_core.memory'`
**Cause:** Newer `langchain-core` releases removed `langchain_core.memory`, which breaks the legacy `from langchain.schema import Document` import.

**Solution:** Import `Document` directly from `langchain_core.documents` in `app/ingest.py` and `app/chunking_strategies.py`:
```python
from langchain_core.documents import Document
```

### Issue: VS Code shows yellow squiggles (`Import "..." could not be resolved`)
**Cause:** VS Code Pylance is pointing to your global Python interpreter instead of `.\venv`.

**Solution:**
1. Press `Ctrl + Shift + P` → **Python: Select Interpreter** → select `.\venv\Scripts\python.exe`.
2. Press `Ctrl + Shift + P` → **Python: Restart Language Server**.

### Issue: `No module named 'app'`
**Solution:** Always run scripts using Python's module flag (`-m`) from the root `rag_sre_agent` directory:
```bash
python -m app.ingest semantic
python -m app.main
```

### Issue: `OPENAI_API_KEY not found`
**Solution:**
1. Ensure `.env` exists in the project root.
2. Add `OPENAI_API_KEY=sk-...` without extra spaces or quotes.

### Issue: `No PDF files found`
**Solution:** Add your `.pdf` files into `data/pdfs/` before running `python -m app.ingest`.

---

## 📊 Performance Metrics

| Metric | Value |
|--------|-------|
| **Ingestion Time** | ~10–15 seconds (4 SRE PDFs) |
| **Query + Judge Time** | ~2–4 seconds |
| **Embedding Model Size** | ~130MB (`BAAI/bge-small-en-v1.5`, local) |
| **Cost per Query (with Judge)** | ~$0.002 (`gpt-4o-mini`) |
| **Hallucination Guardrail** | Verified via `SRELLMJudge` (`min_faithfulness_score: 4`) |

---

## 🚀 Next Steps

### For Beginners
1. Ingest the 4 sample SRE PDFs (`runbook_k8s_oom_and_drain.pdf`, `postmortem_2026_db_connection_pool.pdf`, `google_sre_book_error_budgets.pdf`, `k8s_troubleshooting_networking_and_pods.pdf`).
2. Compare `recursive` vs `semantic` chunking using `python -m app.eval_benchmark`.

### For Intermediate Users
1. Add Markdown (`.md`) file ingestion alongside `.pdf` in `app/ingest.py`.
2. Switch generation and Judge models to local Ollama models (`ChatOllama`) for zero-cost air-gapped environments.
3. Add a Streamlit or FastAPI web UI for on-call Slack/PagerDuty links.

### For Advanced Users
1. Add Hybrid Search (**BM25 + FAISS**) so exact Kubernetes exit codes (`137`, `OOMKilled`, `SERVFAIL`) match with higher precision.
2. Add a self-correcting retrieval loop when `SRELLMJudge` flags a faithfulness score below `4`.

---

## 📄 License

This project is licensed under the MIT License — see the `LICENSE` file for details.
#   A I A M C 1 1 _ R A G _ D e m o  
 