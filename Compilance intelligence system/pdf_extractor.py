import os
import json
import re
import fitz  # PyMuPDF

def extract_text_from_pdfs(pdf_dir: str = "pdfs") -> list[dict]:
    """
    Reads all PDF files from the given directory, extracts text using PyMuPDF, 
    cleans the formatting, and returns a structured list of dictionaries.
    """
    if not os.path.exists(pdf_dir):
        print(f"[ERROR] Directory '{pdf_dir}' not found.")
        return []

    results = []
    
    # Read and sort only PDF files
    pdf_files = sorted([f for f in os.listdir(pdf_dir) if f.lower().endswith(".pdf")])
    
    if not pdf_files:
        print(f"[WARN] No PDF files found in '{pdf_dir}'.")
        return []

    for file_name in pdf_files:
        file_path = os.path.join(pdf_dir, file_name)
        
        try:
            doc = fitz.open(file_path)
            pages_text = []
            
            # Extract raw text from each page
            for page in doc:
                text = page.get_text("text")
                if text:
                    pages_text.append(text)
            
            doc.close()
            
            # Join all pages with a space
            combined_text = " ".join(pages_text)
            
            # Clean text: replace multiple whitespaces/newlines with a single space
            clean_text = re.sub(r'\s+', ' ', combined_text).strip()
            
            results.append({
                "file_name": file_name,
                "text": clean_text
            })
            
            print(f"[INFO] Successfully processed {file_name} ({len(clean_text)} characters)")
            
        except Exception as e:
            print(f"[ERROR] Failed extracting text from {file_name}: {e}")
            
    return results

if __name__ == "__main__":
    print(f"--- Starting PyMuPDF Extraction ---")
    data = extract_text_from_pdfs()
    
    # Print the structured JSON format as requested
    print("\n" + json.dumps(data, indent=2, ensure_ascii=False))

    print(extracted_data[0]["text"][:500])
