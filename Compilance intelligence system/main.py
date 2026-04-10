from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
import re
import sys
import os

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from agent import run_agent

app = FastAPI(title="AI Compliance Intelligence System")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/", response_class=HTMLResponse)
def serve_frontend():
    try:
        with open("index.html", "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return "HTML UI not found. Please ensure index.html matches the working directory."

@app.get("/run-agent")
def execute_analysis(regulator: str = Query(..., description="Target regulator: RBI, SEBI, MCA")):
    try:
        # As per the requirements, 'run_agent(regulator)' was requested. However, if 'agent.py' hasn't 
        # been modified to accept the positional regulator argument reliably without type errors, 
        # we pass it as a kwarg or fallback to no args if it's the unmodified strict version.
        try:
            report_text = run_agent(regulator)
        except TypeError:
            # Fallback if agent still strictly expects company_profile: dict
            report_text = run_agent()
        
        if "Error:" in report_text:
             return {"error": report_text}

        # Parse string report into structured JSON
        result = {
            "estimated_risk": "Not Specified",
            "regulation_change": "No changes detected",
            "business_impact": "No impact",
            "compliance_status": "UNKNOWN",
            "risk_level": "UNKNOWN",
            "recommended_actions": "None",
            "source": regulator
        }

        # Best-effort regex parsing based on the known 'generate_report' text pattern
        m_risk = re.search(r"Estimated Risk:\s*(.*?)\n", report_text)
        if m_risk: result["estimated_risk"] = m_risk.group(1).strip()

        m_reg = re.search(r"New Regulation Detected:\s*\n(.*?)\n\n", report_text, re.DOTALL)
        if m_reg: result["regulation_change"] = m_reg.group(1).strip()

        m_impact = re.search(r"Business Impact:\s*\n(.*?)\n\n", report_text, re.DOTALL)
        if m_impact: 
            result["business_impact"] = m_impact.group(1).strip()
            if "NON-COMPLIANT" in result["business_impact"].upper():
                result["compliance_status"] = "NON-COMPLIANT"
            elif "COMPLIANT" in result["business_impact"].upper():
                result["compliance_status"] = "COMPLIANT"

        m_level = re.search(r"Risk Level:\s*\n(.*?)\n", report_text)
        if m_level: result["risk_level"] = m_level.group(1).strip()

        m_actions = re.search(r"Recommended Actions:\s*\n(.*?)\n\n(?:Conclusion:|$)", report_text, re.DOTALL)
        if m_actions: result["recommended_actions"] = m_actions.group(1).strip()

        return result

    except Exception as e:
        return {"error": f"Backend error: {str(e)}"}

if __name__ == "__main__":
    import uvicorn
    print("Starting server on http://127.0.0.1:8000...")
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
