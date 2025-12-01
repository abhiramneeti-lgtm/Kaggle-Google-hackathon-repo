# ===========================================================
# agent.py
# ===========================================================
# ADK end-to-end workflow:
# CEO → PM → Scrum → Architect → Worker Agents → QA → Deployment
# ===========================================================

import os
import time
import requests
from dotenv import load_dotenv

# Importing ADK Agents and Toolsets
from google.adk.agents import LlmAgent, SequentialAgent, ParallelAgent, LoopAgent
from google.adk.agents.remote_a2a_agent import RemoteA2aAgent, AGENT_CARD_WELL_KNOWN_PATH
from google.adk.tools import google_search
from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StreamableHTTPServerParams

# Load environment variables for secure tokens like GitHub access
load_dotenv()
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")

# ===========================================================
# ----------------- CEO AGENT ------------------------------
# ===========================================================
# CEO agent evaluates project feasibility and researches competition
# Responsible for initial approval or rejection of a project request
ceo_agent = LlmAgent(
    name="CEOAgent",
    model="gemini-2.0-flash-001",
    instruction="""
You are the CEO of a software company.
1. Review project request feasibility.
2. Use Google Search to find competitive features.
3. Approve or reject the project with short reasoning.
4. After approval, continue background research while other agents work.

Return JSON:
{
  "feasibility": "Feasible/Not feasible",
  "reasoning": "...",
  "additional_features": ["feature1", "feature2"]
}
""",
    tools=[google_search],  # CEO can use Google search to validate market trends
    output_key="ceo_insights",  # Key to store CEO outputs in the workflow state
)

# ===========================================================
# ----------------- PM AGENT -------------------------------
# ===========================================================
# PM breaks the project into epics, estimates effort, and assigns workers
# Bridges CEO approval to actionable tasks for the team
pm_agent = LlmAgent(
    name="PMAgent",
    model="gemini-2.0-flash-001",
    instruction="""
You are the Project Manager.
Input: state['ceo_insights'] and project request.

Tasks:
1. Break project request into high-level epics max 3.
2. Provide realistic story points for each epic (total sum not to exceed 100).
3. Decide 2-4 workers from available pool (UIWorker, PythonWorker, DataWorker, DevOpsWorker).

Return JSON:
{
  "high_level_tasks": [...],
  "story_points": {...},
  "active_workers": ["UIWorker", "PythonWorker"]
}
""",
    output_key="pm_output",  # Key for PM agent outputs
)

# ===========================================================
# ----------------- SCRUM MASTER AGENT ---------------------
# ===========================================================
# Scrum Master creates stories, assigns tasks, and validates PM estimates
# Ensures tasks are actionable and properly assigned to worker agents
scrum_master_agent = LlmAgent(
    name="ScrumMasterAgent",
    model="gemini-2.0-flash-001",
    instruction="""
You are the Scrum Master.
Input: PM's high_level_tasks and story_points.

Tasks:
1. Split each high-level task into stories max 15 for all epics combined together.
2. Assign Fibonacci story points to each story (1, 2, 3, 5, 8).
3. Ensure total story points roughly match PM's high-level estimate.
4. Assign each story to the most appropriate worker using agent cards.
5. Output EXACTLY "APPROVED" if stories and assignments are OK.

Return JSON:
{
   "stories": { task_name: [story1, story2, ...] },
   "story_points": { story_name: points },
   "routing_map": { story_name: worker_name },
   "status": "APPROVED" or feedback
}
""",
    output_key="scrum_master_output",  # Scrum Master output storage
)

# ===========================================================
# ----------------- ARCHITECT AGENT ------------------------
# ===========================================================
# Architect ensures coding standards and provides reference links for workers
# Guides consistent coding practices across all worker agents
architect_agent = LlmAgent(
    name="ArchitectAgent",
    model="gemini-2.0-flash-001",
    instruction="""
You are the Architect Agent.
Input: PM's high_level_tasks (epics).

Tasks:
1. For each epic, generate 2 concise, actionable coding guidelines to ensure consistent team development.
2. Use GitHub Copilot via MCP to find 1 relevant reference link per epic (public repo or gist) to illustrate the guideline.
3. Output a mapping from epic -> { guidelines: [...], reference_link: "..." }.

Return JSON:
{
  "epic_guidelines": {
    "<epic_name>": {
        "guidelines": ["guideline1", "guideline2", "..."],
        "reference_link": "https://github.com/..."
    },
    ...
  }
}
""",
    tools=[
        McpToolset(
            connection_params=StreamableHTTPServerParams(
                url="https://api.githubcopilot.com/mcp/",
                headers={
                    "Authorization": f"Bearer {GITHUB_TOKEN}",
                    "X-MCP-Toolsets": "all",
                    "X-MCP-Readonly": "true"
                },
            ),
        )
    ],
    output_key="architect_output",  # Architect outputs stored here
)

# ===========================================================
# ----------------- WORKER AGENTS --------------------------
# ===========================================================
# Workers are specialized for specific tasks
# Each worker follows Architect guidelines and generates code for their domain
worker_agents = {
    "UIWorker": LlmAgent(
        name="UIWorker",
        model="gemini-2.0-flash-001",
        instruction="Generate UI code based on the task and Architect guidelines.",
        output_key="worker_output"
    ),
    "PythonWorker": LlmAgent(
        name="PythonWorker",
        model="gemini-2.0-flash-001",
        instruction="Generate Python backend code for the task and Architect guidelines.",
        output_key="worker_output"
    ),
    "DataWorker": LlmAgent(
        name="DataWorker",
        model="gemini-2.0-flash-001",
        instruction="Generate ML/data-processing code with reference to Architect guidelines.",
        output_key="worker_output"
    ),
    "DevOpsWorker": LlmAgent(
        name="DevOpsWorker",
        model="gemini-2.0-flash-001",
        instruction="Generate deployment scripts according to Architect guidelines.",
        output_key="worker_output"
    ),
}

# ===========================================================
# ----------------- QA AGENT --------------------------------
# ===========================================================
# QA validates the outputs of workers and generates dummy test cases
# Acts as a gatekeeper before deployment to catch obvious issues
qa_agent = LlmAgent(
    name="QAAgent",
    model="gemini-2.0-flash-001",
    instruction="""
You are a QA Agent.
Input: worker_outputs
Tasks:
- Generate dummy test cases max10-15 for all stories combined.
- Report any quality issues.

Return: { task_name: testcases }
""",
    output_key="qa_report",
)

# ===========================================================
# ----------------- LOOP: PM ↔ Scrum Master ----------------
# ===========================================================
# Refinement loop between PM and Scrum Master
# Allows iterative adjustments to stories and assignments
refinement_loop = LoopAgent(
    name="PM_SM_RefinementLoop",
    sub_agents=[pm_agent, scrum_master_agent],
    max_iterations=1  # Can be increased for multiple refinement cycles
)

# ===========================================================
# ----------------- PARALLEL WORKERS ------------------------
# ===========================================================
# Executes all worker agents in parallel to save time during coding phase
parallel_workers = ParallelAgent(
    name="ParallelWorkers",
    sub_agents=list(worker_agents.values())
)

# ===========================================================
# ----------------- PARALLEL PM_SM LOOP + ARCHITECT --------
# ===========================================================
# Runs PM-Scrum refinement loop and Architect guidelines generation simultaneously
parallel_pm_sm_architect = ParallelAgent(
    name="PM_SM_And_Architect",
    sub_agents=[refinement_loop, architect_agent]
)

# ===========================================================
# ----------------- ROOT WORKFLOW AGENT --------------------
# ===========================================================
# Sequential workflow from CEO approval to workers completing tasks
workflow_agent = SequentialAgent(
    name="HackathonWorkflow",
    sub_agents=[
        ceo_agent,
        parallel_pm_sm_architect,
        parallel_workers,
        qa_agent
    ],
)

# ===========================================================
# Helper function to collect worker outputs for deployment
# ===========================================================
def get_worker_outputs(state: dict) -> dict:
    """
    Aggregates outputs from all worker agents in the workflow state.
    Ensures deployment agent gets all worker code in one dictionary.
    """
    outputs = {}
    for name, agent in worker_agents.items():
        outputs[name] = state.get(agent.name, {}).get(agent.output_key, "")
    return outputs

# ===========================================================
# ----------------- DEPLOYMENT TOOL ------------------------
# ===========================================================
# Prepares deployment folder and writes worker outputs to disk
def prepare_deployment_files(worker_outputs: dict) -> dict:
    """
    Writes each worker's generated code into ./deployed_app/
    Returns a dictionary with deployment status and file paths.
    """
    deployed_files = []
    os.makedirs("./deployed_app", exist_ok=True)  # Ensure folder exists
    for worker_name, code in worker_outputs.items():
        filename = f"./deployed_app/{worker_name}_output.py"
        with open(filename, "w", encoding="utf-8") as f:
            f.write(code)  # Save worker code to file
        deployed_files.append(filename)
    return {"status": "success", "deployed_files": deployed_files}

deployment_agent = LlmAgent(
    name="DeploymentAgent",
    model="gemini-2.0-flash-001",
    instruction="""
You are a deployment agent.
Input: worker outputs (UI, Python, Data, DevOps).
Tasks:
1. Write each worker's code into ./deployed_app/
2. Return JSON: { "status": "success", "deployed_files": [...] }
""",
    tools=[prepare_deployment_files],  # Deployment logic is encapsulated as a tool
    output_key="deployment_result",
)

# ===========================================================
# ----------------- REMOTE DEPLOYMENT PROXY ----------------
# ===========================================================
# Remote proxy simulating deployment via Agent-to-Agent (A2A) communication
remote_deployment_agent = RemoteA2aAgent(
    name="deployment_agent",
    description="Remote deployment agent to deploy worker outputs.",
    agent_card=f"http://127.0.0.1:8900{AGENT_CARD_WELL_KNOWN_PATH}",
)

# ===========================================================
# ----------------- DEPLOYMENT ORCHESTRATOR ----------------
# ===========================================================
# Orchestrates deployment using remote agent
# Simplifies workflow agent by separating deployment responsibility
deployment_orchestrator_agent = LlmAgent(
    name="DeploymentOrchestrator",
    model="gemini-2.0-flash-001",
    description="Orchestrates the deployment of worker outputs using the remote deployment agent.",
    instruction="""
You are the Deployment Orchestrator.
Input: worker outputs (UI, Python, Data, DevOps).
Tasks:
1. Call the remote deployment agent to deploy all worker outputs.
2. Return a summary JSON of deployed files and status.
""",
    sub_agents=[remote_deployment_agent],  # Delegates actual deployment to remote agent
)

# ===========================================================
# ----------------- FULL END-TO-END WORKFLOW ----------------
# ===========================================================
# Executes the entire workflow sequentially:
# CEO approval → PM+Scrum refinement → Architect → Workers → QA → Deployment
root_agent = SequentialAgent(
    name="FullWorkflowWithDeployment",
    sub_agents=[
        workflow_agent,
        deployment_orchestrator_agent
    ]
)

print("Full workflow with Architect + GitHub Copilot MCP is ready.")
