"""
Example usage of LLM Manager for Google Gemini integration.

This script demonstrates how to use the LLMManager class for both
RAG-based responses and fallback responses.

To run this example:
1. Set your GOOGLE_API_KEY environment variable
2. Run: python example_llm_usage.py
"""

import os

from llm_manager import LLMManager, LLMConfig
from models import DocumentChunk


def main():
    """Demonstrate LLM Manager usage."""
    
    # Check if API key is set
    if not os.getenv('GOOGLE_API_KEY'):
        print("Please set the GOOGLE_API_KEY environment variable with your Google AI Studio API key.")
        print("You can get one at: https://makersuite.google.com/app/apikey")
        return
    
    print("🤖 LLM Manager Example")
    print("=" * 50)
    
    try:
        # Initialize LLM Manager with default config
        print("Initializing LLM Manager...")
        llm_manager = LLMManager()
        
        # Test connection
        print("Testing connection to Google Gemini API...")
        if llm_manager.test_connection():
            print("✅ Connection successful!")
        else:
            print("❌ Connection failed!")
            return
        
        # Create sample document chunks (English and Russian)
        sample_chunks = [
            DocumentChunk(
                content="Python is a high-level programming language known for its simplicity and readability. It was created by Guido van Rossum and first released in 1991.",
                metadata={'filename': 'python_guide.pdf', 'page_number': 1},
                chunk_id="chunk_1",
                source_document="python_guide.pdf"
            ),
            DocumentChunk(
                content="Python поддерживает множественное наследование и имеет обширную стандартную библиотеку. Язык широко используется в веб-разработке, науке о данных и машинном обучении.",
                metadata={'filename': 'python_руководство.pdf', 'page_number': 2},
                chunk_id="chunk_2",
                source_document="python_руководство.pdf"
            ),
            DocumentChunk(
                content="Machine learning algorithms can be categorized into supervised, unsupervised, and reinforcement learning. Each category serves different purposes in data analysis.",
                metadata={'filename': 'ml_basics.xlsx', 'sheet_name': 'Overview'},
                chunk_id="chunk_3",
                source_document="ml_basics.xlsx"
            )
        ]
        
        print("\n📚 Sample Document Chunks Created:")
        for i, chunk in enumerate(sample_chunks, 1):
            print(f"{i}. {chunk.get_source_info()}: {chunk.get_preview(60)}")
        
        # Example 1: RAG-based response with context
        print("\n🔍 Example 1: RAG-based Response")
        print("-" * 30)
        
        query1 = "What is Python and what is it used for?"
        print(f"Query: {query1}")
        
        # Filter relevant chunks for Python question
        python_chunks = [chunk for chunk in sample_chunks if 'python' in chunk.content.lower()]
        
        response1 = llm_manager.generate_response(query1, python_chunks)
        print(f"\nResponse Type: {response1.response_type}")
        print(f"Answer: {response1.answer}")
        print(f"Sources: {', '.join(response1.sources)}")
        
        # Example 2: RAG-based response with Russian query
        print("\n🔍 Example 2: Russian Query with RAG")
        print("-" * 30)
        
        query2 = "Что такое Python и для чего он используется?"
        print(f"Query: {query2}")
        
        response2 = llm_manager.generate_response(query2, python_chunks)
        print(f"\nResponse Type: {response2.response_type}")
        print(f"Answer: {response2.answer}")
        print(f"Sources: {', '.join(response2.sources)}")
        
        # Example 3: Fallback response (no relevant context)
        print("\n🔍 Example 3: Fallback Response")
        print("-" * 30)
        
        query3 = "What is quantum computing?"
        print(f"Query: {query3}")
        
        response3 = llm_manager.generate_fallback_response(query3)
        print(f"\nResponse Type: {response3.response_type}")
        print(f"Answer: {response3.answer}")
        print(f"Sources: {response3.sources if response3.sources else 'None (fallback response)'}")
        
        # Example 4: Context formatting demonstration
        print("\n📝 Example 4: Context Formatting")
        print("-" * 30)
        
        formatted_context = llm_manager.format_context(sample_chunks)
        print("Formatted context for LLM:")
        print(formatted_context[:300] + "..." if len(formatted_context) > 300 else formatted_context)
        
        # Example 5: Custom configuration
        print("\n⚙️ Example 5: Custom Configuration")
        print("-" * 30)
        
        custom_config = LLMConfig(
            model_name="gemini-1.5-flash",
            temperature=0.3,  # More deterministic
            max_output_tokens=1024
        )
        
        custom_llm = LLMManager(config=custom_config)
        print(f"Custom config - Model: {custom_config.model_name}, Temperature: {custom_config.temperature}")
        
        query4 = "Explain machine learning briefly."
        ml_chunks = [chunk for chunk in sample_chunks if 'machine learning' in chunk.content.lower()]
        
        response4 = custom_llm.generate_response(query4, ml_chunks)
        print(f"\nAnswer: {response4.answer}")
        
        print("\n✅ All examples completed successfully!")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        print("Make sure your GOOGLE_API_KEY is valid and you have internet connection.")


if __name__ == "__main__":
    main()