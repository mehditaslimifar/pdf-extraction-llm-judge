"""Unstructured.io PDF extractor - Modern element-based extraction."""

import time
from pathlib import Path
from typing import Dict, Any

try:
    from unstructured.partition.pdf import partition_pdf
    from unstructured.staging.base import elements_to_json
    UNSTRUCTURED_AVAILABLE = True
except ImportError:
    UNSTRUCTURED_AVAILABLE = False
    print("[WARNING] Unstructured library not available. Install with: pip install unstructured[pdf]")

from .base_extractor import BaseExtractor


class UnstructuredExtractor(BaseExtractor):
    """Extract text from PDF using Unstructured library with element detection."""

    def __init__(self):
        if not UNSTRUCTURED_AVAILABLE:
            raise ImportError("Unstructured library is not available")
        super().__init__()

    def extract(self, pdf_path: Path) -> Dict[str, Any]:
        """Extract text and elements from PDF using Unstructured."""
        metadata = {
            "tables_found": 0,
            "images_found": 0,
            "pages_processed": 0,
            "errors": [],
            "element_types": {},
            "headers_detected": [],
            "footnotes_detected": 0,
            "formulas_detected": 0,
            "lists_detected": 0
        }

        try:
            # Extract elements from PDF
            elements = partition_pdf(
                filename=str(pdf_path),
                strategy="hi_res",  # Use high-resolution extraction
                infer_table_structure=True,  # Detect tables
                extract_images_in_pdf=False,  # Skip image extraction for speed
                include_page_breaks=True,
                languages=["eng"]
            )

            # Process elements
            extracted_text = []
            current_page = 1

            for element in elements:
                # Track element types
                element_type = element.category if hasattr(element, 'category') else 'unknown'
                metadata["element_types"][element_type] = metadata["element_types"].get(element_type, 0) + 1

                # Extract text
                text = str(element)
                extracted_text.append(text)

                # Track special elements
                if element_type == "Table":
                    metadata["tables_found"] += 1
                elif element_type == "Image":
                    metadata["images_found"] += 1
                elif element_type in ["Header", "Title"]:
                    if len(metadata["headers_detected"]) < 20:
                        metadata["headers_detected"].append(text[:100])
                elif element_type == "Footer":
                    metadata["footnotes_detected"] += 1
                elif element_type == "ListItem":
                    metadata["lists_detected"] += 1
                elif element_type == "Formula":
                    metadata["formulas_detected"] += 1

                # Track page breaks
                if element_type == "PageBreak":
                    current_page += 1

            metadata["pages_processed"] = current_page

            # Join all text
            full_text = "\n".join(extracted_text)

            # Additional text analysis
            import re

            # Count formulas by looking for mathematical symbols
            formula_indicators = ['∑', '∏', '∫', '√', '±', '×', '÷', '≈', '≠', '≤', '≥',
                                 'α', 'β', 'γ', 'δ', 'ε', 'θ', 'λ', 'μ', 'π', 'σ', 'φ', 'ω']
            for indicator in formula_indicators:
                metadata["formulas_detected"] += full_text.count(indicator)

            # Detect footnotes by pattern
            footnote_patterns = [r'\[\d+\]', r'\(\d+\)', r'†', r'‡', r'§']
            for pattern in footnote_patterns:
                metadata["footnotes_detected"] += len(re.findall(pattern, full_text))

        except Exception as e:
            metadata["errors"].append(f"Extraction error: {str(e)}")
            full_text = ""

        return {
            "extracted_text": full_text,
            "metadata": metadata
        }

    def extract_with_timing(self, pdf_path: Path) -> Dict[str, Any]:
        """Extract with timing information."""
        start_time = time.time()
        result = self.extract(pdf_path)
        result["extraction_time"] = time.time() - start_time
        return result