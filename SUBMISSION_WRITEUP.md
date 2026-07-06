# health-companion-45 Submission Write-Up

## Problem Statement

As people age (particularly past 45), managing personal health becomes more complex. Users face the challenges of:
- Tracking multiple prescriptions and vitamins with different schedules and dosages.
- Potential risks of negative drug-to-drug interactions.
- Evaluating daily vitals (blood pressure, blood glucose, heart rate) to know when readings are normal versus when they are elevated and require medical attention.

Health Companion 45 addresses these challenges by providing a secure, intelligent, and interactive medical companion designed to simplify scheduling and vital monitoring, while maintaining absolute safety.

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
```

## Concepts Used

1. **ADK Workflow (Graph API):** The entire application lifecycle is controlled by a stateful directed acyclic graph in [app/agent.py](file:///d:/my-first-AI/adk-worksspace-new/health-companion-45/app/agent.py#L229-L242).
2. **LlmAgent:** Specialized agents (`medication_specialist`, `metrics_evaluator`, and `orchestrator_agent`) defined in [app/agent.py](file:///d:/my-first-AI/adk-worksspace-new/health-companion-45/app/agent.py#L48-L105) orchestrate language-based tasks.
3. **AgentTool:** Wired in [app/agent.py](file:///d:/my-first-AI/adk-worksspace-new/health-companion-45/app/agent.py#L104) to allow the main orchestrator agent to seamlessly delegate tasks to sub-agents.
4. **MCP Server:** FastMCP server in [app/mcp_server.py](file:///d:/my-first-AI/adk-worksspace-new/health-companion-45/app/mcp_server.py) provides 3 domain-specific tools.
5. **Security Checkpoint:** Implemented as a node in [app/agent.py](file:///d:/my-first-AI/adk-worksspace-new/health-companion-45/app/agent.py#L111-L166) to handle PII scrubbing, injection detection, and medical consent checks.
6. **Agents CLI:** Scaffolding, configuration management, and playground running are managed through the `agents-cli`.

## Security Design

- **PII Scrubbing:** Replaces potential emails, phone numbers, and SSNs with redacted placeholders in the `security_checkpoint` before the LLM processes them. This is critical for patient privacy.
- **Prompt Injection:** Scans user inputs for standard prompt injection keywords and routes them to a `security_violation` node rather than letting the LLM execute them.
- **Medical Consent Check:** A domain-specific guardrail. To protect user liability and health, the companion refuses to answer medical questions until the user explicitly responds with `"I consent"` to a medical disclaimer.
- **Audit Logging:** Every security decision generates a structured JSON audit log indicating severity (INFO, WARNING, CRITICAL) for observability.

## MCP Server Design

Implemented in [app/mcp_server.py](file:///d:/my-first-AI/adk-worksspace-new/health-companion-45/app/mcp_server.py):
- `get_daily_reminders`: Fetches daily schedule and checklists.
- `check_drug_interactions`: A mockup database tool checking potential interactions (e.g. Lisinopril + Ibuprofen, Aspirin + Warfarin).
- `log_vital_reading`: Evaluates and flags abnormal blood pressure / blood glucose readings against medical ranges.

## HITL Flow (Human-in-the-Loop)

- **Why it matters:** In medical applications, autonomous agents should never write or commit changes (like scheduling a drug dose or booking a checkup) without the human explicitly confirming the action.
- **Implementation:** When a specialist proposes an action, it sets `pending_action` in `ctx.state`. The `router_node` flags the proposal and routes to `hitl_confirmation_node`, which yields a `RequestInput` payload to wait for the user's `"Yes"` or `"No"` confirmation before writing the medication/metric to the final session state.

## Demo Walkthrough

1. **Step 1: Consent Check:** The user greets the agent. The security checkpoint flags that consent has not been provided, routing the message to the disclaimer node.
2. **Step 2: Proposing Medication:** Once the user consents, they ask to add "Lisinopril 10mg once daily". The Medication Specialist proposals are paused by the `hitl_confirmation_node` for user confirmation.
3. **Step 3: Evaluating Vitals:** The user logs blood pressure "142/92". The Metrics Evaluator sub-agent calls the MCP server to parse it and returns a Stage 2 Hypertension warning.

## Impact / Value Statement

Health Companion 45 acts as a reliable first-line assistant for middle-aged and elderly individuals. By providing structured scheduling, instant interaction warnings, and basic vital assessments in a safe, consent-driven sandbox, it helps users stay on top of their health regimes while lowering the risk of medication errors.
