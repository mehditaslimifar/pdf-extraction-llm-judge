"""PDF Extractors module."""

from .base_extractor import BaseExtractor
from .pypdf2_extractor import PyPDF2Extractor
from .pdfplumber_extractor import PDFPlumberExtractor
from .pymupdf_extractor import PyMuPDFExtractor

# Import optional extractors with error handling
try:
    from .unstructured_extractor import UnstructuredExtractor
except ImportError:
    UnstructuredExtractor = None
    print("[WARNING] Unstructured extractor not available")

try:
    from .tabula_extractor import TabulaExtractor
except ImportError:
    TabulaExtractor = None
    print("[WARNING] Tabula extractor not available")

try:
    from .camelot_extractor import CamelotExtractor
except ImportError:
    CamelotExtractor = None
    print("[WARNING] Camelot extractor not available")

try:
    from .pdfminer_extractor import PDFMinerExtractor
except ImportError:
    PDFMinerExtractor = None
    print("[WARNING] PDFMiner extractor not available")

__all__ = [
    'BaseExtractor',
    'PyPDF2Extractor',
    'PDFPlumberExtractor',
    'PyMuPDFExtractor',
    'UnstructuredExtractor',
    'TabulaExtractor',
    'CamelotExtractor',
    'PDFMinerExtractor'
]