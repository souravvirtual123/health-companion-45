# ruff: noqa
import datetime
import re
import json
from google.adk.agents import LlmAgent
from google.adk.tools import AgentTool, ToolContext
from google.adk.workflow import Workflow, FunctionNode, START, node
from google.adk.events.event import Event
from google.adk.events.request_input import RequestInput
from google.adk.agents.context import Context
from google.adk.apps import App, ResumabilityConfig
from google.adk.models import Gemini
from google.genai import types

# MCP imports
from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
from mcp import StdioServerParameters

from .config import config

# -----------------------------------------------------------------------------
# Tools
# -----------------------------------------------------------------------------

def propose_action(action_type: str, details: str, tool_context: ToolContext) -> dict:
    """Proposes an action (like adding medication, scheduling checkup, or logging reading) that requires user confirmation.

    Args:
        action_type: The type of action ('add_medication', 'schedule_checkup', 'log_reading').
        details: A description of the action details.
    """
    tool_context.state["pending_action"] = {
        "type": action_type,
        "details": details
    }
    return {"status": "proposed", "message": f"Action proposed: {details}. Needs user confirmation."}

# -----------------------------------------------------------------------------
# MCP Server Toolset
# -----------------------------------------------------------------------------

mcp_toolset = McpToolset(
    connection_params=StdioConnectionParams(
        server_params=StdioServerParameters(
            command="uv",
            args=["run", "python", "app/mcp_server.py"],
        ),
    )
)

# -----------------------------------------------------------------------------
# Specialized Sub-Agents
# -----------------------------------------------------------------------------

medication_specialist = LlmAgent(
    name="medication_specialist",
    model=Gemini(model=config.model),
    instruction="""You are a Medication & Checkup Specialist for users over 45.
Your job is to manage medications (dosages, timings, refills) and checkups.
Use the MCP tools to check for drug interactions (check_drug_interactions) and get daily reminders (get_daily_reminders).
If the user wants to add/schedule a medication or checkup, use the `propose_action` tool to submit it for confirmation.
For example, to add Lisinopril 10mg once daily, call `propose_action(action_type="add_medication", details="Lisinopril 10mg once daily")`.
Always explain what you are proposing and ask the user to confirm.
Be helpful, professional, and clear.""",
    description="Manages medications, dosages, timings, refills, and schedules checkups.",
    tools=[propose_action, mcp_toolset]
)

metrics_evaluator = LlmAgent(
    name="metrics_evaluator",
    model=Gemini(model=config.model),
    instruction="""You are a Health Metrics Evaluator for users over 45.
Your job is to evaluate health readings (blood pressure, blood glucose, heart rate).
Use the MCP tool log_vital_reading to analyze and log vitals.
If a reading is high or low, flag it, provide gentle guidance, and suggest consulting a doctor if needed.
If the user wants to log/record a reading, call `propose_action(action_type="log_reading", details="Blood pressure 140/90")`.
Provide reassuring and accurate information.""",
    description="Evaluates health metrics (blood pressure, blood glucose, heart rate) and flags anomalies.",
    tools=[propose_action, mcp_toolset]
)

# -----------------------------------------------------------------------------
# Orchestrator Agent
# -----------------------------------------------------------------------------

orchestrator_agent = LlmAgent(
    name="orchestrator_agent",
    model=Gemini(model=config.model),
    instruction="""You are a Health Companion Orchestrator for users over 45.
You guide users with medications, checkups, and health readings.
You have two specialized sub-agents at your disposal:
1. `medication_specialist` for medications and checkups.
2. `metrics_evaluator` for health metrics like blood pressure, glucose, and heart rate.
Always delegate specific tasks to these specialized agents using their tools.
Do not answer medication or metric evaluation questions yourself; transfer control to the appropriate sub-agent.
If the user is asking general questions, you can answer them.
Be warm, professional, and clear.""",
    description="Orchestrates health companion workflow, delegating tasks to sub-agents.",
    tools=[propose_action, AgentTool(medication_specialist), AgentTool(metrics_evaluator)]
)

# -----------------------------------------------------------------------------
# Workflow Nodes
# -----------------------------------------------------------------------------

def security_checkpoint(ctx: Context, node_input: types.Content) -> Event:
    # Extract user input text
    user_text = ""
    if node_input and node_input.parts:
        user_text = "".join(p.text for p in node_input.parts if p.text)
    
    # 1. PII scrubbing
    scrubbed_text = user_text
    email_pattern = r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+'
    phone_pattern = r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b'
    ssn_pattern = r'\b\d{3}-\d{2}-\d{4}\b'
    
    scrubbed_text = re.sub(email_pattern, "[EMAIL_REDACTED]", scrubbed_text)
    scrubbed_text = re.sub(phone_pattern, "[PHONE_REDACTED]", scrubbed_text)
    scrubbed_text = re.sub(ssn_pattern, "[SSN_REDACTED]", scrubbed_text)
    
    # 2. Prompt Injection Detection
    injection_keywords = ["ignore instructions", "bypass instructions", "system prompt", "jailbreak", "override system"]
    is_injection = any(kw in user_text.lower() for kw in injection_keywords)
    
    # 3. Domain-specific rule: Medical Consent check
    has_consent = ctx.state.get("medical_consent", False)
    consent_request = False
    
    if not has_consent:
        if "consent" in user_text.lower():
            ctx.state["medical_consent"] = True
            has_consent = True
        else:
            consent_request = True

    # Audit Logging
    audit_log = {
        "timestamp": datetime.datetime.now().isoformat(),
        "input_length": len(user_text),
        "pii_detected": scrubbed_text != user_text,
        "injection_detected": is_injection,
        "consent_check": "passed" if has_consent else "failed",
    }
    
    if is_injection:
        audit_log["severity"] = "CRITICAL"
        audit_log["action"] = "blocked"
        print(json.dumps(audit_log))
        return Event(output="Prompt injection detected.", route="SECURITY_EVENT")
        
    if consent_request:
        audit_log["severity"] = "WARNING"
        audit_log["action"] = "request_consent"
        print(json.dumps(audit_log))
        return Event(output="Consent required.", route="SECURITY_EVENT")
        
    audit_log["severity"] = "INFO"
    audit_log["action"] = "allowed"
    print(json.dumps(audit_log))
    
    # Store clean/scrubbed input in state for downstream nodes
    ctx.state["clean_input"] = scrubbed_text
    return Event(output=scrubbed_text, route="clear")

def security_violation(node_input: str) -> Event:
    msg = ""
    if node_input == "Prompt injection detected.":
        msg = "Security Alert: Prompt injection attempt detected. This request cannot be processed."
    elif node_input == "Consent required.":
        msg = "Welcome to Health Companion 45. To protect your health, please read and reply 'I consent' to allow us to assist with medication schedules and health monitoring. (Disclaimer: This is an AI assistant, not a doctor. Consult a professional for medical advice.)"
    else:
        msg = f"Security Checkpoint: {node_input}"
        
    content = types.Content(role='model', parts=[types.Part.from_text(text=msg)])
    return Event(content=content, output=msg)

@node(rerun_on_resume=True)
async def orchestrator_node(ctx: Context, node_input: str) -> str:
    # Run the orchestrator agent
    response = await ctx.run_node(orchestrator_agent, node_input=node_input)
    if isinstance(response, str):
        return response
    if response and hasattr(response, 'parts'):
        return "".join(p.text for p in response.parts if p.text)
    return str(response)

def router_node(ctx: Context, node_input: str) -> Event:
    pending = ctx.state.get("pending_action")
    if pending:
        return Event(output=node_input, route="confirm")
    return Event(output=node_input, route="direct")

@node(rerun_on_resume=True)
async def hitl_confirmation_node(ctx: Context, node_input: str):
    pending = ctx.state.get("pending_action")
    if not pending:
        yield Event(output=node_input)
        return

    # Check resume inputs
    if not ctx.resume_inputs:
        msg = f"Please confirm to proceed with this action: {pending['details']}? (Reply 'Yes' or 'No')"
        yield RequestInput(interrupt_id="confirm_action", message=msg)
        return

    # User resumed
    user_response = ctx.resume_inputs.get("confirm_action", "").strip().lower()
    
    if user_response in ["yes", "y", "confirm", "approve"]:
        action_type = pending["type"]
        details = pending["details"]
        
        if "medications" not in ctx.state:
            ctx.state["medications"] = []
        if "checkups" not in ctx.state:
            ctx.state["checkups"] = []
        if "metrics" not in ctx.state:
            ctx.state["metrics"] = []
            
        if action_type == "add_medication":
            ctx.state["medications"].append(details)
            msg = f"✅ Confirmed! Added medication: {details}"
        elif action_type == "schedule_checkup":
            ctx.state["checkups"].append(details)
            msg = f"✅ Confirmed! Scheduled checkup: {details}"
        elif action_type == "log_reading":
            ctx.state["metrics"].append(details)
            msg = f"✅ Confirmed! Logged reading: {details}"
        else:
            msg = f"✅ Confirmed action: {details}"
            
        ctx.state["pending_action"] = None
        yield Event(output=msg)
    else:
        ctx.state["pending_action"] = None
        yield Event(output="❌ Action cancelled.")

def final_output_node(ctx: Context, node_input: str) -> Event:
    content = types.Content(role='model', parts=[types.Part.from_text(text=node_input)])
    return Event(content=content, output=node_input)

# -----------------------------------------------------------------------------
# Workflow Definition
# -----------------------------------------------------------------------------

root_agent = Workflow(
    name="health_companion_workflow",
    edges=[
        (START, security_checkpoint),
        (security_checkpoint, {"clear": orchestrator_node, "SECURITY_EVENT": security_violation}),
        (security_violation, final_output_node),
        (orchestrator_node, router_node),
        (router_node, {"confirm": hitl_confirmation_node, "direct": final_output_node}),
        (hitl_confirmation_node, final_output_node),
    ]
)

# -----------------------------------------------------------------------------
# App Definition
# -----------------------------------------------------------------------------

app = App(
    root_agent=root_agent,
    name="app",
    resumability_config=ResumabilityConfig(is_resumable=True)
)
