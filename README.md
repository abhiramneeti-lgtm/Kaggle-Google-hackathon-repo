# Kaggle-Google-hackathon-repo [Demo Video](https://youtu.be/Q8MO3dUbNbM?si=gZ8-KReSlnL1q_QU)

Important: ✅ How to Run the System - in case of doubt refer to the demo video above

Start the Deployment Server (A2A Service)
First, run the deployment server so the Uvicorn-based A2A agent is online:

python deployment_server.py


This keeps the remote deployment agent running at:

http://127.0.0.1:8900


Open a second terminal and run the workflow
In a new terminal window, you can choose either:

A) ADK CLI Execution

adk run agent.py


or

B) ADK Web UI

adk web agent.py


Environment Variables (.env)
Make sure your .env file includes your personal API keys:

GITHUB_TOKEN=your_github_copilot_token
GOOGLE_API_KEY=your_gemini_key

LLM Choice Rationale
I used Gemini 2.5 Pro for the CEO, PM, and Architect agents because these roles require deep reasoning, long-context planning, architectural analysis, and high-quality code review. For all execution-oriented roles—Workers, QA, Deployment—I used Gemini 2.5 Flash, which delivers fast, cost-efficient, high-volume code generation ideal for parallel workloads.

---

# 🚀 ADK Multi-Agent Workflow – End-to-End Automated Software Development

This repository contains a full **Google ADK (Agent Development Kit)** powered multi-agent system that automates the entire software-development lifecycle using LLM agents.

This framework simulates a real-world company workflow:

> **CEO → PM → Scrum Master → Architect → Worker Agents → QA → Deployment**

It includes:

* Multi-agent orchestration (Sequential, Parallel, Loop)
* GitHub Copilot MCP integration
* Worker code generation (UI, Python, Data, DevOps)
* A2A (Agent-to-Agent) remote deployment server
* Automated folder-based deployment output

---

## 📁 Project Structure

```
.
├── agent.py                # Main workflow + agent definitions
├── deployment_server.py    # Remote Deployment Agent (A2A)
├── deployed_app/           # Auto-generated worker outputs (after run)
├── .env                    # GITHUB_TOKEN and other secrets
└── README.md
```

---

## 🧠 System Overview

### 1. **CEO Agent**

* Reviews feasibility.
* Performs competitive research via **Google Search Tool**.
* Outputs feasibility + market insights.

### 2. **Project Manager (PM)**

* Breaks the request into epics.
* Assigns story points.
* Selects the best workers.

### 3. **Scrum Master**

* Converts epics → stories.
* Assigns Fibonacci points.
* Maps each story to a worker agent.
* Validates the PM’s plan (`status = "APPROVED"`).

### 4. **Architect Agent**

* Generates coding guidelines per epic.
* Retrieves real GitHub references via **Copilot MCP**.
* Workers use these guidelines.

### 5. **Worker Agents**

* **UIWorker** → UI code
* **PythonWorker** → Backend logic
* **DataWorker** → ML/ETL
* **DevOpsWorker** → Deployment, CI/CD

These run **in parallel** using `ParallelAgent`.

### 6. **QA Agent**

* Validates worker outputs.
* Generates 10–15 dummy test cases.

### 7. **Deployment Workflow**

Two-stage deployment:

#### (A) Local Deployment Agent

Writes output to:

```
./deployed_app/<Worker>_output.py
```

#### (B) Remote Deployment via A2A

Your `deployment_server.py` hosts a remote deployment agent at:

```
http://127.0.0.1:8900/.well-known/agent-card
```

The Orchestrator calls it for final deployment.

---

## 🏗️ Architecture Diagram

```
                       ┌──────────────┐
                       │     CEO      │
                       └───────┬──────┘
                               │
                 ┌─────────────┴─────────────┐
                 │ Parallel: PM + Architect  │
                 └───────┬───────────┬──────┘
                         │           │
                ┌────────┘           └─────────┐
                │      Refinement Loop         │
                │     PM ↔ Scrum Master        │
                └──────────────┬───────────────┘
                               │
                        Worker Agents
           ┌────────────┬─────────────┬─────────────┬─────────────┐
           │ UIWorker   │ PythonWorker│ DataWorker  │ DevOpsWorker │
           └────────────┴─────────────┴─────────────┴─────────────┘
                               │
                            QA Agent
                               │
                       Deployment Orchestrator
                               │
               Remote Deployment Agent (A2A Server)
```

---

## ⚙️ Installation & Setup

### 1️⃣ Install Dependencies

```bash
pip install -r requirements.txt
```

### 2️⃣ Create `.env` file

```
GITHUB_TOKEN=your_github_copilot_token_here
```

This token is required for the **Architect Agent** to query GitHub Copilot MCP.

---

## 🚀 Running the Project

### Step 1: Start the Deployment Server (A2A)

```bash
python deployment_server.py
```

You should see:

```
🟢 Starting Deployment A2A server on http://127.0.0.1:8900 ...
```

---

### Step 2: Run the Full Multi-Agent Workflow

```bash
python agent.py
```

After execution, generated worker code will appear in:

```
./deployed_app/
```

---

## 📦 Output (After Running)

You will get files like:

```
./deployed_app/UIWorker_output.py
./deployed_app/PythonWorker_output.py
./deployed_app/DataWorker_output.py
./deployed_app/DevOpsWorker_output.py
```

Each file contains LLM-generated code tailored to the Architect’s guidelines.

---

## 🔥 Key Features

### ✓ End-to-End Multi-Agent Workflow

Handles everything from feasibility → development → testing → deployment.

### ✓ Massive Parallelization

Workers generate code simultaneously using `ParallelAgent`.

### ✓ Real GitHub-Aware Coding Standards

Architect agent uses **Copilot MCP** to fetch public GitHub reference links.

### ✓ Remote Deployment via A2A

Fully decoupled deployment service.

### ✓ Clean State Passing

Each agent writes its output using `output_key`, enabling clear state transitions.

---

## 🛠️ Troubleshooting

### ❗ `401 UNAUTHENTICATED`

Fix:

* Ensure correct **Copilot personal access token** in `.env`
* Token must support MCP endpoints.

### ❗ Deployment Agent Not Found

Ensure A2A server is running:

```
http://127.0.0.1:8900/.well-known/agent-card
```

---

## 📜 License

This project is licensed under the MIT License.

---

