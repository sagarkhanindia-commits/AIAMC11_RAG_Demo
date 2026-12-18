"""
SRE Incident Runbook & Postmortem Assistant - Interactive Retrieval CLI with LLM-as-a-Judge
"""
import json
import yaml
from pathlib import Path
from dotenv import load_dotenv
from colorama import Fore, Style, init
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from app.llm_judge import SRELLMJudge, SREJudgeVerdict

init(autoreset=True)
load_dotenv()


class SREIncidentAssistant:
    def __init__(self, config_path: str = "config.yaml"):
        with open(config_path, "r") as f:
            self.config = yaml.safe_load(f)

        self.vectorstore_dir = Path(self.config["vectordb"]["persist_directory"])
        if not self.vectorstore_dir.exists():
            raise FileNotFoundError(
                f"FAISS index not found at {self.vectorstore_dir}. Run `python -m app.ingest` first."
            )

        print(f"{Fore.YELLOW}📥 Loading SRE Vector Database...{Style.RESET_ALL}")
        self.embeddings = HuggingFaceEmbeddings(
            model_name=self.config["embeddings"]["model_name"]
        )
        self.vectorstore = FAISS.load_local(
            str(self.vectorstore_dir),
            self.embeddings,
            allow_dangerous_deserialization=True,
        )
        self.retriever = self.vectorstore.as_retriever(
            search_kwargs={"k": self.config["retriever"]["top_k"]}
        )

        self.llm = ChatOpenAI(
            model=self.config["llm"]["model_name"],
            temperature=self.config["llm"]["temperature"],
        )

        # Initialize LLM-as-a-Judge if enabled
        self.judge_enabled = self.config.get("judge", {}).get("enabled", True)
        self.min_faithfulness = self.config.get("judge", {}).get("min_faithfulness_score", 4)
        self.judge = (
            SRELLMJudge(model_name=self.config["judge"]["model_name"])
            if self.judge_enabled
            else None
        )

        self.prompt = ChatPromptTemplate.from_template(
            """You are an On-Call Site Reliability Engineering (SRE) Incident Runbook & Postmortem Assistant.
Answer the engineer's query using ONLY the retrieved context below.

Strict Instructions:
1. Provide exact fix commands, config patches, and diagnostic steps from the runbooks/docs.
2. Reference past incident precedents and root causes if present in the postmortems.
3. Cite sources inline as [doc_type | source | p.page].
4. Never give generic advice. If the retrieved context lacks the specific fix, state what is missing.

Context:
{context}

Incident Query:
{question}

Response:"""
        )

        self.generation_chain = self.prompt | self.llm | StrOutputParser()

    @staticmethod
    def _format_docs(docs) -> str:
        return "\n\n---\n\n".join(
            f"[{d.metadata.get('doc_type', 'sre')} | {d.metadata.get('source', 'unknown')} | p.{d.metadata.get('page', 1)}]\n{d.page_content}"
            for d in docs
        )

    def query_with_eval(self, question: str) -> dict:
        """Retrieve context, generate SRE answer, and run LLM-as-a-Judge evaluation."""
        docs = self.retriever.invoke(question)
        formatted_context = self._format_docs(docs)

        answer = self.generation_chain.invoke(
            {"context": formatted_context, "question": question}
        )

        verdict: SREJudgeVerdict | None = None
        if self.judge:
            verdict = self.judge.evaluate(
                question=question,
                context=formatted_context,
                answer=answer,
            )

        return {
            "question": question,
            "answer": answer,
            "sources": [
                f"{d.metadata.get('source')} (p.{d.metadata.get('page')})" for d in docs
            ],
            "verdict": verdict,
        }

    def print_verdict(self, verdict: SREJudgeVerdict):
        """Display color-coded LLM-as-a-Judge audit box"""
        passed = (
            verdict.faithfulness_score >= self.min_faithfulness
            and not verdict.hallucinated_commands
        )
        border_color = Fore.GREEN if passed else Fore.RED
        status_label = "PASSED SRE AUDIT" if passed else "WARNING: LOW GROUNDEDNESS"

        print(f"\n{border_color}⚖️  LLM-AS-A-JUDGE AUDIT [{status_label}]{Style.RESET_ALL}")
        print(
            f"   • Faithfulness:      {verdict.faithfulness_score}/5\n"
            f"   • Actionability:     {verdict.actionability_score}/5\n"
            f"   • Context Relevance: {verdict.context_relevance_score}/5"
        )
        if verdict.hallucinated_commands:
            print(
                f"   {Fore.RED}• Unverified Commands: {', '.join(verdict.hallucinated_commands)}{Style.RESET_ALL}"
            )
        print(f"   • Judge Critique:    {verdict.critique}")


if __name__ == "__main__":
    assistant = SREIncidentAssistant()
    print(f"{Fore.GREEN}✅ SRE Incident Assistant Ready (LLM-as-a-Judge: {'ON' if assistant.judge_enabled else 'OFF'}). Type 'exit' to quit.{Style.RESET_ALL}\n")

    while True:
        user_query = input(f"{Fore.CYAN}🚨 Incident / Runbook Query > {Style.RESET_ALL}").strip()
        if user_query.lower() in {"exit", "quit"}:
            break
        if not user_query:
            continue

        print(f"\n{Fore.YELLOW}🔍 Searching runbooks, postmortems, & K8s docs...{Style.RESET_ALL}\n")
        result = assistant.query_with_eval(user_query)

        print(result["answer"])

        if result["verdict"]:
            assistant.print_verdict(result["verdict"])

        print(f"\n{Fore.CYAN}{'-'*60}{Style.RESET_ALL}\n")
