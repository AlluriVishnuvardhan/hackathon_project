import json
import os
import re
import sys
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

# --- Configuration ---
RBI_BASE_URL = "https://www.rbi.org.in"
RBI_INDEX_URL = f"{RBI_BASE_URL}/Scripts/BS_CircularIndexDisplay.aspx"
MAX_CIRCULARS = 5
TIMEOUT = 20

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": RBI_BASE_URL,
}

# Footer PDFs that appear globally on all pages and should be ignored
IGNORE_PDFS = ["utkarsh", "banner", "footer"]

def _is_valid_pdf(href: str) -> bool:
    """Helper to validate if a link is a valid circular PDF."""
    if not href:
        return False
    lower_href = href.lower()
    if not lower_href.endswith(".pdf"):
        return False
    if any(ignore_term in lower_href for ignore_term in IGNORE_PDFS):
        return False
    return True

def scrape_rbi_circulars(limit: int = MAX_CIRCULARS) -> list[dict]:
    try:
        response = requests.get(RBI_INDEX_URL, headers=HEADERS, timeout=TIMEOUT)
        response.raise_for_status()
    except requests.RequestException as e:
        print(f"Error fetching index page: {e}", file=sys.stderr)
        return []

    soup = BeautifulSoup(response.text, "html.parser")
    
    # 1. Precise selector for circular links on the index page
    circular_links = []
    
    # Look for anchors that have ?Id= and look like RBI references
    for a in soup.select("a[href*='?Id=']"):
        href = a.get("href")
        text = a.get_text(strip=True)
        
        # Validate that it looks like a circular ref e.g. "RBI/2026-2027/..."
        if not re.search(r"RBI/\d{4}[-–]\d{2,4}", text, re.IGNORECASE):
            continue
            
        detail_url = urljoin(RBI_INDEX_URL, href)
        
        # Avoid duplicates
        if detail_url not in circular_links:
            circular_links.append(detail_url)
            
        if len(circular_links) >= limit:
            break

    # 2. Extract details from each circular page using precise selectors
    results = []
    for detail_url in circular_links:
        try:
            res = requests.get(detail_url, headers=HEADERS, timeout=TIMEOUT)
            res.raise_for_status()
            detail_soup = BeautifulSoup(res.text, "html.parser")
        except requests.RequestException:
            continue
            
        # Precise selectors based on RBI's actual detail page structure
        # The main content is in div#pnlDetails
        panel = detail_soup.select_one("div#pnlDetails")
        if not panel:
            continue
            
        # The circular content is in a table with class tablebg
        tablebg = panel.select_one("table.tablebg")
        if not tablebg:
            continue
            
        title = None
        pdf_link = None
        
        # Row 1 specifically contains the PDF link inside td.tableheader
        # We look for the first valid PDF link in the table header
        for a in tablebg.select("td.tableheader a[href]"):
            href = a.get("href")
            if _is_valid_pdf(href):
                pdf_link = urljoin(detail_url, href)
                break
                
        # The title is usually in the second row's tableheader in bold
        title_b = tablebg.select_one("tr:nth-of-type(2) td.tableheader b")
        if title_b:
            title = title_b.get_text(strip=True)
        else:
            # Fallback for title: grab from img alt in row 1 if available
            img = tablebg.select_one("img[alt^='PDF - ']")
            if img:
                title = img.get("alt").replace("PDF - ", "").strip()
                
        # Clean text rule: Skip if no title could be determined or title is empty
        if not title:
            continue
            
        results.append({
            "title": title,
            "pdf_link": pdf_link,              # Can be None if the circular is HTML-only
            "detail_url": detail_url
        })

    return results

def download_pdfs(circulars: list[dict], output_dir: str = "pdfs"):
    """
    Downloads PDFs from the provided list of circulars.
    """
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        print(f"[INFO] Created directory: {output_dir}")

    total_downloaded = 0
    # Start numbering from 1
    for i, circ in enumerate(circulars, start=1):
        pdf_url = circ.get("pdf_link")
        # Ensure we actually have a PDF URL
        if not pdf_url:
            short_title = (circ.get('title') or 'Unknown Title')[:30]
            print(f"[WARN] No PDF link for circular {i} ('{short_title}...'), skipping.")
            continue

        file_name = f"circular_{i}.pdf"
        file_path = os.path.join(output_dir, file_name)

        try:
            print(f"[INFO] Downloading {file_name} from: {pdf_url}")
            # Stream the download
            response = requests.get(pdf_url, headers=HEADERS, timeout=TIMEOUT, stream=True)
            response.raise_for_status()

            # Save in binary mode
            with open(file_path, "wb") as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            
            print(f"[SUCCESS] Saved to {file_path}")
            total_downloaded += 1

        except requests.exceptions.RequestException as e:
            print(f"[ERROR] Failed to download {pdf_url} : {e}")
        except IOError as e:
            print(f"[ERROR] File system error while saving {file_path} : {e}")

    print(f"\n[INFO] Downloaded a total of {total_downloaded} PDFs.")
    return total_downloaded

def main():
    data = scrape_rbi_circulars(MAX_CIRCULARS)
    output = {
        "source": RBI_INDEX_URL,
        "total_extracted": len(data),
        "circulars": data
    }
    print(json.dumps(output, indent=2, ensure_ascii=False))

    print("\n--- Starting PDF Downloads ---")
    download_pdfs(data)

if __name__ == "__main__":
    main()
