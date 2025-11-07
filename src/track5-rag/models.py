"""
Core data models for the Document RAG System.

This module defines the primary data structures used throughout the system
for representing documents and document chunks with proper Unicode/UTF-8
support for Russian and other international text.
"""

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, Any, Optional, List


@dataclass
class Document:
    """
    Represents a processed document with its content and metadata.
    
    Attributes:
        content: The full text content of the document (UTF-8 encoded)
        metadata: Dictionary containing document metadata (filename, file_type, etc.)
        file_path: Path to the original document file
        processed_at: Timestamp when the document was processed
    """
    content: str
    metadata: Dict[str, Any]
    file_path: str
    processed_at: datetime = field(default_factory=datetime.now)
    
    def __post_init__(self):
        """Ensure proper UTF-8 encoding for content and validate required metadata."""
        # Ensure content is properly encoded as UTF-8 string
        if isinstance(self.content, bytes):
            self.content = self.content.decode('utf-8', errors='replace')
        
        # Ensure file_path is UTF-8 encoded string for international file names
        if isinstance(self.file_path, bytes):
            self.file_path = self.file_path.decode('utf-8', errors='replace')
        
        # Validate required metadata fields
        required_fields = ['filename', 'file_type']
        for field_name in required_fields:
            if field_name not in self.metadata:
                raise ValueError(f"Required metadata field '{field_name}' is missing")
        
        # Ensure metadata string values are UTF-8 encoded
        for key, value in self.metadata.items():
            if isinstance(value, bytes):
                self.metadata[key] = value.decode('utf-8', errors='replace')
    
    def get_display_name(self) -> str:
        """Get a human-readable display name for the document."""
        return self.metadata.get('filename', self.file_path)
    
    def get_file_type(self) -> str:
        """Get the file type of the document."""
        return self.metadata.get('file_type', 'unknown')


@dataclass
class DocumentChunk:
    """
    Represents a chunk of a document for vector storage and retrieval.
    
    Attributes:
        content: The text content of this chunk (UTF-8 encoded)
        metadata: Dictionary containing chunk metadata
        chunk_id: Unique identifier for this chunk
        source_document: Path or identifier of the source document
        embedding: Optional vector embedding for this chunk
    """
    content: str
    metadata: Dict[str, Any]
    chunk_id: str
    source_document: str
    embedding: Optional[List[float]] = None
    
    def __post_init__(self):
        """Ensure proper UTF-8 encoding and generate chunk_id if not provided."""
        # Ensure content is properly encoded as UTF-8 string
        if isinstance(self.content, bytes):
            self.content = self.content.decode('utf-8', errors='replace')
        
        # Ensure source_document is UTF-8 encoded string
        if isinstance(self.source_document, bytes):
            self.source_document = self.source_document.decode('utf-8', errors='replace')
        
        # Generate unique chunk_id if not provided
        if not self.chunk_id:
            self.chunk_id = str(uuid.uuid4())
        
        # Ensure metadata string values are UTF-8 encoded
        for key, value in self.metadata.items():
            if isinstance(value, bytes):
                self.metadata[key] = value.decode('utf-8', errors='replace')
        
        # Add chunk length to metadata for reference
        self.metadata['chunk_length'] = len(self.content)
        
        # Validate content is not empty
        if not self.content.strip():
            raise ValueError("DocumentChunk content cannot be empty")
    
    def get_source_info(self) -> str:
        """Get formatted source information for this chunk."""
        filename = self.metadata.get('filename', self.source_document)
        page_info = ""
        
        if 'page_number' in self.metadata:
            page_info = f" (page {self.metadata['page_number']})"
        elif 'sheet_name' in self.metadata:
            page_info = f" (sheet: {self.metadata['sheet_name']})"
        
        return f"{filename}{page_info}"
    
    def get_preview(self, max_length: int = 100) -> str:
        """Get a preview of the chunk content."""
        if len(self.content) <= max_length:
            return self.content
        return self.content[:max_length] + "..."


@dataclass
class QueryResponse:
    """
    Represents a response to a user query with source attribution.
    
    Attributes:
        answer: The generated answer text
        sources: List of source document references
        confidence_score: Optional confidence score for the response
        retrieved_chunks: List of document chunks used to generate the response
        is_from_rag: True if answer is from RAG, False if fallback LLM response
        response_type: Type of response ("rag_based" or "llm_fallback")
    """
    answer: str
    sources: List[str]
    confidence_score: Optional[float] = None
    retrieved_chunks: List[DocumentChunk] = field(default_factory=list)
    is_from_rag: bool = True
    response_type: str = "rag_based"
    
    def __post_init__(self):
        """Ensure proper UTF-8 encoding for answer text."""
        # Ensure answer is properly encoded as UTF-8 string
        if isinstance(self.answer, bytes):
            self.answer = self.answer.decode('utf-8', errors='replace')
        
        # Ensure sources are UTF-8 encoded strings
        self.sources = [
            source.decode('utf-8', errors='replace') if isinstance(source, bytes) else source
            for source in self.sources
        ]
        
        # Validate response_type
        valid_types = ["rag_based", "llm_fallback"]
        if self.response_type not in valid_types:
            raise ValueError(f"response_type must be one of {valid_types}")
        
        # Set is_from_rag based on response_type
        self.is_from_rag = (self.response_type == "rag_based")
    
    def format_response(self) -> str:
        """Format the response for display to the user."""
        formatted = f"Answer: {self.answer}\n"
        
        if self.is_from_rag and self.sources:
            formatted += f"\nSources:\n"
            for i, source in enumerate(self.sources, 1):
                formatted += f"{i}. {source}\n"
        elif not self.is_from_rag:
            formatted += "\n(Note: This answer is not based on your documents)\n"
        
        return formatted