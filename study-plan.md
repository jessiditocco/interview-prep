# Interview Study Plan

## Coding

1. Read the Big O notation section of *Cracking the Coding Interview*. Do all of the practice problems in there.
2. [Review concepts in NeetCode Data Structures and Algorithms for Beginners](https://neetcode.io/courses/dsa-for-beginners/2)
   - Start with the Algorithms & Data Structures for Beginners [videos](https://neetcode.io/courses/dsa-for-beginners/0).
3. [NeetCode 150](https://neetcode.io/practice/practice/neetcode150) — do all of the problems.
   1. Easy
   2. Medium
   3. Hard?

After the above, consider:
- Courses: "Data Structures and Algorithms begginers" course: for each lecture, complete the suggested problems.
- Courses → Advanced Algorithms. Watch new vidoes and do all of the problems in there.
- NeetCode "Core Skills": a foundational 20-problem track on implementing raw data structures from scratch before diving into algorithmic problem-solving.



## System Design

1. Read through concepts in [Hello Interview System Design](https://www.hellointerview.com/learn/system-design/in-a-hurry/introduction).
2. INSTEAD: Check Aced.
3. Can also check out [Staff-level system design](https://www.hellointerview.com/blog/staff-level-system-design).

## General Technical Concepts

1. Study the flash cards in this repo. (Ask Claude to make you an HTML page with these concepts.)

## Behavioral Questions

1. Eventually add behavioral and project-based questions.

## AI Engineering & Agents

### Goal

Develop practical AI engineering skills and prepare for interviews focused on LLM-powered applications and AI agents. Leverage existing software engineering experience with Python, FastAPI, React, PostgreSQL, APIs, and distributed systems.

**Target pace:** 6 weeks, approximately 7–10 hours per week, alongside coding and system design interview preparation.

### What to Learn

1. **LLM fundamentals:** Tokens, embeddings, transformers, attention, training vs. inference, context windows, sampling/temperature, and hallucinations.
2. **LLM application development:** Prompting, structured outputs, streaming, tool/function calling, embeddings, and retrieval-augmented generation (RAG).
3. **AI agents:** Agent loops, planning, tool execution, state, memory, orchestration, multi-agent tradeoffs, and Model Context Protocol (MCP).
4. **Production reliability:** Evaluation datasets, tracing, observability, retries, rate limits, guardrails, prompt injection, latency, and cost.
5. **AI system design:** Vector databases, chunking, retrieval quality, caching, model selection, scaling, and architectural tradeoffs.

### Courses and Video Resources

| Resource | Best for | Link |
|---|---|---|
| Andrej Karpathy — *Deep Dive into LLMs* and *Neural Networks: Zero to Hero* | Understanding how LLMs work | https://karpathy.ai/zero-to-hero.html |
| DeepLearning.AI Short Courses | Practical LLM apps, tool use, agentic workflows, and RAG | https://www.deeplearning.ai/short-courses/ |
| Hugging Face Agents Course | Agent fundamentals, tools, frameworks, and exercises; includes reading and coding | https://huggingface.co/learn/agents-course/unit0/introduction |
| LangChain Academy — *Introduction to LangGraph (Python)* | Stateful agent workflows, persistence, orchestration, and evaluation | https://academy.langchain.com/ |
| ByteByteGo (YouTube) | Visual system design explanations, including AI-related architectures | https://www.youtube.com/@ByteByteGo |

**Suggested order:** Karpathy → DeepLearning.AI → Hugging Face Agents → LangGraph Academy → AI system design practice. Use ByteByteGo throughout for supplemental architecture explanations.

### Six-Week Checklist

#### Week 1 — Understand LLMs (6–8 hours)
- [ ] Watch Karpathy's *Deep Dive into LLMs*.
- [ ] Understand tokens, embeddings, attention, and inference.
- [ ] Explain temperature, context windows, and hallucinations in your own words.

**Interview checkpoint:** Explain how an LLM generates a response and what affects output quality.

#### Week 2 — Build with LLM APIs (8–10 hours)
- [ ] Take a practical DeepLearning.AI LLM application course.
- [ ] Implement structured outputs, streaming, and tool/function calling.
- [ ] Build a simple Python FastAPI AI service.

**Interview checkpoint:** Explain structured output validation, tool-call handling, and streaming tradeoffs.

#### Week 3 — Build Your First Agent (8–10 hours)
- [ ] Complete Hugging Face Agents Course fundamentals.
- [ ] Implement a tool-calling agent loop **without a framework**.
- [ ] Add tool error handling, retries, timeouts, and step limits.

**Interview checkpoint:** Explain the difference between a fixed workflow and an agent that dynamically selects tools.

#### Week 4 — RAG and Memory (8–10 hours)
- [ ] Learn embeddings, document chunking, and vector search.
- [ ] Build retrieval over a document collection.
- [ ] Compare retrieval quality and answer groundedness using test questions.

**Interview checkpoint:** Explain when RAG is appropriate, how to evaluate retrieval, and how it differs from fine-tuning.

#### Week 5 — Production Agents (8–10 hours)
- [ ] Complete introductory LangGraph lessons.
- [ ] Add agent state, persistence, and human approval for consequential actions.
- [ ] Implement tracing, evaluations, and prompt-injection defenses.

**Interview checkpoint:** Explain how to debug, monitor, secure, and evaluate a production agent.

#### Week 6 — AI Interview Practice (7–10 hours)
- [ ] Design a customer-support AI agent.
- [ ] Design a document Q&A system using RAG.
- [ ] Practice explaining latency, cost, reliability, security, and scaling tradeoffs.

**Interview checkpoint:** Present a complete architecture, failure modes, evaluation strategy, and operational metrics.

### Portfolio Project: AI Research Agent with Document Retrieval

Build a production-style agent that answers questions about documents, retrieves evidence, calls tools, and cites its sources.

**Suggested stack:** Python, FastAPI, PostgreSQL + pgvector, an LLM API, and React.

```text
React chat interface
        |
        v
FastAPI + agent orchestration
        |
        +--> LLM API
        +--> Tool / search APIs
        +--> PostgreSQL + pgvector
        |
        v
Tracing + evaluations + metrics
```

#### Milestones

- [ ] Build a chat UI and FastAPI endpoint with streamed responses.
- [ ] Ingest documents, chunk them, create embeddings, and store them in pgvector.
- [ ] Retrieve relevant passages and return answers with citations.
- [ ] Add at least one external tool and a bounded agent loop.
- [ ] Validate structured tool inputs and outputs; handle tool failures.
- [ ] Add state/persistence and human approval for sensitive actions.
- [ ] Create an evaluation set for retrieval accuracy, answer groundedness, and tool success.
- [ ] Track latency, token usage, cost, and errors.
- [ ] Document architecture, security boundaries, tradeoffs, and known limitations in the README.

### Interview Topics to Be Ready For

- How do tokens, embeddings, transformers, and attention work?
- What is the difference between training, fine-tuning, and inference?
- How does an agent decide when to call a tool?
- When would you choose a deterministic workflow over an autonomous agent?
- What is MCP, and how does it relate to tool integrations?
- How do you design a RAG pipeline and measure retrieval quality?
- When would you use RAG versus fine-tuning?
- How do you handle prompt injection and untrusted tool outputs?
- How do you evaluate an agent whose output varies between runs?
- How do you control latency, cost, and runaway tool calls?
- What should be persisted as conversation state versus retrieved as long-term memory?
- How would you scale an AI-powered service and monitor failures?

### Study Notes Structure

Suggested location in the interview-prep repository:

```text
interview-prep/
└── ai-engineering/
    ├── README.md                 # This study plan
    ├── llm-fundamentals.md
    ├── llm-applications.md
    ├── agents-and-tool-calling.md
    ├── rag-and-vector-search.md
    ├── evaluations-and-safety.md
    ├── ai-system-design.md
    └── projects/
        └── research-agent/
```

### Scope Reminder

This plan prioritizes **applied AI engineering** (building reliable products with LLMs and agents), not ML research. For roles focused on model training, add PyTorch, optimization, fine-tuning, model evaluation, and deeper ML mathematics.
