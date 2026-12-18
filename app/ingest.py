"""
Enhanced Document Ingestion Pipeline with Advanced Chunking Strategies
Project: SRE Incident Runbook & Postmortem Assistant
Supports: Token-based, Semantic, Agentic, and Recursive chunking
"""
import os
import sys
import yaml
from pathlib import Path
from typing import List
from dotenv import load_dotenv
from pypdf import PdfReader
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from tqdm import tqdm
from colorama import Fore, Style, init

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.chunking_strategies import AdvancedChunkingStrategies

# Initialize colorama for Windows
init(autoreset=True)

# Load environment variables
load_dotenv()


class DocumentIngestion:
    def __init__(self, config_path: str = "config.yaml", strategy: str = "semantic"):
        """
        Initialize the ingestion pipeline
        
        Args:
            config_path: Path to configuration file
            strategy: Chunking strategy to use
                     Options: token_based, semantic, agentic, recursive
        """
        print(f"{Fore.CYAN}🚀 Initializing SRE Document Ingestion Pipeline{Style.RESET_ALL}")
        print(f"{Fore.YELLOW}   Chunking Strategy: {strategy.upper()}{Style.RESET_ALL}\n")
        
        # Load configuration
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)
        
        # Setup paths (supports PDFs placed directly in data/pdfs or subfolders)
        self.pdf_dir = Path("data/pdfs")
        self.vectorstore_dir = Path(self.config['vectordb']['persist_directory'])
        
        # Initialize text splitter based on strategy
        self.strategy_name = strategy
        self.text_splitter = self._get_chunking_strategy(strategy)
        
        # Initialize embeddings (local model)
        print(f"{Fore.YELLOW}📥 Loading embedding model: {self.config['embeddings']['model_name']}{Style.RESET_ALL}")
        self.embeddings = HuggingFaceEmbeddings(
            model_name=self.config['embeddings']['model_name']
        )
        print(f"{Fore.GREEN}✅ Embedding model loaded{Style.RESET_ALL}\n")
    
    def _get_chunking_strategy(self, strategy: str):
        """Get the appropriate chunking strategy"""
        chunk_size = self.config['chunking']['chunk_size']
        chunk_overlap = self.config['chunking']['chunk_overlap']
        
        # Lazy construction: only build the selected strategy
        # (agentic needs an OpenAI key, so it must not be created unless chosen)
        strategies = {
            "token_based": lambda: AdvancedChunkingStrategies.token_based_with_overlap(
                chunk_size=512,
                chunk_overlap=128
            ),
            "semantic": lambda: AdvancedChunkingStrategies.semantic_chunking(
                chunk_size=chunk_size,
                chunk_overlap=chunk_overlap
            ),
            "agentic": lambda: AdvancedChunkingStrategies.agentic_chunking(
                max_chunk_size=1500,
                overlap=200
            ),
            "recursive": lambda: AdvancedChunkingStrategies.recursive_chunking(
                chunk_size=chunk_size,
                chunk_overlap=chunk_overlap
            )
        }

        if strategy not in strategies:
            print(f"{Fore.YELLOW}⚠️  Unknown strategy '{strategy}', using 'semantic'{Style.RESET_ALL}")
            return strategies["semantic"]()

        return strategies[strategy]()

    @staticmethod
    def _classify_sre_doc(filename: str) -> str:
        """Tag document type based on filename conventions"""
        name = filename.lower()
        if "postmortem" in name or "incident" in name or "rca" in name:
            return "postmortem"
        if "runbook" in name or "playbook" in name or "oncall" in name:
            return "runbook"
        if "k8s" in name or "kubernetes" in name:
            return "kubernetes_docs"
        if "sre" in name or "google" in name:
            return "google_sre_book"
        return "sre_reference"
    
    def load_pdfs(self) -> List[Document]:
        """Load all SRE PDF files from the data/pdfs directory (including subfolders)"""
        documents = []
        self.pdf_dir.mkdir(parents=True, exist_ok=True)
        pdf_files = list(self.pdf_dir.rglob("*.pdf"))
        
        if not pdf_files:
            print(f"{Fore.RED}❌ No PDF files found in {self.pdf_dir}{Style.RESET_ALL}")
            print(f"{Fore.YELLOW}💡 Add Postmortems, Runbooks, Google SRE Book, & K8s PDFs to: {self.pdf_dir.absolute()}{Style.RESET_ALL}")
            return documents
        
        print(f"{Fore.CYAN}📚 Found {len(pdf_files)} SRE PDF files{Style.RESET_ALL}\n")
        
        for pdf_path in tqdm(pdf_files, desc="Loading SRE PDFs", colour="green"):
            try:
                reader = PdfReader(pdf_path)
                doc_type = self._classify_sre_doc(pdf_path.name)
                
                for page_num, page in enumerate(reader.pages, start=1):
                    text = page.extract_text()
                    
                    if text and text.strip():  # Only add non-empty pages
                        doc = Document(
                            page_content=text,
                            metadata={
                                "source": pdf_path.name,
                                "doc_type": doc_type,
                                "page": page_num,
                                "total_pages": len(reader.pages)
                            }
                        )
                        documents.append(doc)
            
            except Exception as e:
                print(f"{Fore.RED}❌ Error loading {pdf_path.name}: {e}{Style.RESET_ALL}")
        
        print(f"\n{Fore.GREEN}✅ Loaded {len(documents)} pages from {len(pdf_files)} PDFs{Style.RESET_ALL}\n")
        return documents
    
    def chunk_documents(self, documents: List[Document]) -> List[Document]:
        """Split documents into chunks"""
        print(f"{Fore.CYAN}✂️  Chunking documents with {self.strategy_name.upper()} strategy...{Style.RESET_ALL}")
        
        if self.strategy_name == "agentic":
            print(f"{Fore.YELLOW}   ⚠️  Agentic chunking uses LLM - this may take longer and use API credits{Style.RESET_ALL}")
        
        chunks = self.text_splitter.split_documents(documents)
        
        print(f"{Fore.GREEN}✅ Created {len(chunks)} chunks{Style.RESET_ALL}")
        chunk_sizes = [len(c.page_content) for c in chunks]
        print(f"{Fore.YELLOW}   Avg chunk size: ~{sum(chunk_sizes) // len(chunk_sizes)} characters{Style.RESET_ALL}")
        print(f"{Fore.YELLOW}   Min chunk size: {min(chunk_sizes)} characters{Style.RESET_ALL}")
        print(f"{Fore.YELLOW}   Max chunk size: {max(chunk_sizes)} characters{Style.RESET_ALL}\n")
        
        return chunks
    
    def create_vectorstore(self, chunks: List[Document]):
        """Create and persist FAISS vectorstore"""
        print(f"{Fore.CYAN}🗄️  Creating vector database...{Style.RESET_ALL}")

        self.vectorstore_dir.parent.mkdir(parents=True, exist_ok=True)

        # Create FAISS vectorstore
        vectorstore = FAISS.from_documents(
            documents=chunks,
            embedding=self.embeddings
        )
        vectorstore.save_local(str(self.vectorstore_dir))

        print(f"{Fore.GREEN}✅ Vector database created{Style.RESET_ALL}")
        print(f"{Fore.YELLOW}   Location: {self.vectorstore_dir.absolute()}{Style.RESET_ALL}")
        print(f"{Fore.YELLOW}   Total vectors: {len(chunks)}{Style.RESET_ALL}\n")

        return vectorstore
    
    def run(self):
        """Run the complete ingestion pipeline"""
        print(f"{Fore.CYAN}{'='*60}{Style.RESET_ALL}")
        print(f"{Fore.CYAN}🛠️  SRE INCIDENT & POSTMORTEM ASSISTANT - INGESTION{Style.RESET_ALL}")
        print(f"{Fore.CYAN}{'='*60}{Style.RESET_ALL}\n")
        
        # Step 1: Load PDFs
        documents = self.load_pdfs()
        if not documents:
            return
        
        # Step 2: Chunk documents
        chunks = self.chunk_documents(documents)
        
        # Step 3: Create vectorstore
        vectorstore = self.create_vectorstore(chunks)
        
        print(f"{Fore.GREEN}{'='*60}{Style.RESET_ALL}")
        print(f"{Fore.GREEN}🎉 INGESTION COMPLETE!{Style.RESET_ALL}")
        print(f"{Fore.GREEN}{'='*60}{Style.RESET_ALL}\n")
        
        # Show summary
        print(f"{Fore.CYAN}📊 Summary:{Style.RESET_ALL}")
        print(f"   • Strategy used: {self.strategy_name.upper()}")
        print(f"   • PDFs processed: {len(set(d.metadata['source'] for d in documents))}")
        print(f"   • Pages loaded: {len(documents)}")
        print(f"   • Chunks created: {len(chunks)}")
        print(f"   • Vectors stored: {len(chunks)}")
        print(f"\n{Fore.YELLOW}🚀 Ready to answer incident queries! Run: python -m app.main{Style.RESET_ALL}\n")


if __name__ == "__main__":
    # Get strategy from command line argument
    strategy = sys.argv[1] if len(sys.argv) > 1 else "semantic"
    
    ingestion = DocumentIngestion(strategy=strategy)
    ingestion.run()
