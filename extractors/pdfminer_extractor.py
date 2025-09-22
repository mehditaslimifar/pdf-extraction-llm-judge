"""PDFMiner-based extractor with advanced text analysis."""

import time
from pathlib import Path
from typing import Dict, Any, List
import re

from pdfminer.high_level import extract_text_to_fp, extract_pages
from pdfminer.layout import LAParams, LTTextBox, LTTextLine, LTFigure, LTChar, LTTextContainer
from pdfminer.pdfpage import PDFPage
from pdfminer.pdfinterp import PDFPageInterpreter, PDFResourceManager
from pdfminer.converter import PDFPageAggregator
from io import StringIO

class PDFMinerExtractor:
    """Advanced PDF extraction using PDFMiner with layout analysis."""

    def __init__(self):
        self.name = "PDFMiner (Layout Analysis)"

    def extract(self, pdf_path: Path) -> Dict[str, Any]:
        """Extract text with detailed layout and structure analysis."""
        extracted_text = []
        metadata = {
            "pages_processed": 0,
            "tables_found": 0,
            "figures_found": 0,
            "text_blocks": 0,
            "errors": [],
            "footnotes_detected": 0,
            "headers_detected": [],
            "formulas_detected": 0,
            "font_statistics": {},
            "layout_elements": {
                "columns_detected": 0,
                "paragraphs": 0,
                "lists_detected": 0
            }
        }

        try:
            # Extract with layout analysis
            output_string = StringIO()
            with open(pdf_path, 'rb') as f:
                # Configure layout analysis parameters
                laparams = LAParams(
                    line_overlap=0.5,
                    char_margin=2.0,
                    word_margin=0.1,
                    boxes_flow=0.5,
                    detect_vertical=True,
                    all_texts=True
                )

                # Extract text with layout
                extract_text_to_fp(f, output_string, laparams=laparams)
                full_text = output_string.getvalue()
                extracted_text.append(full_text)

            # Detailed layout analysis
            with open(pdf_path, 'rb') as f:
                pages = list(extract_pages(f, laparams=laparams))
                metadata["pages_processed"] = len(pages)

                for page_num, page in enumerate(pages, 1):
                    # Analyze page layout
                    self._analyze_page_layout(page, metadata, page_num)

            # Analyze the extracted text
            self._analyze_text_content(full_text, metadata)

        except Exception as e:
            metadata["errors"].append(f"Extraction error: {str(e)}")

        return {
            "extracted_text": '\n'.join(extracted_text),
            "metadata": metadata
        }

    def _analyze_page_layout(self, page_layout, metadata, page_num):
        """Analyze page layout elements."""
        text_blocks = []
        fonts_used = {}

        def analyze_element(element, depth=0):
            """Recursively analyze layout elements."""
            if isinstance(element, LTTextBox):
                metadata["text_blocks"] += 1
                text_blocks.append(element.get_text())

                # Check if it's a multi-column layout
                if hasattr(element, 'x0') and hasattr(element, 'x1'):
                    width = element.x1 - element.x0
                    if width < page_layout.width * 0.45:  # Less than 45% of page width
                        metadata["layout_elements"]["columns_detected"] = max(
                            metadata["layout_elements"]["columns_detected"], 2
                        )

            elif isinstance(element, LTFigure):
                metadata["figures_found"] += 1

            elif isinstance(element, LTChar):
                # Track font statistics
                if hasattr(element, 'fontname'):
                    font_name = element.fontname
                    if font_name not in fonts_used:
                        fonts_used[font_name] = 0
                    fonts_used[font_name] += 1

            # Recursively analyze child elements
            if hasattr(element, '__iter__'):
                for child in element:
                    if hasattr(child, 'get_text') or hasattr(child, '__iter__'):
                        analyze_element(child, depth + 1)

        analyze_element(page_layout)

        # Update font statistics
        for font, count in fonts_used.items():
            if font not in metadata["font_statistics"]:
                metadata["font_statistics"][font] = 0
            metadata["font_statistics"][font] += count

    def _analyze_text_content(self, text, metadata):
        """Analyze text content for special elements."""
        lines = text.split('\n')
        in_table = False
        table_lines = []

        for i, line in enumerate(lines):
            line_stripped = line.strip()

            if not line_stripped:
                continue

            # Detect tables (simple heuristic based on alignment characters)
            if self._is_table_line(line):
                if not in_table:
                    in_table = True
                    metadata["tables_found"] += 1
                table_lines.append(line)
            else:
                if in_table and len(table_lines) > 2:
                    in_table = False
                table_lines = []

            # Detect footnotes
            if self._is_footnote(line_stripped):
                metadata["footnotes_detected"] += 1

            # Detect headers
            if self._is_header(line_stripped):
                if len(metadata["headers_detected"]) < 20:
                    metadata["headers_detected"].append(line_stripped[:100])

            # Detect formulas
            if self._has_formula(line_stripped):
                metadata["formulas_detected"] += 1

            # Detect lists
            if self._is_list_item(line_stripped):
                metadata["layout_elements"]["lists_detected"] += 1

            # Count paragraphs (simple heuristic)
            if len(line_stripped) > 50 and line_stripped[0].isupper():
                metadata["layout_elements"]["paragraphs"] += 1

    def _is_table_line(self, line: str) -> bool:
        """Detect if a line is part of a table."""
        # Check for multiple columns separated by spaces or tabs
        if '\t' in line or '|' in line:
            return True

        # Check for aligned numeric data
        parts = line.split()
        if len(parts) > 3:
            numeric_count = sum(1 for part in parts if re.match(r'^[\d\.\,\-\+]+$', part))
            if numeric_count > len(parts) * 0.5:
                return True

        return False

    def _is_footnote(self, text: str) -> bool:
        """Detect if text is likely a footnote."""
        footnote_patterns = [
            r'^[\d]+[\s\.]',      # Numbered footnote
            r'^\*+\s',           # Asterisk footnote
            r'^†',               # Dagger
            r'^‡',               # Double dagger
            r'^§',               # Section sign
            r'^\[\d+\]',         # Bracketed number
            r'^[a-z]\)',         # Letter with parenthesis
        ]
        return any(re.match(pattern, text) for pattern in footnote_patterns)

    def _is_header(self, text: str) -> bool:
        """Detect if text is likely a header."""
        if len(text) > 150 or len(text) < 2:
            return False

        header_patterns = [
            r'^\d+\.?\d*\.?\s+[A-Z]',  # Numbered sections
            r'^[A-Z][A-Z\s\-]+$',       # All caps
            r'^(Abstract|Introduction|Methods|Results|Discussion|Conclusion|References)',
            r'^(Acknowledgment|Appendix|Bibliography)',
            r'^(Section|Chapter|Part)\s+[\dIVX]+',
            r'^Figure\s+\d+[:.]',
            r'^Table\s+\d+[:.]',
            r'^Equation\s+\d+'
        ]
        return any(re.match(pattern, text, re.IGNORECASE) for pattern in header_patterns)

    def _has_formula(self, text: str) -> bool:
        """Detect if text contains mathematical formulas."""
        # Mathematical symbols and patterns
        formula_indicators = [
            '=', '≈', '≠', '≤', '≥', '∈', '∉', '⊂', '⊃', '∪', '∩',
            '∑', '∏', '∫', '∂', '∇', '√', '∞', '∀', '∃',
            'α', 'β', 'γ', 'δ', 'ε', 'ζ', 'η', 'θ', 'ι', 'κ', 'λ', 'μ',
            'ν', 'ξ', 'π', 'ρ', 'σ', 'τ', 'φ', 'χ', 'ψ', 'ω',
            'Γ', 'Δ', 'Θ', 'Λ', 'Ξ', 'Π', 'Σ', 'Φ', 'Ψ', 'Ω',
            '×', '÷', '±', '∓', '⊕', '⊗', '⊥', '∥',
            'sin', 'cos', 'tan', 'log', 'ln', 'exp', 'lim', 'arg',
        ]

        # Check for mathematical patterns
        math_patterns = [
            r'\b\d+\s*[+\-*/]\s*\d+',  # Basic arithmetic
            r'\b[a-zA-Z]\s*=\s*',       # Variable assignment
            r'\([^)]+\)\s*[+\-*/]',     # Parenthetical expressions
            r'\b\d+\^\d+',               # Exponents
            r'\\[a-zA-Z]+\{',            # LaTeX commands
        ]

        has_indicator = any(indicator in text for indicator in formula_indicators)
        has_pattern = any(re.search(pattern, text) for pattern in math_patterns)

        return has_indicator or has_pattern

    def _is_list_item(self, text: str) -> bool:
        """Detect if text is a list item."""
        list_patterns = [
            r'^[\-•·∙◦‣⁃]\s',           # Bullet points
            r'^\d+[\.\)]\s',             # Numbered lists
            r'^[a-z][\.\)]\s',           # Lettered lists
            r'^[ivxIVX]+[\.\)]\s',       # Roman numerals
            r'^\([a-z0-9]+\)\s',         # Parenthetical lists
        ]
        return any(re.match(pattern, text) for pattern in list_patterns)

    def extract_with_timing(self, pdf_path: Path) -> Dict[str, Any]:
        """Extract with timing information."""
        start_time = time.time()
        result = self.extract(pdf_path)
        result["extraction_time"] = time.time() - start_time
        return result