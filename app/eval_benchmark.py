"""
Batch Evaluation Script: Compare Chunking Strategies using LLM-as-a-Judge
Run: python -m app.eval_benchmark
"""
import json
from pathlib import Path
from colorama import Fore, Style, init
from app.main import SREIncidentAssistant

init(autoreset=True)

TEST_INCIDENTS = [
    "Pod is stuck in CrashLoopBackOff with exit code 137. What are the exact diagnostic and fix steps?",
    "We are seeing database connection pool exhaustion in production. What past postmortem precedents and remediation steps apply?",
    "How do we safely drain a Kubernetes node without violating PodDisruptionBudgets?",
    "What error budget policy actions are triggered when burn rate exceeds 14.4x in 1 hour?",
]


def run_benchmark():
    assistant = SREIncidentAssistant()
    results = []

    print(f"{Fore.CYAN}📊 Running SRE RAG Benchmark ({len(TEST_INCIDENTS)} queries)...{Style.RESET_ALL}\n")

    for q in TEST_INCIDENTS:
        res = assistant.query_with_eval(q)
        v = res["verdict"]
        results.append(
            {
                "question": q,
                "sources": res["sources"],
                "faithfulness": v.faithfulness_score,
                "actionability": v.actionability_score,
                "context_relevance": v.context_relevance_score,
                "hallucinated_commands": v.hallucinated_commands,
                "critique": v.critique,
            }
        )
        print(f"{Fore.YELLOW}Q:{Style.RESET_ALL} {q}")
        print(
            f"   Scores -> Faithfulness: {v.faithfulness_score}/5 | "
            f"Actionability: {v.actionability_score}/5 | "
            f"Relevance: {v.context_relevance_score}/5\n"
        )

    avg_faith = sum(r["faithfulness"] for r in results) / len(results)
    avg_act = sum(r["actionability"] for r in results) / len(results)
    avg_rel = sum(r["context_relevance"] for r in results) / len(results)

    print(f"{Fore.GREEN}{'='*55}")
    print(f"AVERAGE SCORES -> Faithfulness: {avg_faith:.2f} | Actionability: {avg_act:.2f} | Relevance: {avg_rel:.2f}")
    print(f"{'='*55}{Style.RESET_ALL}")

    out_path = Path("eval_report.json")
    out_path.write_text(json.dumps(results, indent=2))
    print(f"Saved detailed judge report to {out_path.resolve()}")


if __name__ == "__main__":
    run_benchmark()
