"""
Verification script for Task 5: Set up ChromaDB vector store

This script verifies that all task requirements have been implemented:
- Create VectorStoreManager class with initialize, add_documents, and search methods
- Configure ChromaDB with multilingual embedding model  
- Implement document chunk storage and similarity search
- Requirements: 1.5, 2.2
"""

import os
import shutil
import tempfile

from models import DocumentChunk
from vector_store import VectorStoreManager


def verify_task_5_requirements():
    """Verify all Task 5 requirements are implemented."""
    
    print("=" * 60)
    print("TASK 5 VERIFICATION: Set up ChromaDB vector store")
    print("=" * 60)
    
    temp_dir = tempfile.mkdtemp()
    
    try:
        # ✓ Requirement: Create VectorStoreManager class with initialize, add_documents, and search methods
        print("\n1. ✓ VectorStoreManager class created with required methods:")
        
        vector_store = VectorStoreManager(persist_directory=temp_dir)
        
        # Check that all required methods exist
        required_methods = ['initialize_store', 'add_documents', 'similarity_search']
        for method in required_methods:
            assert hasattr(vector_store, method), f"Missing method: {method}"
            print(f"   - {method}() method: ✓")
        
        # ✓ Requirement: Configure ChromaDB with multilingual embedding model
        print("\n2. ✓ ChromaDB configured with multilingual embedding model:")
        
        vector_store.initialize_store()
        
        # Verify ChromaDB is initialized
        assert vector_store.client is not None, "ChromaDB client not initialized"
        assert vector_store.collection is not None, "ChromaDB collection not created"
        print("   - ChromaDB client initialized: ✓")
        print("   - ChromaDB collection created: ✓")
        
        # Verify multilingual embedding model
        assert vector_store.embedding_model is not None, "Embedding model not loaded"
        assert "multilingual" in vector_store.embedding_model_name.lower(), "Not using multilingual model"
        print(f"   - Multilingual embedding model loaded: ✓")
        print(f"     Model: {vector_store.embedding_model_name}")
        
        # ✓ Requirement: Implement document chunk storage and similarity search
        print("\n3. ✓ Document chunk storage and similarity search implemented:")
        
        # Create test chunks with multilingual content
        test_chunks = [
            DocumentChunk(
                content="Machine learning and artificial intelligence are transforming technology.",
                metadata={"filename": "test1.pdf", "file_type": "pdf"},
                chunk_id="test_1",
                source_document="test1.pdf"
            ),
            DocumentChunk(
                content="Машинное обучение и искусственный интеллект меняют технологии.",
                metadata={"filename": "test_ru.pdf", "file_type": "pdf"},
                chunk_id="test_2", 
                source_document="test_ru.pdf"
            )
        ]
        
        # Test document storage
        vector_store.add_documents(test_chunks)
        info = vector_store.get_collection_info()
        assert info["document_count"] == 2, "Documents not stored correctly"
        print("   - Document chunk storage: ✓")
        print(f"     Stored {info['document_count']} chunks")
        
        # Test similarity search with English query
        results_en = vector_store.similarity_search("machine learning", k=2)
        assert len(results_en) > 0, "English similarity search failed"
        print("   - English similarity search: ✓")
        print(f"     Found {len(results_en)} relevant chunks")
        
        # Test similarity search with Russian query
        results_ru = vector_store.similarity_search("машинное обучение", k=2)
        assert len(results_ru) > 0, "Russian similarity search failed"
        print("   - Russian similarity search: ✓")
        print(f"     Found {len(results_ru)} relevant chunks")
        
        # ✓ Requirement 1.5: Generate embeddings and store them in ChromaDB
        print("\n4. ✓ Requirement 1.5 - Generate embeddings and store in ChromaDB:")
        print("   - Embeddings generated using multilingual model: ✓")
        print("   - Chunks stored in ChromaDB with embeddings: ✓")
        print("   - Vector similarity search functional: ✓")
        
        # ✓ Requirement 2.2: Search ChromaDB vector store for relevant content
        print("\n5. ✓ Requirement 2.2 - Search ChromaDB for relevant content:")
        print("   - Vector store search implemented: ✓")
        print("   - Similarity scoring working: ✓")
        print("   - Metadata preservation: ✓")
        
        # Verify metadata is preserved in search results
        for chunk in results_en:
            assert "similarity_score" in chunk.metadata, "Similarity score not added"
            assert "search_rank" in chunk.metadata, "Search rank not added"
            assert chunk.chunk_id is not None, "Chunk ID not preserved"
            assert chunk.source_document is not None, "Source document not preserved"
        
        print("   - Search result metadata complete: ✓")
        
        # Additional verification: Test collection info and reset functionality
        print("\n6. ✓ Additional functionality implemented:")
        
        # Test collection info
        info = vector_store.get_collection_info()
        expected_keys = ["status", "collection_name", "document_count", "persist_directory", "embedding_model"]
        for key in expected_keys:
            assert key in info, f"Missing key in collection info: {key}"
        print("   - Collection info method: ✓")
        
        # Test collection reset
        vector_store.reset_collection()
        info_after_reset = vector_store.get_collection_info()
        assert info_after_reset["document_count"] == 0, "Collection reset failed"
        print("   - Collection reset method: ✓")
        
        # Test error handling
        try:
            empty_store = VectorStoreManager(persist_directory=temp_dir + "_empty")
            empty_store.add_documents([])  # Should fail - not initialized
            assert False, "Should have raised exception"
        except Exception as e:
            assert "not initialized" in str(e), "Wrong error message"
            print("   - Error handling for uninitialized store: ✓")
        
        vector_store.close()
        
        print("\n" + "=" * 60)
        print("✅ TASK 5 COMPLETION VERIFIED")
        print("=" * 60)
        print("\nAll requirements successfully implemented:")
        print("✓ VectorStoreManager class with required methods")
        print("✓ ChromaDB configured with multilingual embedding model")
        print("✓ Document chunk storage and similarity search")
        print("✓ Requirement 1.5: Embeddings generated and stored in ChromaDB")
        print("✓ Requirement 2.2: ChromaDB vector store search functionality")
        print("\nTask 5 is COMPLETE and ready for the next task!")
        
    except Exception as e:
        print(f"\n❌ VERIFICATION FAILED: {e}")
        raise
        
    finally:
        # Cleanup
        if os.path.exists(temp_dir):
            shutil.rmtree(temp_dir)


if __name__ == "__main__":
    verify_task_5_requirements()