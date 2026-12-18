"""
Advanced Chunking Strategies for SRE Incident Runbooks & Postmortems
Supports: Token-based, Semantic, Agentic, and Recursive chunking
"""
import os
from typing import List
from langchain_core.documents import Document
from langchain_text_splitters import (
    RecursiveCharacterTextSplitter,
    TokenTextSplitter,
)
from langchain_experimental.text_splitter import SemanticChunker
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate


class _AgenticSplitterWrapper:
    """Uses an LLM to split SRE documents into self-contained incident/fix blocks."""

    def __init__(self, max_chunk_size: int = 1500, overlap: int = 200):
        self.llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
        self.pre_splitter = RecursiveCharacterTextSplitter(
            chunk_size=max_chunk_size * 2,
            chunk_overlap=overlap,
        )
        self.prompt = ChatPromptTemplate.from_template(
            """Split the following SRE documentation into standalone, self-contained sections 
(e.g., Incident Summary, Root Cause, Diagnostic Commands, Fix Steps, Postmortem Lessons).
Keep CLI commands and code blocks intact. Separate each section with '---SPLIT---'.

Text:
{text}"""
        )

    def split_documents(self, documents: List[Document]) -> List[Document]:
        final_chunks = []
        rough_docs = self.pre_splitter.split_documents(documents)
        chain = self.prompt | self.llm

        for doc in rough_docs:
            response = chain.invoke({"text": doc.page_content}).content
            parts = [p.strip() for p in response.split("---SPLIT---") if p.strip()]
            for part in parts:
                final_chunks.append(
                    Document(page_content=part, metadata=doc.metadata.copy())
                )
        return final_chunks


class AdvancedChunkingStrategies:
    @staticmethod
    def token_based_with_overlap(chunk_size: int = 512, chunk_overlap: int = 128):
        return TokenTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        )

    @staticmethod
    def semantic_chunking(chunk_size: int = 1000, chunk_overlap: int = 200):
        embeddings = HuggingFaceEmbeddings(model_name="BAAI/bge-small-en-v1.5")
        return SemanticChunker(
            embeddings=embeddings,
            breakpoint_threshold_type="percentile",
        )

    @staticmethod
    def agentic_chunking(max_chunk_size: int = 1500, overlap: int = 200):
        if not os.getenv("OPENAI_API_KEY"):
            raise ValueError("OPENAI_API_KEY is required when using the 'agentic' strategy.")
        return _AgenticSplitterWrapper(max_chunk_size=max_chunk_size, overlap=overlap)

    @staticmethod
    def recursive_chunking(chunk_size: int = 1000, chunk_overlap: int = 200):
        return RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=["\n## ", "\n### ", "\n```", "\n\n", "\n", " ", ""],
        )
