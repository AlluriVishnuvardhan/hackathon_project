def generate_report(changes_data: dict, impact_data: dict) -> str:
    """
    Translates technical compliance JSONs into a CEO-ready plain text report.
    """
    
    # 1. Gather context from Step 4 (Changes)
    # Using 'summary' from changes or defaulting to first 'added'/'modified' list item
    new_regulations = changes_data.get("summary")
    if not new_regulations:
       new_regulations_list = changes_data.get("added", []) + changes_data.get("modified", [])
       new_regulations = new_regulations_list[0] if new_regulations_list else "Unknown Regulatory Change"
    
    # 2. Gather context from Step 5 (Impact)
    compliance_status = impact_data.get("compliance_status", "UNKNOWN").replace("-", " ").capitalize()
    risk_level = impact_data.get("risk_level", "UNKNOWN").upper()
    affected_areas = ", ".join(impact_data.get("affected_areas", []))
    impact = impact_data.get("impact", "No direct impact calculated.")
    actions = "\n".join([f"- {action}" for action in impact_data.get("actions_required", [])])
    
    # Determine conclusion tone based on compliance
    conclusion = "Immediate action required" if risk_level == "HIGH" else "Monitor for further adjustments"

    # Assemble Report
    report = f"""Estimated Risk: ₹10–20 lakh penalty

AI Compliance Report

New Regulation Detected:
{new_regulations}

Affected Areas:
{affected_areas}

Business Impact:
Company is {compliance_status.lower()}
{impact}

Risk Level:
{risk_level}

Recommended Actions:
{actions}

Conclusion:
{conclusion}
"""
    return report

if __name__ == "__main__":
    # --- Sample Testing Data from Step 4 & 5 ---
    sample_changes = {
      "added": ["Mandatory digital KYC required for all loan originations."],
      "removed": ["Physical signature waivers."],
      "modified": ["Net capital minimum for NBFC operating loans increased to 50 lakh."],
      "summary": "Capital requirement increased"
    }

    sample_impact = {
      "affected_areas": ["Compliance", "Operations (Loans)"],
      "compliance_status": "NON-COMPLIANT",
      "risk_level": "HIGH",
      "impact": "Current 10 lakh capitalization falls under the new 50 lakh minimum baseline.",
      "actions_required": ["Increase capital to ₹50 lakh", "Halt new loan originations until capital restructuring is complete"]
    }

    # Generate and print
    report = generate_report(sample_changes, sample_impact)
    print(report)
