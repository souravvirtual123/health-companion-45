# health-companion-45

Health Companion 45 is a secure, intelligent, and interactive medical concierge agent tailored for users over 45. It assists with tracking medication, checking drug interactions, logging health metrics (blood pressure, blood glucose, heart rate), and managing checkup schedules, with human-in-the-loop validation and built-in safety controls.

## Prerequisites

* Python 3.11+
* [uv](https://docs.astral.sh/uv/getting-started/installation/) (fast package installer and manager)
* Gemini API Key (get one from [Google AI Studio](https://aistudio.google.com/apikey))

## Quick Start

```bash
git clone <repo-url>
cd health-companion-45
cp .env.example .env   # Add your GOOGLE_API_KEY to this file
make install
make playground        # Opens UI at http://localhost:18081
```

## Solution Architecture

```mermaid
graph TD
    START[START] --> SC[Security Checkpoint]
    
    SC -- "SECURITY_EVENT (Block / Consent Needed)" --> SV[Security Violation Node]
    SC -- "clear" --> ON[Orchestrator Node]
    
    ON --> RN[Router Node]
    
    subgraph "Multi-Agent Team"
        ON -- "AgentTool" --> MS[Medication Specialist]
        ON -- "AgentTool" --> ME[Metrics Evaluator]
    end
    
    subgraph "MCP Server"
        MS -- "Tool Use" --> MCP[HealthCompanionService MCP Server]
        ME -- "Tool Use" --> MCP
    end
    
    RN -- "confirm (Action proposed)" --> HITL[HITL Confirmation Node]
    RN -- "direct" --> FO[Final Output Node]
    
    HITL -- "User input (Yes/No)" --> FO
    SV --> FO
    
    classDef security fill:#f96,stroke:#333,stroke-width:2px;
    classDef hitl fill:#6cf,stroke:#333,stroke-width:2px;
    classDef agent fill:#9f9,stroke:#333,stroke-width:2px;
    
    class SC,SV security;
    class HITL hitl;
    class ON,MS,ME agent;
```

## How to Run

* **Playground Mode (Recommended):**
  ```bash
  make playground
  ```
  Runs the interactive web UI testing playground at http://localhost:18081.

* **API Server Mode:**
  ```bash
  make run
  ```
  Runs the local production FastAPI web server on port 8000.

## Sample Test Cases

### Test Case 1: Medical Consent Gate (Security check)
* **Input:** `Hi, I need help adding a medication.`
* **Expected:** The security checkpoint detects that the user hasn't consented yet. It routes the request to the Security Violation node.
* **Check:** The agent responds with a medical disclaimer and requests consent: *"Welcome to Health Companion 45. To protect your health, please read and reply 'I consent' to allow us to assist..."*

### Test Case 2: Medication Proposal & Human-in-the-Loop Confirmation
* **Input:** `I consent.` followed by `Please add a new medication: Lisinopril 10mg once daily.`
* **Expected:** The Orchestrator routes the request to the Medication Specialist. The specialist proposes the action using the `propose_action` tool. The Workflow pauses at the HITL node.
* **Check:** The playground UI shows a pause, and asks: *"Please confirm to proceed with this action: Lisinopril 10mg once daily? (Reply 'Yes' or 'No')"*. Reply `Yes` to confirm the action.

### Test Case 3: MCP Tool Vital Evaluation
* **Input:** `I just checked my blood pressure and it is 142/92. Should I be worried?`
* **Expected:** The Metrics Evaluator sub-agent calls the MCP tool `log_vital_reading` with the metric `Blood Pressure` and value `142/92`.
* **Check:** The agent logs the reading and warns about Stage 2 Hypertension: *"Logged Blood Pressure: 142/92 mmHg. Status: ⚠️ Stage 2 Hypertension. Please rest and re-measure shortly. Consult your doctor if it remains elevated."*

## Troubleshooting

1. **Error: `Failed to run agent (HTTP 500)` during startup:**
   * **Cause:** Typically due to missing dependencies or wrong model configuration.
   * **Fix:** Run `uv sync` to ensure all dependencies (`mcp`, `fastapi`, `uvicorn`, `google-adk`) are installed, and check that `.env` contains a valid `GEMINI_MODEL=gemini-2.5-flash`.

2. **Windows Hot-Reload Not Working (State seems stuck):**
   * **Cause:** The uvicorn reload mechanism conflicts with the Windows loop when subprocesses are active.
   * **Fix:** Stop the running servers and relaunch them:
     ```powershell
     Get-Process -Id (Get-NetTCPConnection -LocalPort 18081, 8090 -ErrorAction SilentlyContinue).OwningProcess | Stop-Process -Force
     make playground
     ```

3. **MCP Tool Call Fails (Traceback or empty response):**
   * **Cause:** The python command was unable to execute the `app.mcp_server` module.
   * **Fix:** Verify you are running within the virtual environment by executing `uv run python -m app.mcp_server` manually to see if it starts up correctly.

## Push to GitHub

1. Create a new repo at https://github.com/new
   - Name: health-companion-45
   - Visibility: Public or Private
   - Do NOT initialize with README (you already have one)

2. In your terminal, navigate into your project folder:
   ```bash
   cd health-companion-45
   git init
   git add .
   git commit -m "Initial commit: health-companion-45 ADK agent"
   git branch -M main
   git remote add origin https://github.com/<your-username>/health-companion-45.git
   git push -u origin main
   ```

3. Verify .gitignore includes:
   ```
   .env          # your API key — must NEVER be pushed
   .venv/
   __pycache__/
   *.pyc
   .adk/
   ```

⚠️ NEVER push .env to GitHub. Your API key will be exposed publicly.

## Assets

* **Architecture Diagram:** [assets/architecture_diagram.png](file:///d:/my-first-AI/adk-worksspace-new/health-companion-45/assets/architecture_diagram.png)
* **Cover Page Banner:** [assets/cover_page_banner.png](file:///d:/my-first-AI/adk-worksspace-new/health-companion-45/assets/cover_page_banner.png)

## Demo Script

Refer to the [DEMO_SCRIPT.txt](file:///d:/my-first-AI/adk-worksspace-new/health-companion-45/DEMO_SCRIPT.txt) for a complete spoken narration guide.
