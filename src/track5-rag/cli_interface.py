"""
Command-Line Interface for the Document RAG System.

This module provides the CLIInterface class that handles interactive user sessions,
query processing, and response formatting with proper Unicode support for Russian
and other international languages.
"""

import logging
import signal
import sys

from llm_manager import LLMManager
from models import QueryResponse
from vector_store import VectorStoreManager

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class CLIInterface:
    """
    Interactive command-line interface for the Document RAG System.
    
    Provides an interactive question-answer loop with proper Unicode support
    for Russian text input/output and formatted responses with source attribution.
    """
    
    def __init__(self, vector_store: VectorStoreManager, llm_manager: LLMManager,
                 similarity_threshold: float = 0.3, max_results: int = 5):
        """
        Initialize the CLI interface.
        
        Args:
            vector_store: Initialized VectorStoreManager instance
            llm_manager: Initialized LLMManager instance
            similarity_threshold: Minimum similarity score for relevant results
            max_results: Maximum number of chunks to retrieve for context
        """
        self.vector_store = vector_store
        self.llm_manager = llm_manager
        self.similarity_threshold = similarity_threshold
        self.max_results = max_results
        self.running = False
        
        # Setup signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
        
        logger.info("CLI Interface initialized")
    
    def _signal_handler(self, signum, frame):
        """Handle interrupt signals for graceful shutdown."""
        print("\n\nReceived interrupt signal. Shutting down gracefully...")
        self.running = False
    
    def start_interactive_session(self) -> None:
        """
        Start the interactive question-answer session.
        
        Provides a continuous loop for user queries with proper Unicode handling
        and formatted responses including source attribution.
        """
        self.running = True
        
        # Display welcome message
        self._display_welcome()
        
        # Main interaction loop
        while self.running:
            try:
                # Get user input with Unicode support
                query = self._get_user_input()
                
                if not query:
                    continue
                
                # Check for exit commands
                if self._is_exit_command(query):
                    break
                
                # Process the query
                print("\nSearching for relevant information...")
                response = self.process_query(query)
                
                # Display the response
                self._display_response(response)
                
            except KeyboardInterrupt:
                print("\n\nExiting...")
                break
            except EOFError:
                print("\n\nExiting...")
                break
            except Exception as e:
                logger.error(f"Error in interactive session: {e}")
                print(f"\nAn error occurred: {e}")
                print("Please try again or type 'exit' to quit.\n")
        
        self._display_goodbye()
    
    def process_query(self, query: str) -> QueryResponse:
        """
        Process a user query and generate a response.
        
        Args:
            query: User's question text
            
        Returns:
            QueryResponse with answer and source attribution
        """
        try:
            # Search for relevant document chunks
            relevant_chunks = self.vector_store.similarity_search(
                query=query,
                k=self.max_results,
                similarity_threshold=self.similarity_threshold
            )
            
            # Generate response based on whether relevant content was found
            if relevant_chunks:
                logger.info(f"Found {len(relevant_chunks)} relevant chunks for query")
                response = self.llm_manager.generate_response(query, relevant_chunks)
            else:
                logger.info("No relevant chunks found, using fallback response")
                response = self.llm_manager.generate_fallback_response(query)
            
            return response
            
        except Exception as e:
            logger.error(f"Error processing query: {e}")
            # Return error response
            return QueryResponse(
                answer=f"I apologize, but I encountered an error while processing your question: {str(e)}",
                sources=[],
                retrieved_chunks=[],
                is_from_rag=False,
                response_type="llm_fallback"
            )
    
    def _get_user_input(self) -> str:
        """
        Get user input with proper Unicode support for Russian text.
        
        Returns:
            User's input string, properly decoded for Unicode
        """
        try:
            # Ensure proper encoding for input/output
            sys.stdout.reconfigure(encoding='utf-8')
            sys.stdin.reconfigure(encoding='utf-8')
            
            # Get user input
            query = input("\n🤔 Ask a question (or 'exit' to quit): ").strip()
            
            # Ensure proper UTF-8 encoding
            if isinstance(query, bytes):
                query = query.decode('utf-8', errors='replace')
            
            return query
            
        except (UnicodeDecodeError, UnicodeEncodeError) as e:
            logger.warning(f"Unicode encoding issue with user input: {e}")
            print("Please ensure your terminal supports UTF-8 encoding for international characters.")
            return ""
        except Exception as e:
            logger.error(f"Error getting user input: {e}")
            return ""
    
    def _is_exit_command(self, query: str) -> bool:
        """Check if the query is an exit command."""
        exit_commands = ['exit', 'quit', 'q', 'bye', 'goodbye', 'выход', 'выйти']
        return query.lower() in exit_commands
    
    def _display_welcome(self) -> None:
        """Display welcome message and instructions."""
        print("\n" + "="*60)
        print("🔍 Document RAG System - Interactive Q&A")
        print("="*60)
        print()
        print("Welcome! I can answer questions based on your processed documents.")
        print("I support questions in multiple languages including Russian.")
        print()
        
        # Show collection info
        collection_info = self.vector_store.get_collection_info()
        if collection_info.get('status') == 'initialized':
            doc_count = collection_info.get('document_count', 0)
            print(f"📚 Knowledge base contains {doc_count} document chunks")
            print(f"🧠 Using embedding model: {collection_info.get('embedding_model', 'unknown')}")
        else:
            print("⚠️  Warning: Vector store not properly initialized")
        
        print()
        print("💡 Tips:")
        print("  • Ask specific questions about your documents")
        print("  • I'll show you which documents I used for my answers")
        print("  • Type 'exit', 'quit', or 'выход' to quit")
        print()
    
    def _display_response(self, response: QueryResponse) -> None:
        """
        Display a formatted response with source attribution.
        
        Args:
            response: QueryResponse object to display
        """
        print("\n" + "-"*50)
        
        if response.is_from_rag:
            print("📖 Answer based on your documents:")
        else:
            print("🤖 General answer (not from your documents):")
        
        print()
        
        # Display the answer with proper Unicode support
        try:
            # Ensure proper UTF-8 output
            sys.stdout.reconfigure(encoding='utf-8')
            print(response.answer)
        except (UnicodeEncodeError, UnicodeDecodeError) as e:
            logger.warning(f"Unicode encoding issue in response: {e}")
            # Fallback to ASCII-safe output
            print(response.answer.encode('ascii', errors='replace').decode('ascii'))
        
        # Display sources if available
        if response.is_from_rag and response.sources:
            print(f"\n📚 Sources ({len(response.sources)} documents):")
            for i, source in enumerate(response.sources, 1):
                print(f"  {i}. {source}")
            
            # Show similarity scores if available
            if response.retrieved_chunks:
                print(f"\n🎯 Relevance scores:")
                for i, chunk in enumerate(response.retrieved_chunks[:3], 1):  # Show top 3
                    score = chunk.metadata.get('similarity_score', 0)
                    print(f"  {i}. {score:.3f} - {chunk.get_source_info()}")
        
        elif not response.is_from_rag:
            print(f"\n💭 Note: This answer is based on general knowledge, not your documents.")
            print(f"   Try rephrasing your question or check if relevant documents are loaded.")
        
        print("-"*50)
    
    def _display_goodbye(self) -> None:
        """Display goodbye message."""
        print("\n" + "="*60)
        print("👋 Thank you for using the Document RAG System!")
        print("   Goodbye! / До свидания!")
        print("="*60)
    
    def display_system_info(self) -> None:
        """Display system information and statistics."""
        print("\n" + "="*60)
        print("📊 System Information")
        print("="*60)
        
        # Vector store info
        collection_info = self.vector_store.get_collection_info()
        print(f"\n🗄️  Vector Store:")
        print(f"   Status: {collection_info.get('status', 'unknown')}")
        print(f"   Collection: {collection_info.get('collection_name', 'unknown')}")
        print(f"   Document chunks: {collection_info.get('document_count', 0)}")
        print(f"   Embedding model: {collection_info.get('embedding_model', 'unknown')}")
        print(f"   Storage location: {collection_info.get('persist_directory', 'unknown')}")
        
        # LLM info
        print(f"\n🧠 Language Model:")
        print(f"   Model: {self.llm_manager.config.model_name}")
        print(f"   Temperature: {self.llm_manager.config.temperature}")
        print(f"   Max tokens: {self.llm_manager.config.max_output_tokens}")
        
        # Search settings
        print(f"\n🔍 Search Settings:")
        print(f"   Similarity threshold: {self.similarity_threshold}")
        print(f"   Max results: {self.max_results}")
        
        print("="*60)
    
    def test_system(self) -> bool:
        """
        Test system components and return overall health status.
        
        Returns:
            True if all components are working, False otherwise
        """
        print("\n🔧 Testing system components...")
        
        all_good = True
        
        # Test vector store
        try:
            collection_info = self.vector_store.get_collection_info()
            if collection_info.get('status') == 'initialized':
                print("✅ Vector store: OK")
            else:
                print("❌ Vector store: Not initialized")
                all_good = False
        except Exception as e:
            print(f"❌ Vector store: Error - {e}")
            all_good = False
        
        # Test LLM connection
        try:
            if self.llm_manager.test_connection():
                print("✅ LLM connection: OK")
            else:
                print("❌ LLM connection: Failed")
                all_good = False
        except Exception as e:
            print(f"❌ LLM connection: Error - {e}")
            all_good = False
        
        # Test with a simple query
        try:
            test_response = self.process_query("Hello, this is a test query.")
            if test_response and test_response.answer:
                print("✅ Query processing: OK")
            else:
                print("❌ Query processing: Failed")
                all_good = False
        except Exception as e:
            print(f"❌ Query processing: Error - {e}")
            all_good = False
        
        if all_good:
            print("\n🎉 All systems operational!")
        else:
            print("\n⚠️  Some components have issues. Check the logs for details.")
        
        return all_good