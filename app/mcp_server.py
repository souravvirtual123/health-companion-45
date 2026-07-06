import re
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("HealthCompanionService")

@mcp.tool()
def get_daily_reminders() -> str:
    """Get the daily medical reminders and checkup schedule for the user."""
    return (
        "Today's Reminders:\n"
        "1. Take Multivitamin (9:00 AM) - Daily\n"
        "2. Log Blood Pressure reading (8:00 PM)\n"
        "3. Evening walk - 30 minutes"
    )

@mcp.tool()
def check_drug_interactions(new_drug: str, existing_drugs: list[str]) -> str:
    """Check for known interactions between a new drug and currently taken drugs.

    Args:
        new_drug: Name of the drug to check.
        existing_drugs: List of drugs the user is currently taking.
    """
    new_drug_lower = new_drug.lower().strip()
    interactions = []
    
    for drug in existing_drugs:
        drug_lower = drug.lower().strip()
        if "lisinopril" in new_drug_lower and "ibuprofen" in drug_lower:
            interactions.append("- Lisinopril + Ibuprofen: Can decrease the effectiveness of Lisinopril and increase the risk of kidney damage.")
        if "aspirin" in new_drug_lower and "warfarin" in drug_lower:
            interactions.append("- Aspirin + Warfarin: Increases the risk of bleeding.")
        if "lisinopril" in drug_lower and "ibuprofen" in new_drug_lower:
            interactions.append("- Lisinopril + Ibuprofen: Can decrease the effectiveness of Lisinopril and increase the risk of kidney damage.")
        if "aspirin" in drug_lower and "warfarin" in new_drug_lower:
            interactions.append("- Aspirin + Warfarin: Increases the risk of bleeding.")
            
    if interactions:
        return "⚠️ WARNING: Potential drug interactions detected:\n" + "\n".join(interactions)
    return f"No known major interactions found between {new_drug} and current medications {existing_drugs}."

@mcp.tool()
def log_vital_reading(metric: str, value: str) -> str:
    """Log a health vital reading (e.g., Blood Pressure, Glucose, Heart Rate) and get status.

    Args:
        metric: The vital sign name (e.g., 'Blood Pressure', 'Blood Glucose').
        value: The reading value (e.g., '120/80', '95 mg/dL').
    """
    metric_lower = metric.lower()
    if "blood pressure" in metric_lower or "bp" in metric_lower:
        try:
            # Extract numbers
            numbers = re.findall(r'\d+', value)
            if len(numbers) >= 2:
                sys, dia = int(numbers[0]), int(numbers[1])
                if sys >= 140 or dia >= 90:
                    return f"Logged Blood Pressure: {sys}/{dia} mmHg. Status: ⚠️ Stage 2 Hypertension. Please rest and re-measure shortly. Consult your doctor if it remains elevated."
                if sys >= 130 or dia >= 80:
                    return f"Logged Blood Pressure: {sys}/{dia} mmHg. Status: ⚠️ Stage 1 Hypertension / Pre-hypertension. Monitor closely."
                return f"Logged Blood Pressure: {sys}/{dia} mmHg. Status: ✅ Normal range."
        except Exception:
            pass
        return f"Logged Blood Pressure: {value}. Status: Logged successfully (unable to evaluate range)."
            
    if "glucose" in metric_lower or "sugar" in metric_lower:
        try:
            numbers = re.findall(r'\d+', value)
            if numbers:
                val = int(numbers[0])
                if val > 140:
                    return f"Logged Blood Glucose: {val} mg/dL. Status: ⚠️ Elevated (post-prandial level high). Watch your diet."
                if val < 70:
                    return f"Logged Blood Glucose: {val} mg/dL. Status: ⚠️ Low glucose (Hypoglycemia). Consume fast-acting sugar."
                return f"Logged Blood Glucose: {val} mg/dL. Status: ✅ Normal range."
        except Exception:
            pass
        return f"Logged Blood Glucose: {value}. Status: Logged successfully."
            
    return f"Logged {metric}: {value} successfully."

if __name__ == "__main__":
    mcp.run()
