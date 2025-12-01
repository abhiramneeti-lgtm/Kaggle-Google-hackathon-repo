# ===========================================================
# deployment_server.py
# ===========================================================
import os
from google.adk.a2a.utils.agent_to_a2a import to_a2a
from agent import deployment_agent  # import only the deployment agent
import uvicorn

# ===========================================================
# 3️⃣ Expose Deployment Agent via A2A
# ===========================================================
deployment_a2a_app = to_a2a(
    deployment_agent,
    port=8900,                     # Port your server will run on
)

# ===========================================================
# Start Uvicorn server
# ===========================================================
if __name__ == "__main__":
    print("🟢 Starting Deployment A2A server on http://127.0.0.1:8900 ...")
    uvicorn.run(
        "deployment_server:deployment_a2a_app",
        host="127.0.0.1",
        port=8900,
        log_level="debug",
    )
