<div align="center">

# 🧠 Greedy Router

### Cost-Aware LLM Routing & LLMOps Observability

**Route every prompt to the cheapest safe path — Guardrail → Cache → MongoDB → Cheap Model → Strong Model → Fallback.**

[![Live Demo](https://img.shields.io/badge/🚀_Live_Demo-Vercel-black?style=for-the-badge&logo=vercel)](https://greedy-router.vercel.app)
[![Backend API](https://img.shields.io/badge/⚡_API-Render-46E3B7?style=for-the-badge&logo=render)](https://greedy-router-api.onrender.com/health)
[![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React_+_Vite-61DAFB?style=for-the-badge&logo=react&logoColor=black)](https://react.dev)
[![MongoDB](https://img.shields.io/badge/MongoDB_Atlas-47A248?style=for-the-badge&logo=mongodb&logoColor=white)](https://mongodb.com)
[![Redis](https://img.shields.io/badge/Redis-Upstash-DC382D?style=for-the-badge&logo=redis&logoColor=white)](https://upstash.com)
[![LiteLLM](https://img.shields.io/badge/LiteLLM-Gateway-8B5CF6?style=for-the-badge)](https://litellm.ai)

</div>

---

## 📖 Overview

**Greedy Router** is a production-style LLM gateway that decides *how* to answer every user prompt as cheaply and safely as possible.

Instead of sending every request to an expensive LLM, it routes each prompt through a multi-stage decision pipeline:

1. 🛡️ **Input Guardrail** — blocks prompt injection & PII before any model call (`403 Forbidden`, `$0`).
2. ⚡ **Redis Cache** — identical normalized prompts return in **~1.5 ms at $0 cost**.
3. 🗄️ **Tier 1 DB-Direct** — structured lookups (orders, customers, refunds, inventory, tickets) are answered directly from **MongoDB** without any LLM call.
4. 🧠 **Tier 2 Semantic Routing** — classifies intent and routes Simple/Math to the **Cheap Model** and Complex/Code/Creative to the **Strong Model**.
5. 🔁 **Retry + Fallback** — timeouts and rate limits trigger **exponential backoff**, then a **Fallback Model**.
6. 🚧 **Output Guardrail** — unsafe or PII-containing responses are redacted before returning.
7. 📊 **LLMOps Logger** — every request is stored in MongoDB (`llmops_logs`) for observability.
8. 🧪 **Nightly Eval Runner** — runs a **fixed 50-task exam** across **3 policies** and generates a **Cost vs Accuracy Trade-off** report.

---

## 🧭 Architecture Flow

```mermaid
flowchart TD
    A[External App / Test Script] -->|POST /v1/chat| B[Input Guardrail]
    B -->|PII / Injection / Unauthorized| C[403 Forbidden $0 Cost]
    B -->|Safe| D{Cache Lookup?}
    D -->|Hit| E[Return Cached Response <5ms Latency]
    D -->|Miss| F[GREEDY ROUTER]

    F -->|Tier 1: DB-Direct Pattern Detected| G[Execute NoSQL Query]
    G -->|Success| H[Format JSON Response]
    G -->|Failure| I[Fallback to LLM Synthesis]

    F -->|Tier 2: Semantic Classification| J{Intent Category?}
    J -->|Simple / Math| K[Cheap Model - Gemini Flash Lite]
    J -->|Complex / Code / Creative| L[Strong Model]

    K --> M{Success?}
    L --> M
    M -->|Timeout / Rate Limit| N[Retry w/ Exponential Backoff]
    N -->|Max Retries Exceeded| O[Fallback Model]
    M -->|Success| P[Output Guardrail]
    N -->|Success| P
    O --> P

    P -->|Factuality / Safety Fail| Q[Redact / Safe Response]
    P -->|Pass| R[LLMOps Logger]
    Q --> R

    R -->|One Row Per Request| S[(MongoDB llmops_logs)]
    R -->|Update Cache| T[(Redis)]

    U[Nightly Eval Runner] -->|Fixed 50-Task Exam| V[3 Policies]
    V -->|Always-Cheap / Always-Strong / Auto-Router| W[Score: Cost + Pass Rate]
    W --> X[Comparative Report: Cost vs Accuracy Trade-off]
