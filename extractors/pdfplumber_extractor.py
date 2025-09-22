"""PDFPlumber extractor - Advanced extraction with table support."""

from pathlib import Path
from typing import Dict, Any, List
import pdfplumber
from .base_extractor import BaseExtractor


class PDFPlumberExtractor(BaseExtractor):
    """PDFPlumber-based extractor with table detection and extraction."""
    
    def __init__(self):
        super().__init__("PDFPlumber")
    
    def extract(self, pdf_path: Path) -> Dict[str, Any]:
        """Extract text and tables using PDFPlumber."""
        self.validate_pdf(pdf_path)
        
        extracted_text = ""
        all_tables = []
        metadata = {
            "page_count": 0,
            "extraction_method": "PDFPlumber with table extraction",
            "tables_found": 0,
            "images_found": 0,
            "errors": [],
            "table_data": []
        }
        
        try:
            with pdfplumber.open(pdf_path) as pdf:
                metadata["page_count"] = len(pdf.pages)
                
                for page_num, page in enumerate(pdf.pages, 1):
                    try:
                        # Extract main text
                        page_text = page.extract_text()
                        if page_text:
                            extracted_text += f"\n--- Page {page_num} ---\n"
                            extracted_text += page_text
                        
                        # Extract tables
                        tables = page.extract_tables()
                        if tables:
                            for table_idx, table in enumerate(tables):
                                if table and len(table) > 0:
                                    all_tables.append({
                                        "page": page_num,
                                        "table_index": table_idx,
                                        "rows": len(table),
                                        "columns": len(table[0]) if table[0] else 0,
                                        "data": table
                                    })
                                    
                                    # Add table as formatted text
                                    extracted_text += f"\n\n[TABLE on Page {page_num}]\n"
                                    extracted_text += self._format_table(table)
                        
                        # Extract words with bounding boxes (useful for layout)
                        words = page.extract_words()
                        if page_num == 1 and words:  # Sample from first page
                            metadata["sample_layout_info"] = {
                                "word_count": len(words),
                                "avg_font_size": self._calculate_avg_font_size(words)
                            }
                        
                        # Check for images (PDFPlumber can detect but not extract)
                        if hasattr(page, 'images') and page.images:
                            metadata["images_found"] += len(page.images)
                    
                    except Exception as e:
                        error_msg = f"Error processing page {page_num}: {str(e)}"
                        metadata["errors"].append(error_msg)
                        print(f"[WARNING] {error_msg}")
                
                metadata["tables_found"] = len(all_tables)
                metadata["table_data"] = all_tables
                
                # Extract document metadata
                if hasattr(pdf, 'metadata') and pdf.metadata:
                    metadata["document_info"] = {
                        "title": pdf.metadata.get('Title', 'Unknown'),
                        "author": pdf.metadata.get('Author', 'Unknown'),
                        "subject": pdf.metadata.get('Subject', 'Unknown'),
                        "creator": pdf.metadata.get('Creator', 'Unknown')
                    }
        
        except Exception as e:
            metadata["errors"].append(f"Fatal error: {str(e)}")
            print(f"[ERROR] PDFPlumber extraction failed: {e}")
        
        return {
            "extracted_text": extracted_text.strip(),
            "metadata": metadata
        }
    
    def _format_table(self, table: List[List]) -> str:
        """Format table data as text."""
        if not table:
            return ""
        
        formatted = ""
        for row in table:
            if row:
                formatted += " | ".join(str(cell) if cell else "" for cell in row)
                formatted += "\n"
        return formatted
    
    def _calculate_avg_font_size(self, words: List[Dict]) -> float:
        """Calculate average font size from word data."""
        if not words:
            return 0
        
        heights = []
        for word in words[:100]:  # Sample first 100 words
            if 'height' in word:
                heights.append(word['height'])
        
        return sum(heights) / len(heights) if heights else 0