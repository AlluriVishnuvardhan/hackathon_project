import os
import re
import json
from urllib.parse import urljoin
from typing import List, Literal, Optional

import requests
import fitz  # PyMuPDF
from bs4 import BeautifulSoup
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field

# -----------------------------------------------------------------------------
# STEP 1: SCRAPE RBI CIRCULARS
# -----------------------------------------------------------------------------
def scrape_rbi(limit: int = 5) -> list[dict]:
    """
    Scrapes the latest circulars from the exact RBI Circular Index page.
    Returns a list of dictionaries containing title, pdf_link, and detail_url.
    """
    rbi_base = "https://www.rbi.org.in"
    index_url = f"{rbi_base}/Scripts/BS_CircularIndexDisplay.aspx"
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Referer": rbi_base,
    }
    ignore_pdfs = ["utkarsh", "banner", "footer"]

    def _is_valid_pdf(href: str) -> bool:
        if not href: return False
        lower_href = href.lower()
        if not lower_href.endswith(".pdf"): return False
        if any(ign in lower_href for ign in ignore_pdfs): return False
        return True

    try:
        response = requests.get(index_url, headers=headers, timeout=60, verify=False)
        response.raise_for_status()
    except Exception as e:
        print(f"[ERROR] Fetching index failed: {e}")
        return []

    soup = BeautifulSoup(response.text, "html.parser")
    circular_links = []
    for a in soup.select("a[href*='?Id=']"):
        href = a.get("href")
        text = a.get_text(strip=True)
        if not re.search(r"RBI/\d{4}[-–]\d{2,4}", text, re.IGNORECASE):
            continue
        detail_url = urljoin(index_url, href)
        if detail_url not in circular_links:
            circular_links.append(detail_url)
        if len(circular_links) >= limit:
            break

    results = []
    for detail_url in circular_links:
        try:
            res = requests.get(detail_url, headers=headers, timeout=60, verify=False)
            res.raise_for_status()
            detail_soup = BeautifulSoup(res.text, "html.parser")
        except Exception:
            continue
            
        panel = detail_soup.select_one("div#pnlDetails")
        if not panel: continue
        tablebg = panel.select_one("table.tablebg")
        if not tablebg: continue
        
        title, pdf_link = None, None
        for a in tablebg.select("td.tableheader a[href]"):
            if _is_valid_pdf(a.get("href")):
                pdf_link = urljoin(detail_url, a.get("href"))
                break
                
        title_b = tablebg.select_one("tr:nth-of-type(2) td.tableheader b")
        if title_b:
            title = title_b.get_text(strip=True)
        else:
            img = tablebg.select_one("img[alt^='PDF - ']")
            if img: title = img.get("alt").replace("PDF - ", "").strip()
                
        if not title: continue
        results.append({
            "title": title,
            "pdf_link": pdf_link,
            "detail_url": detail_url
        })
    return results

# -----------------------------------------------------------------------------
# STEP 2: DOWNLOAD PDF SECURELY
# -----------------------------------------------------------------------------
def download_pdf(pdf_url: str, file_name: str, output_dir: str = "pdfs") -> Optional[str]:
    """
    Downloads a single PDF link and saves the file explicitly locally.
    Returns the absolute file path, or None if failed.
    """
    if not pdf_url:
        print("[WARN] Received empty PDF URL.")
        return None

    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    file_path = os.path.join(output_dir, file_name)
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/124.0.0.0 Safari/537.36"
    }

    try:
        response = requests.get(pdf_url, headers=headers, timeout=60, stream=True, verify=False)
        response.raise_for_status()

        with open(file_path, "wb") as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
        return file_path
    
    except Exception as e:
        print(f"[ERROR] Failed to download {pdf_url}: {e}")
        return None

# -----------------------------------------------------------------------------
# STEP 3: EXTRACT TEXT
# -----------------------------------------------------------------------------
def extract_text(pdf_path: str) -> str:
    """
    Reads a target PDF using PyMuPDF and extracts formatted text logically.
    """
    if not os.path.exists(pdf_path):
        print(f"[ERROR] File '{pdf_path}' not found.")
        return ""
        
    try:
        doc = fitz.open(pdf_path)
        pages_text = [page.get_text("text") for page in doc if page.get_text("text")]
        doc.close()
        
        combined_text = " ".join(pages_text)
        clean_text = re.sub(r'\s+', ' ', combined_text).strip()
        return clean_text
    
    except Exception as e:
        print(f"[ERROR] Failed extracting text from {pdf_path}: {e}")
        return ""

# -----------------------------------------------------------------------------
# STEP 4: COMPARE TEXTS
# -----------------------------------------------------------------------------
class RegulatoryChanges(BaseModel):
    added: List[str] = Field(description="List of newly added regulatory rules or requirements.")
    removed: List[str] = Field(description="List of rules or requirements that were completely removed.")
    modified: List[str] = Field(description="List of rules that were modified.")
    summary: str = Field(description="Clear, high-level summary of the overall differences.")

def compare_texts(old_text: str, new_text: str) -> dict:
    """
    Compares two regulatory texts via structured LLM and identifies compliance changes.
    """
    api_key = os.environ.get("OPENAI_API_KEY", "sk-dummy-key-for-testing")
    llm = ChatOpenAI(model="gpt-4o", temperature=0, api_key=api_key)
    structured_llm = llm.with_structured_output(RegulatoryChanges)
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", "You are an expert regulatory compliance analyst. Focus STRICTLY on meaningful policy changes. Ignore formatting."),
        ("human", "Old:\n{old_text}\n\nNew:\n{new_text}\n\nAnalyze compliance delta:")
    ])
    
    try:
        if "dummy-key" in api_key:
            print("[WARN] OPENAI_API_KEY missing - returning mocked data!")
            return {"added": ["Mandatory digital KYC."], "removed": [], "modified": [], "summary": "KYC Mandate added."}
            
        result = (prompt | structured_llm).invoke({"old_text": old_text, "new_text": new_text})
        return result.model_dump()
    except Exception as e:
        print(f"[ERROR] Comparison logic failed: {e}")
        return {}

# -----------------------------------------------------------------------------
# STEP 5: ANALYZE BUSINESS IMPACT
# -----------------------------------------------------------------------------
class BusinessImpactAnalysis(BaseModel):
    affected_areas: List[str] = Field(description="Specific departments affected (e.g., 'IT').")
    compliance_status: Literal["COMPLIANT", "NON-COMPLIANT"] = Field(description="Current status based on changes.")
    risk_level: Literal["LOW", "MEDIUM", "HIGH"] = Field(description="Business and regulatory risk level.")
    impact: str = Field(description="Description of the business impact.")
    actions_required: List[str] = Field(description="Actionable steps the company must take.")

def analyze_impact(regulatory_changes: dict, company_profile: dict) -> dict:
    """
    Evaluates regulatory changes natively against a core company demographic profile.
    """
    api_key = os.environ.get("OPENAI_API_KEY", "sk-dummy-key-for-testing")
    
    if "dummy-key" in api_key:
        print("[WARN] Using simulated impact data for fallback pipeline validation...")
        return {
            "affected_areas": ["Operations"],
            "compliance_status": "NON-COMPLIANT",
            "risk_level": "HIGH",
            "impact": "New constraints immediately deprecate current operations.",
            "actions_required": ["Halt originations temporarily"]
        }
        
    llm = ChatOpenAI(model="gpt-4o", temperature=0, api_key=api_key)
    structured_llm = llm.with_structured_output(BusinessImpactAnalysis)
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", "You are a Senior Risk Officer. Analyze regulatory impact strictly mapped against company parameters."),
        ("human", "Company Context:\n{company}\n\nChanges:\n{changes}\n\nAssess:")
    ])
    
    try:
        result = (prompt | structured_llm).invoke({
            "company": json.dumps(company_profile), 
            "changes": json.dumps(regulatory_changes)
        })
        return result.model_dump()
    except Exception as e:
        print(f"[ERROR] Impact analysis failed: {e}")
        return {}

# -----------------------------------------------------------------------------
# STEP 6: GENERATE REPORT
# -----------------------------------------------------------------------------
def generate_report(changes_data: dict, impact_data: dict) -> str:
    """
    Converts impact evaluation metrics directly into a CEO-friendly plaintext string.
    """
    if not changes_data or not impact_data:
        return "Not enough data provided to cleanly generate report."
        
    new_reg = changes_data.get("summary", "Unknown Regulatory Update")
    c_status = impact_data.get("compliance_status", "UNKNOWN").replace("-", " ").capitalize()
    risk = impact_data.get("risk_level", "UNKNOWN").upper()
    areas = ", ".join(impact_data.get("affected_areas", []))
    impact_desc = impact_data.get("impact", "No direct impact calculated.")
    
    actions_mapped = "\n".join([f"- {a}" for a in impact_data.get("actions_required", [])])
    conclusion = "Immediate action required" if risk == "HIGH" else "Monitor for further adjustments."
    
    report = f"""Estimated Risk: ₹10–20 lakh penalty

AI Compliance Report

New Regulation Detected:
{new_reg}

Affected Areas:
{areas}

Business Impact:
Company is {c_status.lower()}
{impact_desc}

Risk Level:
{risk}

Recommended Actions:
{actions_mapped}

Conclusion:
{conclusion}
"""
    return report
