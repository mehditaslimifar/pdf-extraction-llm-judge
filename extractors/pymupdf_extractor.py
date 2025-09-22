"""PyMuPDF (Fitz) extractor - Layout-preserving extraction."""

from pathlib import Path
from typing import Dict, Any, List
import fitz  # PyMuPDF
from .base_extractor import BaseExtractor


class PyMuPDFExtractor(BaseExtractor):
    """PyMuPDF-based extractor with layout preservation and image extraction."""
    
    def __init__(self):
        super().__init__("PyMuPDF")
    
    def extract(self, pdf_path: Path) -> Dict[str, Any]:
        """Extract text with layout preservation using PyMuPDF."""
        self.validate_pdf(pdf_path)
        
        extracted_text = ""
        metadata = {
            "page_count": 0,
            "extraction_method": "PyMuPDF with layout preservation",
            "tables_found": 0,
            "images_found": 0,
            "errors": [],
            "toc": [],  # Table of contents
            "links": [],
            "annotations": []
        }
        
        try:
            doc = fitz.open(pdf_path)
            metadata["page_count"] = len(doc)
            
            # Extract table of contents
            toc = doc.get_toc()
            if toc:
                metadata["toc"] = [{"level": item[0], "title": item[1], "page": item[2]} for item in toc]
            
            # Extract metadata
            metadata["document_info"] = doc.metadata
            
            for page_num, page in enumerate(doc, 1):
                try:
                    # Extract text with layout preservation
                    text_page = page.get_textpage()
                    
                    # Method 1: Extract as blocks (preserves structure)
                    blocks = page.get_text("blocks")
                    page_text = f"\n--- Page {page_num} ---\n"
                    
                    for block in blocks:
                        # block = (x0, y0, x1, y1, "text", block_no, block_type)
                        if len(block) >= 5:
                            block_text = block[4]
                            if isinstance(block_text, str):
                                page_text += block_text
                    
                    extracted_text += page_text
                    
                    # Method 2: Also extract as dict for detailed structure
                    text_dict = page.get_text("dict")
                    
                    # Count images
                    image_list = page.get_images()
                    metadata["images_found"] += len(image_list)
                    
                    # Extract links
                    links = page.get_links()
                    for link in links:
                        if 'uri' in link:
                            metadata["links"].append({
                                "page": page_num,
                                "uri": link['uri'],
                                "rect": link.get('from', None)
                            })
                    
                    # Extract annotations
                    annots = page.annots()
                    for annot in annots:
                        annot_info = {
                            "page": page_num,
                            "type": annot.type[1],
                            "content": annot.info.get("content", "")
                        }
                        metadata["annotations"].append(annot_info)
                    
                    # Detect tables (basic heuristic)
                    tables = self._detect_tables(text_dict)
                    metadata["tables_found"] += len(tables)
                    
                    # Extract text with different methods for comparison
                    if page_num == 1:  # Sample different extraction methods on first page
                        metadata["extraction_samples"] = {
                            "text_simple": len(page.get_text()),
                            "text_blocks": len(page.get_text("blocks")),
                            "text_words": len(page.get_text("words")),
                            "text_html": len(page.get_text("html"))[:100] + "..." if len(page.get_text("html")) > 100 else len(page.get_text("html"))
                        }
                
                except Exception as e:
                    error_msg = f"Error processing page {page_num}: {str(e)}"
                    metadata["errors"].append(error_msg)
                    print(f"[WARNING] {error_msg}")
            
            doc.close()
        
        except Exception as e:
            metadata["errors"].append(f"Fatal error: {str(e)}")
            print(f"[ERROR] PyMuPDF extraction failed: {e}")
        
        return {
            "extracted_text": extracted_text.strip(),
            "metadata": metadata
        }
    
    def _detect_tables(self, text_dict: Dict) -> List[Dict]:
        """Basic heuristic to detect tables in the document."""
        tables = []
        
        # Simple heuristic: look for aligned text blocks that might form a table
        if 'blocks' in text_dict:
            for block in text_dict['blocks']:
                if 'lines' in block:
                    # Check if multiple lines have similar x-coordinates (columns)
                    x_positions = []
                    for line in block['lines']:
                        if 'spans' in line:
                            for span in line['spans']:
                                if 'bbox' in span:
                                    x_positions.append(span['bbox'][0])
                    
                    # If we have repeating x-positions, might be a table
                    if len(set(x_positions)) < len(x_positions) * 0.5:
                        tables.append({"detected": True, "confidence": "low"})
        
        return tables