"""Base extractor interface for all PDF extraction methods."""

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Dict, Any, Optional
import time


class BaseExtractor(ABC):
    """Base class for PDF extractors."""
    
    def __init__(self, name: str):
        self.name = name
        self.extraction_time = 0
        
    @abstractmethod
    def extract(self, pdf_path: Path) -> Dict[str, Any]:
        """Extract content from PDF.
        
        Returns:
            Dict containing:
            - extracted_text: The main extracted text
            - metadata: Additional metadata (tables, images, etc.)
        """
        pass
    
    def extract_with_timing(self, pdf_path: Path) -> Dict[str, Any]:
        """Extract content with timing."""
        start_time = time.time()
        result = self.extract(pdf_path)
        self.extraction_time = time.time() - start_time
        
        result['extraction_time'] = self.extraction_time
        result['method_name'] = self.name
        
        return result
    
    def validate_pdf(self, pdf_path: Path) -> bool:
        """Validate that PDF exists and is readable."""
        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF not found: {pdf_path}")
        
        if not pdf_path.suffix.lower() == '.pdf':
            raise ValueError(f"Not a PDF file: {pdf_path}")
        
        return True