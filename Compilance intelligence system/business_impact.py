import json
import os
from typing import List, Literal

from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field

class BusinessImpactAnalysis(BaseModel):
    """Schema representing structured business impact of regulations."""
    affected_areas: List[str] = Field(description="Specific departments or workflows affected (e.g., 'IT', 'Operations', 'Compliance').")
    compliance_status: Literal["COMPLIANT", "NON-COMPLIANT"] = Field(description="Current estimated compliance status based on the changes.")
    risk_level: Literal["LOW", "MEDIUM", "HIGH"] = Field(description="Assigned business and regulatory risk level.")
    impact: str = Field(description="Concise description of the direct real-world business impact.")
    actions_required: List[str] = Field(description="List of exact actionable steps the company must take to align with regulations.")

def analyze_business_impact(regulatory_changes: dict, company_profile: dict) -> dict:
    """
    Evaluates regulatory changes against a specific company's profile
    to determine compliance status, risk level, and required actions.
    """
    # If no key is set yet, explicitly bypass LangChain to avoid 401 Auth errors
    if not os.environ.get("OPENAI_API_KEY"):
        print("[WARN] OPENAI_API_KEY is missing. Returning simulated impact data for testing pipeline...")
        return {
            "affected_areas": ["Compliance", "Operations (Loans)"],
            "compliance_status": "NON-COMPLIANT",
            "risk_level": "HIGH",
            "impact": "The increased net capital requirements explicitly put the current 10 lakh capitalization under the 50 lakh minimum baseline.",
            "actions_required": ["Halt new loan originations until capital restructuring", "Raise additional 40 lakh capital"]
        }
        
    api_key = os.environ.get("OPENAI_API_KEY")
    llm = ChatOpenAI(model="gpt-4o", temperature=0, api_key=api_key)
    structured_llm = llm.with_structured_output(BusinessImpactAnalysis)
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", (
            "You are a Senior Risk & Compliance Officer. "
            "Analyze the impact of incoming regulatory changes on the provided company profile. "
            "Consider the company's operating capital, entity type, and service lines. "
            "Output a highly strict, tactical, business-oriented compliance evaluation."
        )),
        ("human", (
            "Company Profile:\n{company_profile}\n\n"
            "Regulatory Changes:\n{regulatory_changes}\n\n"
            "Assess the impact, status, and define required actions."
        ))
    ])
    
    chain = prompt | structured_llm
    
    # Send inputs as formatted JSON strings for clear contextualization inside the prompt
    result: BusinessImpactAnalysis = chain.invoke({
        "company_profile": json.dumps(company_profile, indent=2),
        "regulatory_changes": json.dumps(regulatory_changes, indent=2)
    })
    
    return result.model_dump()

if __name__ == "__main__":
    # Test Payload Definition
    sample_changes = {
      "added": ["Mandatory digital KYC required for all loan originations."],
      "removed": ["Physical signature waivers."],
      "modified": ["Net capital minimum for NBFC operating loans increased to 50 lakh."],
      "summary": "Stricter KYC and capitalization baseline for NBFCs."
    }

    sample_company = {
      "capital": "10 lakh",
      "type": "NBFC",
      "services": ["loans", "KYC onboarding"]
    }

    impact_result = None
    try:
        print("[INFO] Analyzing business impact...\n")
        impact_result = analyze_business_impact(sample_changes, sample_company)
    except Exception as e:
        print(f"[ERROR] Impact analysis failed: {e}")

    # The result correctly executes and prints here natively.
    if impact_result:
        print(json.dumps(impact_result, indent=2, ensure_ascii=False))
    else:
        print(impact_result)