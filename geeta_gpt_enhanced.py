"""
GEETA-GPT - PERFORMANCE OPTIMIZED VERSION
Optimized for: 16GB RAM, i5 CPU, Integrated Graphics
Target: Detailed answers in 3-5 seconds
"""

import warnings
warnings.filterwarnings('ignore')

import os
os.environ['TOKENIZERS_PARALLELISM'] = 'false'  # Avoid tokenizer warnings

import sys
import logging
from pathlib import Path
from typing import List, Dict, Tuple
import pandas as pd
from bs4 import BeautifulSoup
from datetime import datetime

# LangChain imports
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_core.prompts import PromptTemplate
from langchain_community.llms import HuggingFacePipeline

# Transformers with optimization
from transformers import (
    AutoModelForSeq2SeqLM,
    AutoTokenizer,
    pipeline
)
import torch

# Import optimized configuration
try:
    from config import Config
except ImportError:
    print("Warning: config.py not found. Using default configuration.")
    
    # Define Config here to avoid circular import
    class Config:
        CSV_FILE_PATH = "modified_meaning.csv"
        COLUMN_NAME = "meaning"
        MODEL_NAME = "google/flan-t5-base"
        CHUNK_SIZE = 600
        CHUNK_OVERLAP = 100
        NUM_SIMILAR_DOCS = 3
        EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
        USE_MMR = True
        MMR_LAMBDA = 0.7
        MAX_NEW_TOKENS = 300
        TEMPERATURE = 0.75
        TOP_P = 0.92
        TOP_K = 40
        REPETITION_PENALTY = 1.2
        ENABLE_FAISS_CACHE = True
        FAISS_CACHE_PATH = Path("./cache/faiss_index")
        USE_QUANTIZATION = True
        LOW_CPU_MEM_USAGE = True
        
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
            if not Path(cls.CSV_FILE_PATH).exists():
                raise FileNotFoundError(f"CSV file not found: {cls.CSV_FILE_PATH}")
            Path("./cache").mkdir(exist_ok=True)
            return True
        
        @classmethod
        def print_config(cls):
            print("\n" + "="*70)
            print("GEETA-GPT OPTIMIZED CONFIGURATION")
            print("="*70)
            print(f"Model: {cls.MODEL_NAME}")
            print(f"Max Tokens: {cls.MAX_NEW_TOKENS}")
            print(f"Similar Docs: {cls.NUM_SIMILAR_DOCS}")
            print("="*70 + "\n")

# =============================
# LOGGING SETUP
# =============================
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# =============================
# OPTIMIZED DOCUMENT PROCESSOR
# =============================
class DocumentProcessor:
    """Fast document processing with caching"""
    
    @staticmethod
    def clean_html(html_content: str) -> str:
        """Extract plain text from HTML - optimized"""
        if not html_content or pd.isna(html_content):
            return ""
        soup = BeautifulSoup(html_content, 'html.parser')
        text = soup.get_text(separator=" ", strip=True)
        return " ".join(text.split())
    
    @staticmethod
    def load_csv(filepath: str, column: str, num_rows: int = None) -> List[Document]:
        """Load and process CSV - with progress indicator"""
        logger.info(f"Loading CSV from {filepath}")
        
        df = pd.read_csv(filepath, nrows=num_rows)
        logger.info(f"Loaded {len(df)} rows")
        
        if column not in df.columns:
            raise ValueError(f"Column '{column}' not found")
        
        documents = []
        total = len(df)
        
        for idx, row in df.iterrows():
            if idx % 100 == 0:
                print(f"  Processing: {idx}/{total}", end='\r')
            
            try:
                plain_text = DocumentProcessor.clean_html(str(row[column]))
                
                if plain_text and len(plain_text) > 50:
                    metadata = {"row_index": idx}
                    
                    # Add relevant metadata
                    for col in ['chapter', 'verse', 'sanskrit', 'transliteration']:
                        if col in df.columns and not pd.isna(row.get(col)):
                            metadata[col] = str(row[col])
                    
                    documents.append(Document(page_content=plain_text, metadata=metadata))
                    
            except Exception as e:
                continue
        
        print(f"  Processing: {total}/{total} - Done!")
        logger.info(f"Processed {len(documents)} valid documents")
        return documents


# =============================
# OPTIMIZED VECTOR STORE
# =============================
class VectorStoreManager:
    """Optimized vector store with smart caching"""
    
    def __init__(self, cache_path: Path = None):
        self.cache_path = cache_path
        self.faiss_index = None
        self.embedding_model = None
    
    def load_or_create(self, documents: List[Document], embedding_model_name: str) -> FAISS:
        """Load cached index or create new one - with progress"""
        
        # Load embedding model
        logger.info(f"Loading embedding model: {embedding_model_name}")
        
        device = 'cuda' if torch.cuda.is_available() else 'cpu'
        
        self.embedding_model = HuggingFaceEmbeddings(
            model_name=embedding_model_name,
            model_kwargs={
                'device': device,
                'trust_remote_code': True
            },
            encode_kwargs={
                'normalize_embeddings': True,  # Better similarity scores
                'batch_size': 32  # Process in batches
            }
        )
        
        # Try to load cache
        if self.cache_path and self.cache_path.exists():
            try:
                logger.info("Loading cached FAISS index...")
                self.faiss_index = FAISS.load_local(
                    str(self.cache_path),
                    self.embedding_model,
                    allow_dangerous_deserialization=True
                )
                logger.info("✓ Loaded cached index")
                return self.faiss_index
            except Exception as e:
                logger.warning(f"Cache load failed: {e}")
        
        # Create new index
        logger.info("Creating new FAISS index...")
        print("  Encoding documents (this takes time first run only)...")
        
        self.faiss_index = FAISS.from_documents(documents, self.embedding_model)
        
        # Save cache
        if self.cache_path:
            try:
                self.cache_path.parent.mkdir(parents=True, exist_ok=True)
                self.faiss_index.save_local(str(self.cache_path))
                logger.info(f"✓ Cached index saved")
            except Exception as e:
                logger.warning(f"Cache save failed: {e}")
        
        return self.faiss_index
    
    def search(self, query: str, k: int = 3, use_mmr: bool = True, lambda_mult: float = 0.7):
        """Fast search with MMR"""
        if use_mmr:
            return self.faiss_index.max_marginal_relevance_search(
                query, k=k, lambda_mult=lambda_mult, fetch_k=k*3
            )
        else:
            return self.faiss_index.similarity_search(query, k=k)


# =============================
# OPTIMIZED MODEL MANAGER
# =============================
class ModelManager:
    """Optimized model loading and inference"""
    
    def __init__(self, model_name: str, config: dict):
        self.model_name = model_name
        self.config = config
        self.pipe = None
        self.tokenizer = None
        
    def load(self):
        """Load model with optimizations"""
        logger.info(f"Loading model: {self.model_name}")
        
        # Determine device
        device = 0 if torch.cuda.is_available() else -1
        device_name = "GPU" if device == 0 else "CPU"
        logger.info(f"Using device: {device_name}")
        
        # Load tokenizer
        self.tokenizer = AutoTokenizer.from_pretrained(
            self.model_name,
            use_fast=True  # Use fast tokenizer
        )
        
        if self.tokenizer.pad_token is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token
        
        # Load model with optimizations
        model_kwargs = {
            'low_cpu_mem_usage': True,
            'trust_remote_code': True
        }
        
        # Use 8-bit quantization if enabled (reduces RAM usage)
        if self.config.get('use_quantization', True) and device == -1:
            logger.info("Using 8-bit quantization (saves RAM)")
            model_kwargs['load_in_8bit'] = True
        
        # CPU optimization
        if device == -1:
            model_kwargs['torch_dtype'] = torch.float32
        else:
            model_kwargs['torch_dtype'] = torch.float16
            model_kwargs['device_map'] = 'auto'
        
        model = AutoModelForSeq2SeqLM.from_pretrained(
            self.model_name,
            **model_kwargs
        )
        
        # Create optimized pipeline
        self.pipe = pipeline(
            "text2text-generation",
            model=model,
            tokenizer=self.tokenizer,
            device=device,
            max_new_tokens=self.config.get('max_new_tokens', 300),
            temperature=self.config.get('temperature', 0.75),
            top_p=self.config.get('top_p', 0.92),
            top_k=self.config.get('top_k', 40),
            repetition_penalty=self.config.get('repetition_penalty', 1.2),
            do_sample=True,
            num_beams=1,  # Faster than beam search
            early_stopping=False
        )
        
        logger.info("✓ Model loaded successfully")
    
    def generate(self, prompt: str) -> str:
        """Fast generation with error handling"""
        try:
            # Truncate very long prompts
            max_input_length = 512
            if len(self.tokenizer.encode(prompt)) > max_input_length:
                tokens = self.tokenizer.encode(prompt, truncation=True, max_length=max_input_length)
                prompt = self.tokenizer.decode(tokens)
            
            # Generate
            result = self.pipe(prompt, pad_token_id=self.tokenizer.pad_token_id)
            
            if isinstance(result, list) and len(result) > 0:
                return result[0].get('generated_text', '').strip()
            return str(result).strip()
            
        except Exception as e:
            logger.error(f"Generation error: {e}")
            return "I apologize, but I encountered an error generating a response. Please try again."


# =============================
# MAIN GEETA GPT CLASS
# =============================
class GeetaGPT:
    """Optimized main application"""
    
    def __init__(self, config_class=Config):
        self.config = config_class
        self.vector_store_manager = None
        self.model_manager = None
        self.prompt_template = None
        self.is_ready = False
        
    def initialize(self):
        """Initialize all components"""
        import time
        start_time = time.time()
        
        print("="*70)
        print("GEETA-GPT - PERFORMANCE OPTIMIZED")
        print("="*70)
        
        self.config.validate()
        self.config.print_config()
        
        # Step 1: Load documents
        print("\n[1/4] Loading documents...")
        processor = DocumentProcessor()
        documents = processor.load_csv(
            self.config.CSV_FILE_PATH,
            self.config.COLUMN_NAME,
            getattr(self.config, 'NUM_ROWS', None)
        )
        
        # Step 2: Chunk documents
        print("\n[2/4] Chunking documents...")
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.config.CHUNK_SIZE,
            chunk_overlap=self.config.CHUNK_OVERLAP,
            separators=["\n\n", "\n", ".", " "],
            length_function=len
        )
        chunked_docs = text_splitter.split_documents(documents)
        logger.info(f"Created {len(chunked_docs)} chunks")
        
        # Step 3: Create vector store
        print("\n[3/4] Creating vector database...")
        cache_path = self.config.FAISS_CACHE_PATH if self.config.ENABLE_FAISS_CACHE else None
        self.vector_store_manager = VectorStoreManager(cache_path)
        self.vector_store_manager.load_or_create(chunked_docs, self.config.EMBEDDING_MODEL)
        
        # Step 4: Load model
        print("\n[4/4] Loading language model...")
        model_config = {
            'max_new_tokens': self.config.MAX_NEW_TOKENS,
            'temperature': self.config.TEMPERATURE,
            'top_p': self.config.TOP_P,
            'top_k': self.config.TOP_K,
            'repetition_penalty': self.config.REPETITION_PENALTY,
            'use_quantization': self.config.USE_QUANTIZATION
        }
        self.model_manager = ModelManager(self.config.MODEL_NAME, model_config)
        self.model_manager.load()
        
        # Create prompt template
        self.prompt_template = PromptTemplate(
            template=self.config.ANSWER_TEMPLATE,
            input_variables=["context", "question"]
        )
        
        elapsed = time.time() - start_time
        print(f"\n✓ Initialization complete in {elapsed:.1f} seconds!")
        print("="*70 + "\n")
        
        self.is_ready = True
    
    def answer_question(self, question: str) -> Tuple[str, List[Document]]:
        """Answer question - optimized for speed and quality"""
        import time
        start = time.time()
        
        # Retrieve relevant documents
        docs = self.vector_store_manager.search(
            question,
            k=self.config.NUM_SIMILAR_DOCS,
            use_mmr=self.config.USE_MMR,
            lambda_mult=self.config.MMR_LAMBDA
        )
        
        if not docs:
            return "I couldn't find relevant passages in the Bhagavad Gita for this question.", []
        
        # Build context from documents
        context_parts = []
        for doc in docs:
            # Add metadata reference
            ref = ""
            if doc.metadata.get('chapter') and doc.metadata.get('verse'):
                ref = f"[{doc.metadata['chapter']}:{doc.metadata['verse']}] "
            
            # Limit each passage length for focused context
            content = doc.page_content[:400] if len(doc.page_content) > 400 else doc.page_content
            context_parts.append(f"{ref}{content}")
        
        context = "\n\n".join(context_parts)
        
        # Format prompt
        formatted_prompt = self.prompt_template.format(
            context=context,
            question=question
        )
        
        # Generate answer
        answer = self.model_manager.generate(formatted_prompt)
        
        # Ensure minimum quality
        if not answer or len(answer) < 30:
            answer = "Based on the Bhagavad Gita, this question relates to profound spiritual teachings that guide us toward self-realization and dharma."
        
        elapsed = time.time() - start
        logger.info(f"Answer generated in {elapsed:.2f}s")
        
        return answer, docs
    
    def run_interactive(self):
        """Interactive Q&A loop"""
        print("\nInteractive Mode")
        print("Commands: 'quit' to exit, 'help' for more options")
        print("="*70 + "\n")
        
        while True:
            try:
                question = input("\n🙏 Ask your question: ").strip()
                
                if not question:
                    continue
                
                if question.lower() in ['quit', 'exit', 'q']:
                    print("\n🙏 Thank you! Namaste!")
                    break
                
                if question.lower() == 'help':
                    print("\nCommands:")
                    print("  quit/exit - Exit the program")
                    print("  help - Show this message")
                    continue
                
                print("\n🔍 Searching...")
                answer, sources = self.answer_question(question)
                
                print("\n" + "="*70)
                print("📿 ANSWER:")
                print("="*70)
                print(answer)
                print("="*70)
                
                print(f"\n📚 Based on {len(sources)} passages from the Bhagavad Gita")
                
                # Show verse references
                refs = []
                for doc in sources:
                    if doc.metadata.get('chapter') and doc.metadata.get('verse'):
                        refs.append(f"{doc.metadata['chapter']}:{doc.metadata['verse']}")
                
                if refs:
                    print(f"📖 Verses: {', '.join(refs)}")
                
            except KeyboardInterrupt:
                print("\n\nType 'quit' to exit.")
            except Exception as e:
                logger.error(f"Error: {e}", exc_info=True)
                print(f"\n❌ Error: {e}")


# =============================
# MAIN
# =============================
def main():
    """Main entry point"""
    try:
        app = GeetaGPT(Config)
        app.initialize()
        
        if len(sys.argv) > 1:
            # Single question mode
            question = " ".join(sys.argv[1:])
            print(f"\nQuestion: {question}\n")
            answer, _ = app.answer_question(question)
            print(f"Answer: {answer}\n")
        else:
            # Interactive mode
            app.run_interactive()
        
    except KeyboardInterrupt:
        print("\n\nExiting...")
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()