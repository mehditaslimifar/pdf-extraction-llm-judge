"""Camelot-based PDF extractor (Advanced table extraction)."""

import time
from pathlib import Path
from typing import Dict, Any
import warnings
warnings.filterwarnings("ignore")

try:
    import camelot
    CAMELOT_AVAILABLE = True
except ImportError:
    CAMELOT_AVAILABLE = False
    print("[WARNING] Camelot not available. Install with: pip install camelot-py[cv]")

class CamelotExtractor:
    """Extract tables and text from PDF using Camelot."""

    def __init__(self):
        self.name = "Camelot (Advanced Tables)"
        if not CAMELOT_AVAILABLE:
            raise ImportError("Camelot library not available")

    def extract(self, pdf_path: Path) -> Dict[str, Any]:
        """Extract text and tables from PDF using Camelot."""
        extracted_text = []
        metadata = {
            "tables_found": 0,
            "pages_processed": 0,
            "errors": [],
            "table_details": [],
            "footnotes_detected": 0,
            "headers_detected": [],
            "formulas_detected": 0,
            "extraction_methods": []
        }

        try:
            # Try lattice method first (for bordered tables)
            try:
                tables_lattice = camelot.read_pdf(
                    str(pdf_path),
                    pages='all',
                    flavor='lattice',
                    suppress_stdout=True
                )
                if tables_lattice.n > 0:
                    metadata["extraction_methods"].append("lattice")
                    self._process_tables(tables_lattice, extracted_text, metadata, "LATTICE")
            except Exception as e:
                metadata["errors"].append(f"Lattice extraction error: {str(e)}")

            # Try stream method (for borderless tables)
            try:
                tables_stream = camelot.read_pdf(
                    str(pdf_path),
                    pages='all',
                    flavor='stream',
                    suppress_stdout=True
                )
                if tables_stream.n > 0:
                    metadata["extraction_methods"].append("stream")
                    self._process_tables(tables_stream, extracted_text, metadata, "STREAM")
            except Exception as e:
                metadata["errors"].append(f"Stream extraction error: {str(e)}")

            # Also extract regular text using PyPDF2
            import PyPDF2
            with open(pdf_path, 'rb') as f:
                pdf_reader = PyPDF2.PdfReader(f)
                metadata["pages_processed"] = len(pdf_reader.pages)

                for page_num, page in enumerate(pdf_reader.pages, 1):
                    page_text = page.extract_text()
                    if page_text:
                        extracted_text.append(f"\n--- Page {page_num} ---\n{page_text}")

                        # Analyze page content
                        self._analyze_content(page_text, metadata)

        except Exception as e:
            metadata["errors"].append(f"General extraction error: {str(e)}")

        return {
            "extracted_text": '\n'.join(extracted_text),
            "metadata": metadata
        }

    def _process_tables(self, tables, extracted_text, metadata, method_type):
        """Process extracted tables."""
        for i, table in enumerate(tables):
            # Get table as dataframe
            df = table.df

            # Add to extracted text
            extracted_text.append(f"\n[TABLE {metadata['tables_found'] + i + 1} - {method_type}]")
            extracted_text.append(df.to_string())

            # Collect detailed statistics
            metadata["table_details"].append({
                "table_id": metadata["tables_found"] + i + 1,
                "method": method_type,
                "rows": len(df),
                "columns": len(df.columns),
                "cells": len(df) * len(df.columns),
                "accuracy": table.accuracy if hasattr(table, 'accuracy') else None,
                "whitespace": table.whitespace if hasattr(table, 'whitespace') else None,
                "page": table.page if hasattr(table, 'page') else None
            })

        metadata["tables_found"] += len(tables)

    def _analyze_content(self, text, metadata):
        """Analyze text content for special elements."""
        lines = text.split('\n')
        for line in lines:
            line = line.strip()
            if not line:
                continue

            # Detect footnotes
            if self._is_footnote(line):
                metadata["footnotes_detected"] += 1

            # Detect headers
            if self._is_header(line) and len(metadata["headers_detected"]) < 20:
                metadata["headers_detected"].append(line[:100])

            # Detect formulas
            if self._has_formula(line):
                metadata["formulas_detected"] += 1

    def _is_footnote(self, text: str) -> bool:
        """Detect if text is likely a footnote."""
        import re
        footnote_patterns = [
            r'^[\d]+\s',  # Numbered footnote
            r'^\*+\s',    # Asterisk footnote
            r'^†',        # Dagger
            r'^‡',        # Double dagger
            r'^§',        # Section sign
            r'^\[\d+\]'   # Bracketed number
        ]
        return any(re.match(pattern, text.strip()) for pattern in footnote_patterns)

    def _is_header(self, text: str) -> bool:
        """Detect if text is likely a header."""
        text = text.strip()
        if len(text) > 150 or len(text) < 3:
            return False

        # Check for common header patterns
        import re
        header_patterns = [
            r'^\d+\.?\s+[A-Z]',  # Numbered sections
            r'^[A-Z][A-Z\s]+$',   # All caps
            r'^(Abstract|Introduction|Conclusion|References|Acknowledgment)',
            r'^(Section|Chapter|Part)\s+\d+',
            r'^Figure\s+\d+',
            r'^Table\s+\d+'
        ]
        return any(re.match(pattern, text, re.IGNORECASE) for pattern in header_patterns)

    def _has_formula(self, text: str) -> bool:
        """Detect if text contains mathematical formulas."""
        formula_indicators = [
            '=', '≈', '≠', '≤', '≥', '<', '>',
            '∑', '∏', '∫', '∂', '√', '∞',
            'α', 'β', 'γ', 'δ', 'ε', 'θ', 'λ', 'μ', 'π', 'σ', 'φ', 'ω', 'Ω',
            'sin', 'cos', 'tan', 'log', 'exp',
            '×', '÷', '±', '∓'
        ]
        return any(indicator in text for indicator in formula_indicators)

    def extract_with_timing(self, pdf_path: Path) -> Dict[str, Any]:
        """Extract with timing information."""
        start_time = time.time()
        result = self.extract(pdf_path)
        result["extraction_time"] = time.time() - start_time
        return result