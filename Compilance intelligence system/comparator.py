import json
import os
from typing import List

from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field

class RegulatoryChanges(BaseModel):
    """Schema representing structured regulatory changes."""
    added: List[str] = Field(description="List of newly added regulatory rules or requirements.")
    removed: List[str] = Field(description="List of rules or requirements that were completely removed.")
    modified: List[str] = Field(description="List of rules that were modified, detailing how the requirement changed.")
    summary: str = Field(description="A clear, high-level summary of the overall differences and impact.")

def detect_regulatory_changes(old_text: str, new_text: str) -> dict:
    """
    Compares two regulation texts and extracts meaningful changes 
    (added, removed, modified, summary) strictly ignoring formatting differences.
    """
    # Ensure your OPENAI_API_KEY is set in your environment variables.
    # We use temperature=0 for maximum determinism and factual accuracy in compliance.
    api_key = os.environ.get("OPENAI_API_KEY", "sk-dummy-key-for-testing")
    llm = ChatOpenAI(model="gpt-4o", temperature=0, api_key=api_key)
    
    # Force the LLM to return output matching exactly our Pydantic schema
    structured_llm = llm.with_structured_output(RegulatoryChanges)
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", (
            "You are an expert regulatory compliance analyst. "
            "Compare the 'Old Regulation' with the 'New Regulation'. "
            "Focus STRICTLY on meaningful policy, threshold, and operational changes. "
            "Ignore stylistic rewording, formatting differences, or typo corrections."
        )),
        ("human", (
            "Old Regulation:\n{old_text}\n\n"
            "New Regulation:\n{new_text}\n\n"
            "Extract the exact compliance changes."
        ))
    ])
    
    # Construct and invoke the LCEL chain
    chain = prompt | structured_llm
    result: RegulatoryChanges = chain.invoke({
        "old_text": old_text,
        "new_text": new_text
    })
    
    # Return cleanly as a dictionary
    return result.model_dump()

if __name__ == "__main__":
    # Example validation harness
    sample_old = "Authorized dealers must process foreign remittances within 3 business days. Daily limit is capped at $50,000."
    sample_new = "Authorized dealers must process foreign remittances within 1 business day. Daily limit is capped at $50,000. All transactions require mandatory digital KYC."
    
    result = None
    try:
        print("[INFO] Comparing regulatory texts...")
        result = detect_regulatory_changes(sample_old, sample_new)
    except Exception as e:
        print(f"[ERROR] Extraction failed: {e}")

    # Output stored in 'result'
    if result:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print(result)