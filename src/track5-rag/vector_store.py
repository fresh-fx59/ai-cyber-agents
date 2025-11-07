"""
Vector Store Manager for the Document RAG System.

This module provides the VectorStoreManager class that handles ChromaDB operations
including initialization, document storage, and similarity search with multilingual
embedding support for Russian and other international languages.
"""

import logging
import os
import uuid
from typing import List, Dict, Any

import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer

from models import DocumentChunk

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class VectorStoreManager:
    """
    Manages ChromaDB vector store operations for document chunks.
    
    This class handles:
    - ChromaDB initialization with persistent storage
    - Multilingual embedding generation using sentence-transformers
    - Document chunk storage with metadata
    - Similarity search for query retrieval
    """
    
    def __init__(self, persist_directory: str = "./chroma_db", 
                 embedding_model: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
                 collection_name: str = "document_chunks"):
        """
        Initialize the VectorStoreManager.
        
        Args:
            persist_directory: Directory to persist ChromaDB data
            embedding_model: Name of the sentence-transformers model to use
            collection_name: Name of the ChromaDB collection
        """
        self.persist_directory = persist_directory
        self.embedding_model_name = embedding_model
        self.collection_name = collection_name
        self.client = None
        self.collection = None
        self.embedding_model = None
        
        # Ensure persist directory exists
        os.makedirs(persist_directory, exist_ok=True)
        
        logger.info(f"VectorStoreManager initialized with persist_directory: {persist_directory}")
        logger.info(f"Using embedding model: {embedding_model}")
    
    def initialize_store(self) -> None:
        """
        Initialize ChromaDB client and collection with multilingual embedding model.
        
        Raises:
            Exception: If ChromaDB initialization fails
        """
        try:
            # Initialize ChromaDB client with persistent storage
            self.client = chromadb.PersistentClient(
                path=self.persist_directory,
                settings=Settings(
                    anonymized_telemetry=False,
                    allow_reset=True
                )
            )
            
            # Load multilingual embedding model
            logger.info(f"Loading embedding model: {self.embedding_model_name}")
            self.embedding_model = SentenceTransformer(self.embedding_model_name)
            
            # Get or create collection
            try:
                self.collection = self.client.get_collection(name=self.collection_name)
                logger.info(f"Loaded existing collection: {self.collection_name}")
            except Exception:
                # Collection doesn't exist, create it
                self.collection = self.client.create_collection(
                    name=self.collection_name,
                    metadata={"description": "Document chunks for RAG system"}
                )
                logger.info(f"Created new collection: {self.collection_name}")
            
            logger.info("ChromaDB vector store initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize ChromaDB: {str(e)}")
            raise Exception(f"ChromaDB initialization failed: {str(e)}")
    
    def add_documents(self, chunks: List[DocumentChunk]) -> None:
        """
        Add document chunks to the vector store with embeddings.
        
        Args:
            chunks: List of DocumentChunk objects to add
            
        Raises:
            Exception: If adding documents fails
        """
        if not self.collection or not self.embedding_model:
            raise Exception("Vector store not initialized. Call initialize_store() first.")
        
        if not chunks:
            logger.warning("No chunks provided to add_documents")
            return
        
        try:
            # Prepare data for ChromaDB
            documents = []
            metadatas = []
            ids = []
            
            logger.info(f"Processing {len(chunks)} document chunks for embedding")
            
            for chunk in chunks:
                # Ensure chunk has valid content
                if not chunk.content.strip():
                    logger.warning(f"Skipping empty chunk: {chunk.chunk_id}")
                    continue
                
                documents.append(chunk.content)
                
                # Prepare metadata (ChromaDB requires string values)
                metadata = {}
                for key, value in chunk.metadata.items():
                    # Convert all metadata values to strings for ChromaDB compatibility
                    if isinstance(value, (int, float, bool)):
                        metadata[key] = str(value)
                    elif isinstance(value, str):
                        metadata[key] = value
                    else:
                        metadata[key] = str(value)
                
                # Add source document info
                metadata['source_document'] = chunk.source_document
                metadata['chunk_id'] = chunk.chunk_id
                
                metadatas.append(metadata)
                ids.append(chunk.chunk_id)
            
            if not documents:
                logger.warning("No valid documents to add after filtering")
                return
            
            # Generate embeddings
            logger.info("Generating embeddings for document chunks")
            embeddings = self.embedding_model.encode(
                documents, 
                convert_to_tensor=False,
                show_progress_bar=True
            ).tolist()
            
            # Add to ChromaDB collection
            self.collection.add(
                documents=documents,
                metadatas=metadatas,
                ids=ids,
                embeddings=embeddings
            )
            
            logger.info(f"Successfully added {len(documents)} document chunks to vector store")
            
        except Exception as e:
            logger.error(f"Failed to add documents to vector store: {str(e)}")
            raise Exception(f"Failed to add documents: {str(e)}")
    
    def similarity_search(self, query: str, k: int = 5, 
                         similarity_threshold: float = 0.0) -> List[DocumentChunk]:
        """
        Search for similar document chunks using vector similarity.
        
        Args:
            query: Search query text
            k: Number of results to return
            similarity_threshold: Minimum similarity score (0.0 to 1.0)
            
        Returns:
            List of DocumentChunk objects matching the query
            
        Raises:
            Exception: If search fails
        """
        if not self.collection or not self.embedding_model:
            raise Exception("Vector store not initialized. Call initialize_store() first.")
        
        if not query.strip():
            logger.warning("Empty query provided to similarity_search")
            return []
        
        try:
            # Generate embedding for query
            logger.info(f"Searching for: '{query}' (k={k})")
            query_embedding = self.embedding_model.encode([query]).tolist()
            
            # Search ChromaDB
            results = self.collection.query(
                query_embeddings=query_embedding,
                n_results=k,
                include=['documents', 'metadatas', 'distances']
            )
            
            # Convert results to DocumentChunk objects
            chunks = []
            if results['documents'] and results['documents'][0]:
                documents = results['documents'][0]
                metadatas = results['metadatas'][0]
                distances = results['distances'][0]
                
                for i, (doc, metadata, distance) in enumerate(zip(documents, metadatas, distances)):
                    # Convert distance to similarity score (ChromaDB uses L2 distance)
                    # Lower distance = higher similarity
                    similarity_score = 1.0 / (1.0 + distance)
                    
                    # Apply similarity threshold
                    if similarity_score < similarity_threshold:
                        continue
                    
                    # Extract chunk metadata
                    chunk_metadata = dict(metadata)
                    chunk_id = chunk_metadata.pop('chunk_id', str(uuid.uuid4()))
                    source_document = chunk_metadata.pop('source_document', 'unknown')
                    
                    # Add similarity score to metadata
                    chunk_metadata['similarity_score'] = similarity_score
                    chunk_metadata['search_rank'] = i + 1
                    
                    # Create DocumentChunk
                    chunk = DocumentChunk(
                        content=doc,
                        metadata=chunk_metadata,
                        chunk_id=chunk_id,
                        source_document=source_document
                    )
                    
                    chunks.append(chunk)
            
            logger.info(f"Found {len(chunks)} relevant chunks for query")
            return chunks
            
        except Exception as e:
            logger.error(f"Failed to search vector store: {str(e)}")
            raise Exception(f"Search failed: {str(e)}")
    
    def get_collection_info(self) -> Dict[str, Any]:
        """
        Get information about the current collection.
        
        Returns:
            Dictionary with collection statistics and info
        """
        if not self.collection:
            return {"status": "not_initialized"}
        
        try:
            count = self.collection.count()
            return {
                "status": "initialized",
                "collection_name": self.collection_name,
                "document_count": count,
                "persist_directory": self.persist_directory,
                "embedding_model": self.embedding_model_name
            }
        except Exception as e:
            logger.error(f"Failed to get collection info: {str(e)}")
            return {
                "status": "error",
                "error": str(e)
            }
    
    def reset_collection(self) -> None:
        """
        Reset the collection by deleting all documents.
        
        Warning: This will permanently delete all stored documents.
        """
        if not self.client:
            raise Exception("Vector store not initialized")
        
        try:
            # Delete existing collection
            self.client.delete_collection(name=self.collection_name)
            logger.info(f"Deleted collection: {self.collection_name}")
            
            # Create new empty collection
            self.collection = self.client.create_collection(
                name=self.collection_name,
                metadata={"description": "Document chunks for RAG system"}
            )
            logger.info(f"Created new empty collection: {self.collection_name}")
            
        except Exception as e:
            logger.error(f"Failed to reset collection: {str(e)}")
            raise Exception(f"Failed to reset collection: {str(e)}")
    
    def close(self) -> None:
        """
        Close the vector store connection and cleanup resources.
        """
        if self.client:
            # ChromaDB client doesn't need explicit closing
            self.client = None
            self.collection = None
            logger.info("Vector store connection closed")