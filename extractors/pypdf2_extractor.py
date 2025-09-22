"""PyPDF2 extractor - Basic text extraction."""

from pathlib import Path
from typing import Dict, Any
import PyPDF2
from .base_extractor import BaseExtractor


class PyPDF2Extractor(BaseExtractor):
    """PyPDF2-based PDF text extractor - simple and fast."""
    
    def __init__(self):
        super().__init__("PyPDF2")
    
    def extract(self, pdf_path: Path) -> Dict[str, Any]:
        """Extract text using PyPDF2."""
        self.validate_pdf(pdf_path)
        
        extracted_text = ""
        metadata = {
            "page_count": 0,
            "extraction_method": "PyPDF2 basic text extraction",
            "tables_found": 0,
            "images_found": 0,
            "errors": []
        }
        
        try:
            with open(pdf_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                metadata["page_count"] = len(pdf_reader.pages)
                
                # Extract text from each page
                for page_num, page in enumerate(pdf_reader.pages, 1):
                    try:
                        page_text = page.extract_text()
                        if page_text:
                            extracted_text += f"\n--- Page {page_num} ---\n"
                            extracted_text += page_text
                    except Exception as e:
                        error_msg = f"Error extracting page {page_num}: {str(e)}"
                        metadata["errors"].append(error_msg)
                        print(f"[WARNING] {error_msg}")
                
                # Check for basic document info
                if pdf_reader.metadata:
                    metadata["document_info"] = {
                        "title": pdf_reader.metadata.get('/Title', 'Unknown'),
                        "author": pdf_reader.metadata.get('/Author', 'Unknown'),
                        "subject": pdf_reader.metadata.get('/Subject', 'Unknown'),
                        "creator": pdf_reader.metadata.get('/Creator', 'Unknown')
                    }
        
        except Exception as e:
            metadata["errors"].append(f"Fatal error: {str(e)}")
            print(f"[ERROR] PyPDF2 extraction failed: {e}")
        
        return {
            "extracted_text": extracted_text.strip(),
            "metadata": metadata
        }