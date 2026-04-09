import tools

def run_agent(company_profile: dict = None) -> str:
    """
    Orchestrates the complete autonomous compliance pipeline execution seamlessly.
    Returns the final CEO-readable report string.
    """
    if not company_profile:
        # Default fallback target profile
        company_profile = {
          "capital": "10 lakh",
          "type": "NBFC",
          "services": ["loans", "KYC onboarding"]
        }

    print("[1/6] Scraping latest RBI circulars...")
    # Fetching minimum sufficient to achieve a cross-comparison 
    circulars = tools.scrape_rbi(limit=2)
    if len(circulars) < 2:
        return "Error: Not enough circulars available to perform a differential comparison."

    # Assumes chronological descending indexing, index 0 is 'New', index 1 is 'Old'
    new_circ = circulars[0]
    old_circ = circulars[1]

    print("[2/6] Downloading PDFs...")
    new_pdf_path = tools.download_pdf(new_circ.get("pdf_link"), "new_reg.pdf")
    old_pdf_path = tools.download_pdf(old_circ.get("pdf_link"), "old_reg.pdf")

    if not new_pdf_path or not old_pdf_path:
        return f"Error: Documents failed to download correctly.\nNew Path: {new_pdf_path}\nOld Path: {old_pdf_path}"

    print("[3/6] Extracting OCR Document texts...")
    new_text = tools.extract_text(new_pdf_path)
    old_text = tools.extract_text(old_pdf_path)

    print("[4/6] AI Comparing Policy Deltas...")
    changes = tools.compare_texts(old_text=old_text, new_text=new_text)

    print("[5/6] Computing Real-World Business Impact...")
    impact = tools.analyze_impact(regulatory_changes=changes, company_profile=company_profile)

    print("[6/6] Generating Final Report Dashboard...")
    report = tools.generate_report(changes_data=changes, impact_data=impact)

    return report

if __name__ == "__main__":
    print("🚀 Initializing Autonomous Compliance Engine...\n")
    final_report = run_agent()
    
    print("\n============ FINAL GENERATED REPORT ============\n")
    print(final_report)
