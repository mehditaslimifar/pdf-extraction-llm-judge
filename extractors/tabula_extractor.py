"""Tabula-py based PDF extractor (Java-based table extraction)."""

import time
from pathlib import Path
from typing import Dict, Any
import tabula
import pandas as pd

class TabulaExtractor:
    """Extract text and tables from PDF using tabula-py."""

    def __init__(self):
        self.name = "Tabula (Java-based)"

    def extract(self, pdf_path: Path) -> Dict[str, Any]:
        """Extract text and tables from PDF."""
        extracted_text = []
        metadata = {
            "tables_found": 0,
            "pages_processed": 0,
            "errors": [],
            "table_details": [],
            "footnotes_detected": 0,
            "headers_detected": [],
            "formulas_detected": 0
        }

        try:
            # Extract tables from all pages
            tables = tabula.read_pdf(
                str(pdf_path),
                pages='all',
                multiple_tables=True,
                pandas_options={'header': None}
            )

            metadata["tables_found"] = len(tables)

            # Process each table
            for i, table in enumerate(tables):
                if isinstance(table, pd.DataFrame):
                    # Add table text to extracted content
                    table_text = f"\n[TABLE {i+1}]\n"
                    table_text += table.to_string()
                    extracted_text.append(table_text)

                    # Collect table statistics
                    metadata["table_details"].append({
                        "table_id": i+1,
                        "rows": len(table),
                        "columns": len(table.columns),
                        "cells": len(table) * len(table.columns),
                        "has_header": self._detect_header(table)
                    })

            # Also extract text using stream mode for non-table content
            text_data = tabula.read_pdf(
                str(pdf_path),
                pages='all',
                stream=True,
                output_format='json'
            )

            for page_data in text_data:
                if 'data' in page_data:
                    for row in page_data['data']:
                        row_text = ' '.join([cell.get('text', '') for cell in row if cell.get('text')])
                        if row_text.strip():
                            extracted_text.append(row_text)

                            # Detect special elements
                            if self._is_footnote(row_text):
                                metadata["footnotes_detected"] += 1
                            if self._is_header(row_text):
                                metadata["headers_detected"].append(row_text[:50])
                            if self._has_formula(row_text):
                                metadata["formulas_detected"] += 1

            # Get page count
            import PyPDF2
            with open(pdf_path, 'rb') as f:
                pdf_reader = PyPDF2.PdfReader(f)
                metadata["pages_processed"] = len(pdf_reader.pages)

        except Exception as e:
            metadata["errors"].append(f"Extraction error: {str(e)}")
            extracted_text.append(f"Error extracting with Tabula: {str(e)}")

        return {
            "extracted_text": '\n'.join(extracted_text),
            "metadata": metadata
        }

    def _detect_header(self, df: pd.DataFrame) -> bool:
        """Detect if dataframe has a header row."""
        if len(df) < 2:
            return False

        # Check if first row has different characteristics
        first_row = df.iloc[0]
        return all(isinstance(val, str) for val in first_row)

    def _is_footnote(self, text: str) -> bool:
        """Detect if text is likely a footnote."""
        footnote_patterns = ['^\\d+\\s', '^\\*\\s', '^†', '^‡', '^§']
        import re
        return any(re.match(pattern, text.strip()) for pattern in footnote_patterns)

    def _is_header(self, text: str) -> bool:
        """Detect if text is likely a header."""
        # Simple heuristic: short, potentially numbered, or all caps
        text = text.strip()
        if len(text) > 100:
            return False
        return (text.isupper() or
                text.startswith(tuple([f"{i}." for i in range(1, 10)])) or
                text.startswith(tuple([f"{i} " for i in range(1, 10)])))

    def _has_formula(self, text: str) -> bool:
        """Detect if text contains mathematical formulas."""
        formula_indicators = ['=', '∑', '∏', '∫', '√', 'α', 'β', 'γ', 'Δ', 'θ', 'λ', 'μ', 'σ', 'Ω']
        return any(indicator in text for indicator in formula_indicators)

    def extract_with_timing(self, pdf_path: Path) -> Dict[str, Any]:
        """Extract with timing information."""
        start_time = time.time()
        result = self.extract(pdf_path)
        result["extraction_time"] = time.time() - start_time
        return result