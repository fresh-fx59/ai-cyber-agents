"""
Document RAG System - Main Entry Point

This is the main entry point for the Document RAG System that processes
Excel and PDF files to create a searchable knowledge base using ChromaDB
and Google Gemini for response generation.

The system coordinates the full pipeline:
1. Load and process documents from the documents directory
2. Store document chunks in ChromaDB vector store
3. Start interactive CLI for question-answering
"""

import logging
import os
import sys
from pathlib import Path

from cli_interface import CLIInterface
from llm_manager import LLMManager, LLMConfig
# Import core components
from processors import DocumentProcessor
from vector_store import VectorStoreManager

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class DocumentRAGSystem:
    """
    Main coordinator class for the Document RAG System.
    
    Orchestrates the full pipeline from document processing to interactive Q&A.
    """
    
    def __init__(self, documents_dir: str = "./documents", 
                 chroma_db_dir: str = "./chroma_db",
                 chunk_size: int = 1000, chunk_overlap: int = 200):
        """
        Initialize the Document RAG System.
        
        Args:
            documents_dir: Directory containing documents to process
            chroma_db_dir: Directory for ChromaDB persistence
            chunk_size: Size of text chunks for embedding
            chunk_overlap: Overlap between chunks
        """
        self.documents_dir = Path(documents_dir)
        self.chroma_db_dir = chroma_db_dir
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        
        # Initialize components
        self.document_processor = None
        self.vector_store = None
        self.llm_manager = None
        self.cli_interface = None
        
        logger.info(f"DocumentRAGSystem initialized with documents_dir: {documents_dir}")
    
    def initialize_components(self) -> bool:
        """
        Initialize all system components.
        
        Returns:
            True if all components initialized successfully, False otherwise
        """
        try:
            print("🔧 Initializing system components...")
            
            # Initialize document processor
            print("  📄 Initializing document processor...")
            self.document_processor = DocumentProcessor(
                chunk_size=self.chunk_size,
                chunk_overlap=self.chunk_overlap
            )
            print("  ✅ Document processor ready")
            
            # Initialize vector store
            print("  🗄️  Initializing vector store...")
            self.vector_store = VectorStoreManager(
                persist_directory=self.chroma_db_dir,
                embedding_model="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
            )
            self.vector_store.initialize_store()
            print("  ✅ Vector store ready")
            
            # Initialize LLM manager
            print("  🧠 Initializing LLM manager...")
            llm_config = LLMConfig(
                model_name="gemini-1.5-flash",
                temperature=0.7,
                max_output_tokens=2048
            )
            self.llm_manager = LLMManager(config=llm_config)
            
            # Test LLM connection
            if not self.llm_manager.test_connection():
                print("  ❌ LLM connection failed. Please check your GOOGLE_API_KEY.")
                return False
            print("  ✅ LLM manager ready")
            
            # Initialize CLI interface
            print("  💬 Initializing CLI interface...")
            self.cli_interface = CLIInterface(
                vector_store=self.vector_store,
                llm_manager=self.llm_manager,
                similarity_threshold=0.3,
                max_results=5
            )
            print("  ✅ CLI interface ready")
            
            print("🎉 All components initialized successfully!")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize components: {e}")
            print(f"❌ Initialization failed: {e}")
            return False
    
    def setup_documents_directory(self) -> bool:
        """
        Ensure documents directory exists and contains files.
        
        Returns:
            True if directory is ready, False otherwise
        """
        if not self.documents_dir.exists():
            print(f"📁 Creating documents directory: {self.documents_dir}")
            self.documents_dir.mkdir(parents=True, exist_ok=True)
            print(f"📝 Please add .xlsx or .pdf files to {self.documents_dir} and run again.")
            return False
        
        # Check for supported files
        supported_extensions = ['.pdf', '.xlsx', '.xls']
        found_files = []
        
        for ext in supported_extensions:
            found_files.extend(list(self.documents_dir.glob(f"*{ext}")))
            found_files.extend(list(self.documents_dir.glob(f"**/*{ext}")))
        
        if not found_files:
            print(f"📝 No supported documents found in {self.documents_dir}")
            print(f"   Supported file types: {', '.join(supported_extensions)}")
            print(f"   Please add some documents and run again.")
            return False
        
        print(f"📚 Found {len(found_files)} documents in {self.documents_dir}")
        return True
    
    def process_and_store_documents(self) -> bool:
        """
        Process documents and store them in the vector database.
        
        Returns:
            True if processing successful, False otherwise
        """
        try:
            print("\n📖 Processing documents...")
            
            # Process all documents in the directory
            chunks = self.document_processor.process_documents(str(self.documents_dir))
            
            if not chunks:
                print("❌ No document chunks were created")
                return False
            
            # Show processing statistics
            stats = self.document_processor.get_processing_stats(chunks)
            print(f"\n📊 Processing Statistics:")
            print(f"   Total chunks: {stats['total_chunks']}")
            print(f"   Total characters: {stats['total_characters']:,}")
            print(f"   Unique documents: {stats['unique_documents']}")
            print(f"   File types: {stats['file_types']}")
            print(f"   Average chunk size: {stats['average_chunk_size']:.1f} chars")
            
            # Store chunks in vector database
            print(f"\n🔍 Storing chunks in vector database...")
            self.vector_store.add_documents(chunks)
            
            # Verify storage
            collection_info = self.vector_store.get_collection_info()
            stored_count = collection_info.get('document_count', 0)
            print(f"✅ Successfully stored {stored_count} chunks in vector database")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to process and store documents: {e}")
            print(f"❌ Document processing failed: {e}")
            return False
    
    def start_interactive_session(self) -> None:
        """Start the interactive CLI session."""
        print("\n🚀 Starting interactive session...")
        self.cli_interface.start_interactive_session()
    
    def run(self) -> None:
        """
        Run the complete Document RAG System pipeline.
        
        This is the main method that coordinates:
        1. Component initialization
        2. Document directory setup
        3. Document processing and storage
        4. Interactive CLI session
        """
        print("🔍 Document RAG System")
        print("=" * 50)
        print("Processing documents and starting interactive Q&A session")
        print("=" * 50)
        
        # Step 1: Initialize components
        if not self.initialize_components():
            print("❌ System initialization failed. Exiting.")
            sys.exit(1)
        
        # Step 2: Setup documents directory
        if not self.setup_documents_directory():
            print("❌ Documents directory not ready. Exiting.")
            sys.exit(1)
        
        # Step 3: Check if we need to process documents
        collection_info = self.vector_store.get_collection_info()
        existing_count = collection_info.get('document_count', 0)
        
        if existing_count > 0:
            print(f"\n📚 Found existing knowledge base with {existing_count} chunks")
            response = input("Do you want to reprocess documents? (y/N): ").strip().lower()
            
            if response in ['y', 'yes', 'да']:
                print("🔄 Clearing existing data and reprocessing...")
                self.vector_store.reset_collection()
                if not self.process_and_store_documents():
                    print("❌ Document processing failed. Exiting.")
                    sys.exit(1)
            else:
                print("✅ Using existing knowledge base")
        else:
            # Process documents for the first time
            if not self.process_and_store_documents():
                print("❌ Document processing failed. Exiting.")
                sys.exit(1)
        
        # Step 4: Start interactive session
        self.start_interactive_session()


def demo_document_processing():
    """Demonstrate document processing functionality."""
    print("Document Processing Demo")
    print("-" * 30)
    
    # Check if documents directory exists
    docs_dir = Path("./documents")
    if not docs_dir.exists():
        print(f"Creating documents directory: {docs_dir}")
        docs_dir.mkdir(exist_ok=True)
        print("Please add some .xlsx or .pdf files to the documents/ directory and run again.")
        return
    
    # Initialize document processor
    processor = DocumentProcessor(chunk_size=1000, chunk_overlap=200)
    print(f"✓ DocumentProcessor initialized")
    
    # Scan for documents
    try:
        found_files = processor.scan_directory(str(docs_dir))
        if not found_files:
            print(f"No supported documents found in {docs_dir}")
            print("Supported file types: .xlsx, .pdf")
            return
        
        print(f"Found {len(found_files)} documents:")
        for file_path in found_files:
            print(f"  - {Path(file_path).name}")
        
        # Process all documents
        print(f"\nProcessing documents...")
        chunks = processor.process_documents(str(docs_dir))
        
        # Show statistics
        stats = processor.get_processing_stats(chunks)
        print(f"\nProcessing Results:")
        print(f"  - Total chunks: {stats['total_chunks']}")
        print(f"  - Total characters: {stats['total_characters']}")
        print(f"  - Unique documents: {stats['unique_documents']}")
        print(f"  - File types: {stats['file_types']}")
        print(f"  - Average chunk size: {stats['average_chunk_size']}")
        
        # Show sample chunks
        if chunks:
            print(f"\nSample chunks:")
            for i, chunk in enumerate(chunks[:3]):
                print(f"  Chunk {i+1}: {chunk.get_source_info()}")
                print(f"    Size: {len(chunk.content)} chars")
                print(f"    Preview: {chunk.content[:80]}...")
                print()
        
    except Exception as e:
        print(f"Error processing documents: {e}")


def show_help():
    """Show help information."""
    print("Document RAG System - Help")
    print("=" * 30)
    print()
    print("Usage: python main.py [options]")
    print()
    print("Options:")
    print("  --demo          Run document processing demo")
    print("  --help, -h      Show this help message")
    print("  --info          Show system information")
    print("  --test          Test system components")
    print()
    print("Environment Variables:")
    print("  GOOGLE_API_KEY  Required: Your Google AI Studio API key")
    print()
    print("Default behavior:")
    print("  - Processes documents from ./documents directory")
    print("  - Stores embeddings in ./chroma_db directory")
    print("  - Starts interactive Q&A session")


def main():
    """Main entry point for the Document RAG System."""
    # Check command line arguments
    if len(sys.argv) > 1:
        arg = sys.argv[1].lower()
        
        if arg in ['--help', '-h']:
            show_help()
            return
        elif arg == '--demo':
            demo_document_processing()
            return
        elif arg == '--info':
            # Show system info without starting full system
            system = DocumentRAGSystem()
            if system.initialize_components():
                system.cli_interface.display_system_info()
            return
        elif arg == '--test':
            # Test system components
            system = DocumentRAGSystem()
            if system.initialize_components():
                system.cli_interface.test_system()
            return
    
    # Check for required environment variables
    if not os.getenv('GOOGLE_API_KEY'):
        print("❌ Error: GOOGLE_API_KEY environment variable is required")
        print("   Please set it with your Google AI Studio API key:")
        print("   export GOOGLE_API_KEY='your-api-key-here'")
        print()
        print("   Get your API key from: https://makersuite.google.com/app/apikey")
        sys.exit(1)
    
    # Run the main system
    try:
        system = DocumentRAGSystem()
        system.run()
    except KeyboardInterrupt:
        print("\n\n👋 Goodbye!")
    except Exception as e:
        logger.error(f"System error: {e}")
        print(f"❌ System error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()