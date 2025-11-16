"""
Configuration for Geeta-GPT
Optimized for Windows with 16GB RAM, i5 CPU
"""

from pathlib import Path

class Config:
    # Data configuration
    CSV_FILE_PATH = "modified_meaning.csv"
    COLUMN_NAME = "meaning"
    
    # Model configuration
    MODEL_NAME = "google/flan-t5-base"  # Lightweight model for CPU
    
    # Text processing
    CHUNK_SIZE = 600
    CHUNK_OVERLAP = 100
    NUM_SIMILAR_DOCS = 3
    
    # Embedding model
    EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
    
    # Retrieval settings
    USE_MMR = True  # Maximum Marginal Relevance for diverse results
    MMR_LAMBDA = 0.7
    
    # Generation settings
    MAX_NEW_TOKENS = 300
    TEMPERATURE = 0.75
    TOP_P = 0.92
    TOP_K = 40
    REPETITION_PENALTY = 1.2
    
    # Performance settings
    ENABLE_FAISS_CACHE = True
    FAISS_CACHE_PATH = Path("./cache/faiss_index")
    USE_QUANTIZATION = False  # Set to False to avoid bitsandbytes issues on Windows
    LOW_CPU_MEM_USAGE = True
    
    # Prompt template
    ANSWER_TEMPLATE = """You are a wise teacher of the Bhagavad Gita. Provide a clear, detailed answer based on the sacred text.

Context from the Bhagavad Gita:
{context}

Question: {question}

Instructions:
- Give a comprehensive answer (250-300 words)
- Explain key concepts clearly
- Reference specific verses when available
- Make it practical and relatable
- Use simple, accessible language

Answer:"""
    
    @classmethod
    def validate(cls):
        """Validate configuration"""
        if not Path(cls.CSV_FILE_PATH).exists():
            raise FileNotFoundError(f"CSV file not found: {cls.CSV_FILE_PATH}")
        Path("./cache").mkdir(exist_ok=True)
        return True
    
    @classmethod
    def print_config(cls):
        """Print current configuration"""
        print("\n" + "="*70)
        print("GEETA-GPT CONFIGURATION")
        print("="*70)
        print(f"Model: {cls.MODEL_NAME}")
        print(f"Max Tokens: {cls.MAX_NEW_TOKENS}")
        print(f"Similar Docs: {cls.NUM_SIMILAR_DOCS}")
        print(f"Use Quantization: {cls.USE_QUANTIZATION}")
        print(f"Cache Enabled: {cls.ENABLE_FAISS_CACHE}")
        print("="*70 + "\n")