"""
LLM-as-a-Judge Evaluator for SRE Incident Runbook & Postmortem Assistant
Evaluates:
1. Faithfulness (No hallucinated CLI commands/flags outside retrieved context)
2. Actionability (Specific fix steps & past-incident precedents vs generic advice)
3. Context Relevance (Quality of retrieved runbook/postmortem chunks)
"""
from typing import List
from pydantic import BaseModel, Field
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate


class SREJudgeVerdict(BaseModel):
    faithfulness_score: int = Field(
        ...,
        ge=1,
        le=5,
        description="1-5 score. 5 = Every command, config flag, and incident detail is strictly supported by the retrieved context. 1 = Hallucinated commands or unsupported claims."
    )
    actionability_score: int = Field(
        ...,
        ge=1,
        le=5,
        description="1-5 score. 5 = Provides concrete CLI fix steps, diagnostic commands, or exact past-incident precedents. 1 = Generic, vague advice."
    )
    context_relevance_score: int = Field(
        ...,
        ge=1,
        le=5,
        description="1-5 score. 5 = Retrieved chunks directly address the incident query. 1 = Retrieved chunks are irrelevant."
    )
    hallucinated_commands: List[str] = Field(
        default_factory=list,
        description="List any CLI commands, flags, or claims in the answer that do NOT appear in the retrieved context. Empty if fully grounded."
    )
    critique: str = Field(
        ...,
        description="Brief 1-2 sentence SRE audit explaining the scores and any missing runbook steps."
    )


class SRELLMJudge:
    def __init__(self, model_name: str = "gpt-4o-mini"):
        llm = ChatOpenAI(model=model_name, temperature=0.0)
        self.structured_judge = llm.with_structured_output(SREJudgeVerdict)

        self.prompt = ChatPromptTemplate.from_template(
            """You are a Principal Site Reliability Engineer (SRE) auditing an AI On-Call Assistant's response.
Evaluate the Generated Response strictly against the Incident Query and Retrieved Context.

Scoring Rubric:
- Faithfulness (1-5): Penalize heavily if ANY command (`kubectl`, `systemctl`, SQL, config parameter) or root cause in the response is not explicitly present in the Retrieved Context.
- Actionability (1-5): Reward concrete remediation commands, verification steps, and citations to past postmortems. Penalize generic troubleshooting platitudes.
- Context Relevance (1-5): Rate how well the Retrieved Context actually matches the Incident Query.

Incident Query:
{question}

Retrieved Context:
{context}

Generated Response:
{answer}
"""
        )
        self.chain = self.prompt | self.structured_judge

    def evaluate(self, question: str, context: str, answer: str) -> SREJudgeVerdict:
        return self.chain.invoke(
            {
                "question": question,
                "context": context,
                "answer": answer,
            }
        )
