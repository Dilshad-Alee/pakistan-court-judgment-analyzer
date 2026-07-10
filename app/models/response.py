from pydantic import BaseModel, Field
from typing import Optional


class Parties(BaseModel):
    petitioner: list[str] = Field(default_factory=list)
    respondent: list[str] = Field(default_factory=list)


class Advocates(BaseModel):
    petitioner_advocates: list[str] = Field(default_factory=list)
    respondent_advocates: list[str] = Field(default_factory=list)


class ConfidenceScores(BaseModel):
    court_name: float = 0.0
    case_number: float = 0.0
    case_type: float = 0.0
    bench_size: float = 0.0
    judges_names: float = 0.0
    author_judge: float = 0.0
    parties: float = 0.0
    advocates: float = 0.0
    jurisdiction_classification: float = 0.0
    constitutional_articles: float = 0.0
    statutes_rules: float = 0.0
    evidences: float = 0.0
    court_observations: float = 0.0
    ratio_decidendi: float = 0.0
    obiter_dicta: float = 0.0
    references: float = 0.0
    final_decision: float = 0.0
    overall: float = 0.0


class JudgmentAnalysisResponse(BaseModel):
    court_name: str = ""
    case_number: list[str] = Field(default_factory=list)
    case_type: list[str] = Field(default_factory=list)
    bench_size: Optional[int] = None
    judges_names: list[str] = Field(default_factory=list)
    author_judge: Optional[str] = None
    parties: Parties = Field(default_factory=Parties)
    advocates: Advocates = Field(default_factory=Advocates)
    jurisdiction_classification: Optional[str] = None
    constitutional_articles: list[str] = Field(default_factory=list)
    statutes_rules: list[str] = Field(default_factory=list)
    evidences: list[str] = Field(default_factory=list)
    court_observations: list[str] = Field(default_factory=list)
    ratio_decidendi: list[str] = Field(default_factory=list)
    obiter_dicta: list[str] = Field(default_factory=list)
    references: list[str] = Field(default_factory=list)
    final_decision: Optional[str] = None
    confidence_scores: ConfidenceScores = Field(default_factory=ConfidenceScores)


class InvalidDocumentResponse(BaseModel):
    status: str = "invalid_document"
    message: str = "Uploaded document is not a Pakistani court judgment."


class ErrorResponse(BaseModel):
    status: str = "error"
    message: str
    detail: Optional[str] = None