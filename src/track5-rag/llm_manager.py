"""
LLM Manager for Google Gemini integration.

This module handles interaction with Google Gemini API for generating responses
in the Document RAG System. It supports both RAG-based responses (with document context)
and fallback responses (without document context).
"""

import logging
import os
from dataclasses import dataclass
from typing import List, Optional

import google.generativeai as genai
from google.generativeai.types import HarmCategory, HarmBlockThreshold

from models import DocumentChunk, QueryResponse

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class LLMConfig:
    """Configuration for LLM Manager."""
    model_name: str = "gemini-1.5-flash"
    temperature: float = 0.7
    max_output_tokens: int = 2048
    top_p: float = 0.8
    top_k: int = 40


class LLMManager:
    """
    Manages interaction with Google Gemini API for response generation.
    
    Handles both RAG-based responses (with document context) and fallback responses
    (direct LLM queries when no relevant documents are found).
    """
    
    def __init__(self, config: Optional[LLMConfig] = None):
        """
        Initialize the LLM Manager.
        
        Args:
            config: Optional LLM configuration. Uses defaults if not provided.
        """
        self.config = config or LLMConfig()
        self._setup_gemini_client()
        
        # Prompt templates
        self.rag_prompt_template = """Based on the following context from documents, answer the question. If the answer cannot be found in the context, say so clearly. Respond in the same language as the question.

Context:
{context}

Question: {question}

Answer:"""

        self.fallback_prompt_template = """No relevant information was found in the document knowledge base for this question.

I'll provide a general answer based on my training knowledge. Respond in the same language as the question.

Question: {question}

Answer:"""
    
    def _setup_gemini_client(self) -> None:
        """Set up Google Gemini API client with authentication."""
        try:
            # Get API key from environment variable
            api_key = os.getenv('GOOGLE_API_KEY')
            if not api_key:
                raise ValueError(
                    "GOOGLE_API_KEY environment variable is required. "
                    "Please set it with your Google AI Studio API key."
                )
            
            # Configure the Gemini client
            genai.configure(api_key=api_key)
            
            # Initialize the model
            self.model = genai.GenerativeModel(
                model_name=self.config.model_name,
                generation_config=genai.types.GenerationConfig(
                    temperature=self.config.temperature,
                    max_output_tokens=self.config.max_output_tokens,
                    top_p=self.config.top_p,
                    top_k=self.config.top_k,
                ),
                safety_settings={
                    HarmCategory.HARM_CATEGORY_HATE_SPEECH: HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE,
                    HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT: HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE,
                    HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT: HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE,
                    HarmCategory.HARM_CATEGORY_HARASSMENT: HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE,
                }
            )
            
            logger.info(f"Successfully initialized Gemini model: {self.config.model_name}")
            
        except Exception as e:
            logger.error(f"Failed to setup Gemini client: {e}")
            raise
    
    def generate_response(self, query: str, context: List[DocumentChunk]) -> QueryResponse:
        """
        Generate a RAG-based response using document context.
        
        Args:
            query: The user's question
            context: List of relevant document chunks
            
        Returns:
            QueryResponse with the generated answer and source attribution
        """
        try:
            # Format context from document chunks
            formatted_context = self.format_context(context)
            
            # Create the prompt with context
            prompt = self.rag_prompt_template.format(
                context=formatted_context,
                question=query
            )
            
            # Generate response using Gemini
            response = self.model.generate_content(prompt)
            
            # Extract sources from context chunks
            sources = [chunk.get_source_info() for chunk in context]
            
            # Create QueryResponse
            query_response = QueryResponse(
                answer=response.text,
                sources=list(set(sources)),  # Remove duplicates
                retrieved_chunks=context,
                is_from_rag=True,
                response_type="rag_based"
            )
            
            logger.info(f"Generated RAG response for query: {query[:50]}...")
            return query_response
            
        except Exception as e:
            logger.error(f"Error generating RAG response: {e}")
            # Fall back to fallback response if RAG fails
            return self.generate_fallback_response(query)
    
    def generate_fallback_response(self, query: str) -> QueryResponse:
        """
        Generate a fallback response when no relevant context is found.
        
        Args:
            query: The user's question
            
        Returns:
            QueryResponse with a general answer not based on documents
        """
        try:
            # Create the fallback prompt
            prompt = self.fallback_prompt_template.format(question=query)
            
            # Generate response using Gemini
            response = self.model.generate_content(prompt)
            
            # Create QueryResponse for fallback
            query_response = QueryResponse(
                answer=response.text,
                sources=[],
                retrieved_chunks=[],
                is_from_rag=False,
                response_type="llm_fallback"
            )
            
            logger.info(f"Generated fallback response for query: {query[:50]}...")
            return query_response
            
        except Exception as e:
            logger.error(f"Error generating fallback response: {e}")
            # Return error response if even fallback fails
            return QueryResponse(
                answer=f"I apologize, but I'm unable to process your question due to a technical error: {str(e)}",
                sources=[],
                retrieved_chunks=[],
                is_from_rag=False,
                response_type="llm_fallback"
            )
    
    def format_context(self, chunks: List[DocumentChunk]) -> str:
        """
        Format document chunks into context string for the LLM.
        
        Args:
            chunks: List of document chunks to format
            
        Returns:
            Formatted context string
        """
        if not chunks:
            return "No relevant context found."
        
        formatted_chunks = []
        for i, chunk in enumerate(chunks, 1):
            source_info = chunk.get_source_info()
            formatted_chunk = f"[Source {i}: {source_info}]\n{chunk.content}\n"
            formatted_chunks.append(formatted_chunk)
        
        return "\n".join(formatted_chunks)
    
    def test_connection(self) -> bool:
        """
        Test the connection to Google Gemini API.
        
        Returns:
            True if connection is successful, False otherwise
        """
        try:
            # Simple test query
            test_response = self.model.generate_content("Hello, this is a test.")
            logger.info("Gemini API connection test successful")
            return True
        except Exception as e:
            logger.error(f"Gemini API connection test failed: {e}")
            return False