"""File handling utilities for various text formats."""

import os
import logging
from pathlib import Path
from typing import Optional, Union
import PyPDF2
import ebooklib
from ebooklib import epub
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

class FileHandler:
    """Handles reading various file formats for literary analysis."""
    
    @staticmethod
    def read_file(file_path: Union[str, Path]) -> str:
        """
        Read a file and return its text content.
        
        Args:
            file_path: Path to the file to read
            
        Returns:
            Text content of the file
            
        Raises:
            ValueError: If file format is not supported
            FileNotFoundError: If file doesn't exist
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        file_extension = file_path.suffix.lower()
        
        if file_extension == ".txt":
            return FileHandler._read_txt(file_path)
        elif file_extension == ".pdf":
            return FileHandler._read_pdf(file_path)
        elif file_extension == ".epub":
            return FileHandler._read_epub(file_path)
        else:
            raise ValueError(f"Unsupported file format: {file_extension}")
    
    @staticmethod
    def _read_txt(file_path: Path) -> str:
        """Read a plain text file."""
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                return file.read()
        except UnicodeDecodeError:
            # Try with different encodings
            for encoding in ['latin-1', 'cp1252', 'iso-8859-1']:
                try:
                    with open(file_path, 'r', encoding=encoding) as file:
                        return file.read()
                except UnicodeDecodeError:
                    continue
            raise ValueError(f"Could not decode file {file_path} with any encoding")
    
    @staticmethod
    def _read_pdf(file_path: Path) -> str:
        """Read a PDF file and extract text."""
        text = ""
        try:
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                for page in pdf_reader.pages:
                    text += page.extract_text() + "\n"
            return text
        except Exception as e:
            raise ValueError(f"Error reading PDF file {file_path}: {str(e)}")
    
    @staticmethod
    def _read_epub(file_path: Path) -> str:
        """Read an EPUB file and extract text."""
        text = ""
        try:
            book = epub.read_epub(str(file_path))
            
            for item in book.get_items():
                if item.get_type() == ebooklib.ITEM_DOCUMENT:
                    content = item.get_content().decode('utf-8')
                    # Parse HTML content
                    soup = BeautifulSoup(content, 'html.parser')
                    # Remove script and style elements
                    for script in soup(["script", "style"]):
                        script.decompose()
                    text += soup.get_text() + "\n"
            
            return text
        except Exception as e:
            raise ValueError(f"Error reading EPUB file {file_path}: {str(e)}")
    
    @staticmethod
    def validate_file(file_path: Union[str, Path]) -> bool:
        """
        Validate if a file exists and is in a supported format.
        
        Args:
            file_path: Path to the file to validate
            
        Returns:
            True if file is valid and supported, False otherwise
        """
        try:
            file_path = Path(file_path)
            if not file_path.exists():
                return False
            
            supported_extensions = {'.txt', '.pdf', '.epub'}
            return file_path.suffix.lower() in supported_extensions
        except Exception:
            return False
    
    @staticmethod
    def get_file_info(file_path: Union[str, Path]) -> dict:
        """
        Get information about a file.
        
        Args:
            file_path: Path to the file
            
        Returns:
            Dictionary with file information
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            return {"exists": False}
        
        stat = file_path.stat()
        
        return {
            "exists": True,
            "name": file_path.name,
            "extension": file_path.suffix.lower(),
            "size_bytes": stat.st_size,
            "size_mb": round(stat.st_size / (1024 * 1024), 2),
            "modified": stat.st_mtime,
            "is_supported": FileHandler.validate_file(file_path)
        }
