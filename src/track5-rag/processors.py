"""
Document processors for the Document RAG System.

This module provides processors for extracting text content from PDF and Excel files
with proper UTF-8 encoding support for Russian/Cyrillic characters and other
international text. It also includes document loading and chunking functionality.
"""

import logging
import os
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any, List

# PDF processing
from PyPDF2 import PdfReader
# LangChain for text chunking
from langchain.text_splitter import RecursiveCharacterTextSplitter
# Excel processing
from openpyxl import load_workbook

# Import our data models
from models import Document, DocumentChunk

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class PDFProcessor:
    """
    Processor for extracting text content from PDF files.
    
    Handles UTF-8 encoding properly for Russian/Cyrillic characters and provides
    detailed metadata about the processed document.
    """
    
    def __init__(self):
        """Initialize the PDF processor."""
        self.supported_extensions = ['.pdf']
    
    def can_process(self, file_path: str) -> bool:
        """Check if this processor can handle the given file."""
        return Path(file_path).suffix.lower() in self.supported_extensions
    
    def extract_text(self, file_path: str) -> Document:
        """
        Extract text content from a PDF file.
        
        Args:
            file_path: Path to the PDF file
            
        Returns:
            Document object with extracted text and metadata
            
        Raises:
            FileNotFoundError: If the file doesn't exist
            ValueError: If the file cannot be processed
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"PDF file not found: {file_path}")
        
        try:
            # Convert path to Path object for better handling
            path_obj = Path(file_path)
            
            # Initialize content storage
            all_text = []
            page_count = 0
            
            # Open and read the PDF file
            with open(file_path, 'rb') as file:
                pdf_reader = PdfReader(file)
                page_count = len(pdf_reader.pages)
                
                logger.info(f"Processing PDF: {path_obj.name} ({page_count} pages)")
                
                # Extract text from each page
                for page_num, page in enumerate(pdf_reader.pages, 1):
                    try:
                        # Extract text from the page
                        page_text = page.extract_text()
                        
                        if page_text.strip():  # Only add non-empty pages
                            # Ensure proper UTF-8 encoding
                            if isinstance(page_text, bytes):
                                page_text = page_text.decode('utf-8', errors='replace')
                            
                            # Add page separator for multi-page documents
                            if all_text:
                                all_text.append(f"\n--- Page {page_num} ---\n")
                            
                            all_text.append(page_text)
                            
                    except Exception as e:
                        logger.warning(f"Error extracting text from page {page_num} of {path_obj.name}: {e}")
                        continue
            
            # Combine all text content
            content = "".join(all_text).strip()
            
            if not content:
                logger.warning(f"No text content extracted from PDF: {path_obj.name}")
                content = ""  # Empty content is valid, just log the warning
            
            # Create metadata
            metadata = {
                'filename': path_obj.name,
                'file_type': 'pdf',
                'file_size': path_obj.stat().st_size,
                'page_count': page_count,
                'extraction_method': 'PyPDF2',
                'encoding': 'utf-8'
            }
            
            # Create and return Document object
            document = Document(
                content=content,
                metadata=metadata,
                file_path=str(path_obj.absolute()),
                processed_at=datetime.now()
            )
            
            logger.info(f"Successfully processed PDF: {path_obj.name} "
                       f"({len(content)} characters extracted)")
            
            return document
            
        except Exception as e:
            error_msg = f"Error processing PDF file {file_path}: {e}"
            logger.error(error_msg)
            raise ValueError(error_msg) from e


class ExcelProcessor:
    """
    Processor for extracting text content from Excel files.
    
    Handles UTF-8 encoding properly for Russian/Cyrillic characters and extracts
    content from all sheets and cells in the workbook.
    """
    
    def __init__(self):
        """Initialize the Excel processor."""
        self.supported_extensions = ['.xlsx', '.xls']
    
    def can_process(self, file_path: str) -> bool:
        """Check if this processor can handle the given file."""
        return Path(file_path).suffix.lower() in self.supported_extensions
    
    def extract_text(self, file_path: str) -> Document:
        """
        Extract text content from an Excel file.
        
        Args:
            file_path: Path to the Excel file
            
        Returns:
            Document object with extracted text and metadata
            
        Raises:
            FileNotFoundError: If the file doesn't exist
            ValueError: If the file cannot be processed
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Excel file not found: {file_path}")
        
        try:
            # Convert path to Path object for better handling
            path_obj = Path(file_path)
            
            # Load the workbook
            workbook = load_workbook(filename=file_path, read_only=True, data_only=True)
            
            logger.info(f"Processing Excel: {path_obj.name} ({len(workbook.sheetnames)} sheets)")
            
            # Initialize content storage
            all_text = []
            sheet_count = len(workbook.sheetnames)
            total_cells = 0
            
            # Process each worksheet
            for sheet_name in workbook.sheetnames:
                try:
                    worksheet = workbook[sheet_name]
                    sheet_text = []
                    
                    # Add sheet header
                    sheet_text.append(f"\n=== Sheet: {sheet_name} ===\n")
                    
                    # Extract text from all cells with content
                    for row in worksheet.iter_rows(values_only=True):
                        row_text = []
                        for cell_value in row:
                            if cell_value is not None:
                                # Convert cell value to string with proper encoding
                                cell_str = str(cell_value)
                                
                                # Ensure UTF-8 encoding for international characters
                                if isinstance(cell_str, bytes):
                                    cell_str = cell_str.decode('utf-8', errors='replace')
                                
                                # Only add non-empty cells
                                if cell_str.strip():
                                    row_text.append(cell_str.strip())
                                    total_cells += 1
                        
                        # Add row content if it has any data
                        if row_text:
                            sheet_text.append(" | ".join(row_text))
                    
                    # Add sheet content to overall content
                    sheet_content = "\n".join(sheet_text)
                    if sheet_content.strip():
                        all_text.append(sheet_content)
                        
                except Exception as e:
                    logger.warning(f"Error processing sheet '{sheet_name}' in {path_obj.name}: {e}")
                    continue
            
            # Close the workbook
            workbook.close()
            
            # Combine all text content
            content = "\n".join(all_text).strip()
            
            if not content:
                logger.warning(f"No text content extracted from Excel: {path_obj.name}")
                content = ""  # Empty content is valid, just log the warning
            
            # Create metadata
            metadata = {
                'filename': path_obj.name,
                'file_type': 'excel',
                'file_size': path_obj.stat().st_size,
                'sheet_count': sheet_count,
                'sheet_names': workbook.sheetnames,
                'total_cells_processed': total_cells,
                'extraction_method': 'openpyxl',
                'encoding': 'utf-8'
            }
            
            # Create and return Document object
            document = Document(
                content=content,
                metadata=metadata,
                file_path=str(path_obj.absolute()),
                processed_at=datetime.now()
            )
            
            logger.info(f"Successfully processed Excel: {path_obj.name} "
                       f"({len(content)} characters from {total_cells} cells)")
            
            return document
            
        except Exception as e:
            error_msg = f"Error processing Excel file {file_path}: {e}"
            logger.error(error_msg)
            raise ValueError(error_msg) from e


class DocumentProcessorFactory:
    """
    Factory class for creating appropriate document processors.
    
    Provides a unified interface for processing different document types
    and automatically selects the correct processor based on file extension.
    """
    
    def __init__(self):
        """Initialize the factory with available processors."""
        self.processors = {
            'pdf': PDFProcessor(),
            'excel': ExcelProcessor()
        }
    
    def get_processor(self, file_path: str) -> Optional[object]:
        """
        Get the appropriate processor for a file.
        
        Args:
            file_path: Path to the file to process
            
        Returns:
            Processor instance that can handle the file, or None if unsupported
        """
        file_extension = Path(file_path).suffix.lower()
        
        # Check each processor to see if it can handle this file
        for processor_type, processor in self.processors.items():
            if processor.can_process(file_path):
                return processor
        
        return None
    
    def process_document(self, file_path: str) -> Optional[Document]:
        """
        Process a document using the appropriate processor.
        
        Args:
            file_path: Path to the document to process
            
        Returns:
            Document object with extracted content, or None if unsupported
            
        Raises:
            ValueError: If the file cannot be processed
        """
        processor = self.get_processor(file_path)
        
        if processor is None:
            supported_extensions = []
            for proc in self.processors.values():
                supported_extensions.extend(proc.supported_extensions)
            
            raise ValueError(f"Unsupported file type: {Path(file_path).suffix}. "
                           f"Supported extensions: {supported_extensions}")
        
        return processor.extract_text(file_path)
    
    def get_supported_extensions(self) -> List[str]:
        """Get list of all supported file extensions."""
        extensions = []
        for processor in self.processors.values():
            extensions.extend(processor.supported_extensions)
        return sorted(list(set(extensions)))


class DocumentProcessor:
    """
    Main document processor that handles directory scanning, document loading,
    and text chunking for the RAG system.
    
    This class orchestrates the entire document processing pipeline:
    1. Scans directories for supported file types (.xlsx, .pdf)
    2. Processes documents using appropriate processors
    3. Chunks text content using LangChain's RecursiveCharacterTextSplitter
    4. Returns DocumentChunk objects ready for vector storage
    """
    
    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200):
        """
        Initialize the document processor.
        
        Args:
            chunk_size: Maximum size of each text chunk in characters
            chunk_overlap: Number of characters to overlap between chunks
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.factory = DocumentProcessorFactory()
        
        # Initialize the text splitter
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            length_function=len,
            separators=["\n\n", "\n", " ", ""]
        )
        
        logger.info(f"DocumentProcessor initialized with chunk_size={chunk_size}, "
                   f"chunk_overlap={chunk_overlap}")
    
    def scan_directory(self, directory_path: str) -> List[str]:
        """
        Scan directory for supported document files (.xlsx and .pdf).
        
        Args:
            directory_path: Path to directory to scan
            
        Returns:
            List of file paths for supported documents
            
        Raises:
            FileNotFoundError: If directory doesn't exist
        """
        directory = Path(directory_path)
        
        if not directory.exists():
            raise FileNotFoundError(f"Directory not found: {directory_path}")
        
        if not directory.is_dir():
            raise ValueError(f"Path is not a directory: {directory_path}")
        
        supported_extensions = self.factory.get_supported_extensions()
        found_files = []
        
        logger.info(f"Scanning directory: {directory_path}")
        logger.info(f"Looking for files with extensions: {supported_extensions}")
        
        # Recursively scan directory for supported files
        for file_path in directory.rglob("*"):
            if file_path.is_file() and file_path.suffix.lower() in supported_extensions:
                found_files.append(str(file_path))
                logger.info(f"Found supported file: {file_path.name}")
        
        logger.info(f"Found {len(found_files)} supported files in {directory_path}")
        return sorted(found_files)
    
    def process_documents(self, directory_path: str) -> List[DocumentChunk]:
        """
        Process all documents in a directory and return chunked content.
        
        This is the main method that orchestrates the entire pipeline:
        1. Scans directory for supported files
        2. Processes each document to extract text
        3. Chunks the text content
        4. Returns list of DocumentChunk objects
        
        Args:
            directory_path: Path to directory containing documents
            
        Returns:
            List of DocumentChunk objects ready for vector storage
            
        Raises:
            FileNotFoundError: If directory doesn't exist
        """
        # Scan directory for supported files
        file_paths = self.scan_directory(directory_path)
        
        if not file_paths:
            logger.warning(f"No supported documents found in {directory_path}")
            return []
        
        all_chunks = []
        processed_count = 0
        error_count = 0
        
        logger.info(f"Starting to process {len(file_paths)} documents")
        
        # Process each document
        for file_path in file_paths:
            try:
                logger.info(f"Processing document: {Path(file_path).name}")
                
                # Extract text from document
                document = self.factory.process_document(file_path)
                
                if document and document.content.strip():
                    # Chunk the document content
                    chunks = self.chunk_document(document)
                    all_chunks.extend(chunks)
                    processed_count += 1
                    
                    logger.info(f"Successfully processed {Path(file_path).name}: "
                               f"{len(chunks)} chunks created")
                else:
                    logger.warning(f"No content extracted from {Path(file_path).name}")
                    
            except Exception as e:
                error_count += 1
                logger.error(f"Error processing {Path(file_path).name}: {e}")
                continue
        
        logger.info(f"Document processing complete: {processed_count} documents processed, "
                   f"{error_count} errors, {len(all_chunks)} total chunks created")
        
        return all_chunks
    
    def chunk_document(self, document: Document) -> List[DocumentChunk]:
        """
        Chunk a document's content into smaller pieces for embedding.
        
        Args:
            document: Document object to chunk
            
        Returns:
            List of DocumentChunk objects
        """
        if not document.content.strip():
            logger.warning(f"Document {document.get_display_name()} has no content to chunk")
            return []
        
        # Split the text into chunks
        text_chunks = self.text_splitter.split_text(document.content)
        
        if not text_chunks:
            logger.warning(f"No chunks created for document {document.get_display_name()}")
            return []
        
        document_chunks = []
        
        # Create DocumentChunk objects
        for i, chunk_text in enumerate(text_chunks):
            if not chunk_text.strip():
                continue
            
            # Create chunk metadata based on document metadata
            chunk_metadata = {
                'filename': document.metadata.get('filename', ''),
                'file_type': document.metadata.get('file_type', ''),
                'chunk_index': i,
                'total_chunks': len(text_chunks),
                'chunk_size': len(chunk_text),
                'source_file_size': document.metadata.get('file_size', 0),
                'processed_at': document.processed_at.isoformat()
            }
            
            # Add document-specific metadata
            if document.metadata.get('page_count'):
                chunk_metadata['source_page_count'] = document.metadata['page_count']
            
            if document.metadata.get('sheet_count'):
                chunk_metadata['source_sheet_count'] = document.metadata['sheet_count']
                chunk_metadata['sheet_names'] = document.metadata.get('sheet_names', [])
            
            # Generate unique chunk ID
            chunk_id = f"{Path(document.file_path).stem}_{i}_{uuid.uuid4().hex[:8]}"
            
            # Create DocumentChunk object
            chunk = DocumentChunk(
                content=chunk_text,
                metadata=chunk_metadata,
                chunk_id=chunk_id,
                source_document=document.file_path
            )
            
            document_chunks.append(chunk)
        
        logger.info(f"Created {len(document_chunks)} chunks for {document.get_display_name()}")
        return document_chunks
    
    def process_single_document(self, file_path: str) -> List[DocumentChunk]:
        """
        Process a single document file and return its chunks.
        
        Args:
            file_path: Path to the document file
            
        Returns:
            List of DocumentChunk objects
            
        Raises:
            FileNotFoundError: If file doesn't exist
            ValueError: If file type is not supported
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")
        
        logger.info(f"Processing single document: {Path(file_path).name}")
        
        # Process the document
        document = self.factory.process_document(file_path)
        
        if not document or not document.content.strip():
            logger.warning(f"No content extracted from {Path(file_path).name}")
            return []
        
        # Chunk the document
        chunks = self.chunk_document(document)
        
        logger.info(f"Single document processing complete: {len(chunks)} chunks created")
        return chunks
    
    def get_processing_stats(self, chunks: List[DocumentChunk]) -> Dict[str, Any]:
        """
        Get statistics about processed document chunks.
        
        Args:
            chunks: List of DocumentChunk objects
            
        Returns:
            Dictionary with processing statistics
        """
        if not chunks:
            return {
                'total_chunks': 0,
                'total_characters': 0,
                'unique_documents': 0,
                'file_types': {},
                'average_chunk_size': 0
            }
        
        # Calculate statistics
        total_chunks = len(chunks)
        total_characters = sum(len(chunk.content) for chunk in chunks)
        unique_documents = len(set(chunk.source_document for chunk in chunks))
        
        # Count file types
        file_types = {}
        chunk_sizes = []
        
        for chunk in chunks:
            file_type = chunk.metadata.get('file_type', 'unknown')
            file_types[file_type] = file_types.get(file_type, 0) + 1
            chunk_sizes.append(len(chunk.content))
        
        average_chunk_size = sum(chunk_sizes) / len(chunk_sizes) if chunk_sizes else 0
        
        return {
            'total_chunks': total_chunks,
            'total_characters': total_characters,
            'unique_documents': unique_documents,
            'file_types': file_types,
            'average_chunk_size': round(average_chunk_size, 2),
            'min_chunk_size': min(chunk_sizes) if chunk_sizes else 0,
            'max_chunk_size': max(chunk_sizes) if chunk_sizes else 0
        }