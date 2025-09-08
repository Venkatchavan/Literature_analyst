"""Text processing utilities for chunking and preprocessing literary texts."""

import re
import logging
from typing import List, Dict, Any, Optional

# Try to import optional dependencies
try:
    from langchain.text_splitter import RecursiveCharacterTextSplitter
    LANGCHAIN_AVAILABLE = True
except ImportError:
    LANGCHAIN_AVAILABLE = False

try:
    import tiktoken
    TIKTOKEN_AVAILABLE = True
except ImportError:
    TIKTOKEN_AVAILABLE = False

# Try to import config, use fallback if not available
try:
    from ..utils.config import TEXT_CONFIG
except ImportError:
    # Fallback configuration
    TEXT_CONFIG = {
        "chunk_size": 1000,
        "chunk_overlap": 200,
        "min_chunk_length": 100,
        "separators": ["\n\n", "\n", ". ", "! ", "? ", " "],
    }

logger = logging.getLogger(__name__)

class TextProcessor:
    """Handles text preprocessing and chunking for literary analysis."""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize the text processor.
        
        Args:
            config: Configuration dictionary for text processing
        """
        self.config = config or TEXT_CONFIG
        
        # Initialize tokenizer if available
        if TIKTOKEN_AVAILABLE:
            self.tokenizer = tiktoken.get_encoding("cl100k_base")
        else:
            self.tokenizer = None
        
        # Initialize text splitter if available
        if LANGCHAIN_AVAILABLE:
            self.text_splitter = RecursiveCharacterTextSplitter(
                chunk_size=self.config["chunk_size"],
                chunk_overlap=self.config["chunk_overlap"],
                length_function=len,
                separators=self.config["separators"],
            )
        else:
            self.text_splitter = None
    
    def preprocess_text(self, text: str) -> str:
        """
        Clean and preprocess the input text.
        
        Args:
            text: Raw text content
            
        Returns:
            Preprocessed text
        """
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Remove page numbers and headers/footers (common patterns)
        text = re.sub(r'\n\s*\d+\s*\n', '\n\n', text)
        text = re.sub(r'\n\s*Page \d+\s*\n', '\n\n', text)
        
        # Normalize chapter headings
        text = re.sub(r'\n\s*CHAPTER\s+[IVXLCDM\d]+.*?\n', '\n\nCHAPTER\n\n', text, flags=re.IGNORECASE)
        
        # Remove excessive newlines
        text = re.sub(r'\n{3,}', '\n\n', text)
        
        # Strip leading/trailing whitespace
        text = text.strip()
        
        return text
    
    def chunk_text(self, text: str, metadata: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """
        Split text into meaningful chunks for analysis.
        
        Args:
            text: Text to chunk
            metadata: Additional metadata to include with chunks
            
        Returns:
            List of chunk dictionaries with text and metadata
        """
        # Preprocess the text
        preprocessed_text = self.preprocess_text(text)
        
        # Split into chunks
        if self.text_splitter:
            chunks = self.text_splitter.split_text(preprocessed_text)
        else:
            # Fallback chunking if langchain is not available
            chunks = self._fallback_chunk_text(preprocessed_text)
        
        # Filter out chunks that are too short
        min_length = self.config.get("min_chunk_length", 100)
        chunks = [chunk for chunk in chunks if len(chunk.strip()) >= min_length]
        
        # Create chunk objects with metadata
        chunk_objects = []
        for i, chunk in enumerate(chunks):
            token_count = len(self.tokenizer.encode(chunk)) if self.tokenizer else len(chunk.split())
            
            chunk_metadata = {
                "chunk_id": i,
                "chunk_index": i,
                "total_chunks": len(chunks),
                "token_count": token_count,
                "char_count": len(chunk),
                **(metadata or {})
            }
            
            chunk_objects.append({
                "text": chunk.strip(),
                "metadata": chunk_metadata
            })
        
        logger.info(f"Created {len(chunk_objects)} chunks from text of {len(text)} characters")
        return chunk_objects
    
    def _fallback_chunk_text(self, text: str) -> List[str]:
        """
        Fallback text chunking when langchain is not available.
        
        Args:
            text: Text to chunk
            
        Returns:
            List of text chunks
        """
        chunk_size = self.config["chunk_size"]
        chunk_overlap = self.config["chunk_overlap"]
        separators = self.config["separators"]
        
        chunks = []
        current_chunk = ""
        
        # Split by paragraphs first
        paragraphs = text.split('\n\n')
        
        for paragraph in paragraphs:
            # If paragraph is too long, split by sentences
            if len(paragraph) > chunk_size:
                sentences = self._split_by_separators(paragraph, separators)
                
                for sentence in sentences:
                    if len(current_chunk) + len(sentence) > chunk_size and current_chunk:
                        chunks.append(current_chunk.strip())
                        # Keep overlap
                        if chunk_overlap > 0:
                            overlap_text = current_chunk[-chunk_overlap:]
                            current_chunk = overlap_text + " " + sentence
                        else:
                            current_chunk = sentence
                    else:
                        current_chunk += " " + sentence if current_chunk else sentence
            else:
                if len(current_chunk) + len(paragraph) > chunk_size and current_chunk:
                    chunks.append(current_chunk.strip())
                    # Keep overlap
                    if chunk_overlap > 0:
                        overlap_text = current_chunk[-chunk_overlap:]
                        current_chunk = overlap_text + "\n\n" + paragraph
                    else:
                        current_chunk = paragraph
                else:
                    current_chunk += "\n\n" + paragraph if current_chunk else paragraph
        
        # Add the last chunk
        if current_chunk.strip():
            chunks.append(current_chunk.strip())
        
        return chunks
    
    def _split_by_separators(self, text: str, separators: List[str]) -> List[str]:
        """Split text by multiple separators."""
        result = [text]
        
        for separator in separators:
            new_result = []
            for chunk in result:
                new_result.extend(chunk.split(separator))
            result = [chunk.strip() for chunk in new_result if chunk.strip()]
        
        return result
    
    def extract_chapters(self, text: str) -> List[Dict[str, Any]]:
        """
        Attempt to extract chapters from the text.
        
        Args:
            text: Full text content
            
        Returns:
            List of chapter dictionaries
        """
        # Common chapter patterns
        chapter_patterns = [
            r'\n\s*CHAPTER\s+[IVXLCDM]+.*?\n',
            r'\n\s*Chapter\s+\d+.*?\n',
            r'\n\s*\d+\.\s*.*?\n',
        ]
        
        chapters = []
        current_text = text
        
        for pattern in chapter_patterns:
            matches = list(re.finditer(pattern, current_text, re.IGNORECASE))
            
            if len(matches) > 1:  # Found meaningful chapter divisions
                for i, match in enumerate(matches):
                    start_pos = match.end()
                    end_pos = matches[i + 1].start() if i + 1 < len(matches) else len(current_text)
                    
                    chapter_title = match.group().strip()
                    chapter_text = current_text[start_pos:end_pos].strip()
                    
                    if len(chapter_text) > 100:  # Minimum chapter length
                        chapters.append({
                            "title": chapter_title,
                            "text": chapter_text,
                            "chapter_number": i + 1,
                            "start_position": start_pos,
                            "end_position": end_pos
                        })
                
                if chapters:
                    break
        
        # If no chapters found, treat entire text as one chapter
        if not chapters:
            chapters = [{
                "title": "Full Text",
                "text": text,
                "chapter_number": 1,
                "start_position": 0,
                "end_position": len(text)
            }]
        
        logger.info(f"Extracted {len(chapters)} chapters from text")
        return chapters
    
    def get_text_statistics(self, text: str) -> Dict[str, Any]:
        """
        Get statistics about the text.
        
        Args:
            text: Text to analyze
            
        Returns:
            Dictionary with text statistics
        """
        # Basic counts
        char_count = len(text)
        word_count = len(text.split())
        line_count = len(text.split('\n'))
        paragraph_count = len([p for p in text.split('\n\n') if p.strip()])
        
        # Token count
        token_count = len(self.tokenizer.encode(text)) if self.tokenizer else len(text.split())
        
        # Estimated reading time (average 200 words per minute)
        reading_time_minutes = word_count / 200
        
        return {
            "character_count": char_count,
            "word_count": word_count,
            "line_count": line_count,
            "paragraph_count": paragraph_count,
            "token_count": token_count,
            "estimated_reading_time_minutes": round(reading_time_minutes, 1),
            "estimated_chunks": char_count // self.config["chunk_size"]
        }
    
    def extract_character_mentions(self, text: str, character_names: List[str]) -> Dict[str, List[Dict[str, Any]]]:
        """
        Extract mentions of specific characters from the text.
        
        Args:
            text: Text to search
            character_names: List of character names to look for
            
        Returns:
            Dictionary mapping character names to their mentions
        """
        mentions = {}
        
        for name in character_names:
            mentions[name] = []
            
            # Create pattern for the character name (case-insensitive, word boundaries)
            pattern = r'\b' + re.escape(name) + r'\b'
            
            for match in re.finditer(pattern, text, re.IGNORECASE):
                # Extract context around the mention
                start = max(0, match.start() - 200)
                end = min(len(text), match.end() + 200)
                context = text[start:end]
                
                mentions[name].append({
                    "position": match.start(),
                    "context": context,
                    "matched_text": match.group()
                })
        
        return mentions
