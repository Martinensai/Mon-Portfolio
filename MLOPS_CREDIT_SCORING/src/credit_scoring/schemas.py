"""Validated API contracts; sensitive demographic fields are intentionally absent."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class CreditApplication(BaseModel):
    model_config = ConfigDict(extra="forbid")

    applicant_id: str | None = Field(default=None, max_length=80)
    limit_bal: float = Field(gt=0, le=10_000_000)
    pay_0: int = Field(ge=-2, le=9)
    pay_2: int = Field(ge=-2, le=9)
    pay_3: int = Field(ge=-2, le=9)
    pay_4: int = Field(ge=-2, le=9)
    pay_5: int = Field(ge=-2, le=9)
    pay_6: int = Field(ge=-2, le=9)
    bill_amt1: float
    bill_amt2: float
    bill_amt3: float
    bill_amt4: float
    bill_amt5: float
    bill_amt6: float
    pay_amt1: float = Field(ge=0)
    pay_amt2: float = Field(ge=0)
    pay_amt3: float = Field(ge=0)
    pay_amt4: float = Field(ge=0)
    pay_amt5: float = Field(ge=0)
    pay_amt6: float = Field(ge=0)

    def model_features(self) -> dict[str, float | int]:
        return {
            "LIMIT_BAL": self.limit_bal,
            "PAY_0": self.pay_0,
            "PAY_2": self.pay_2,
            "PAY_3": self.pay_3,
            "PAY_4": self.pay_4,
            "PAY_5": self.pay_5,
            "PAY_6": self.pay_6,
            **{f"BILL_AMT{i}": getattr(self, f"bill_amt{i}") for i in range(1, 7)},
            **{f"PAY_AMT{i}": getattr(self, f"pay_amt{i}") for i in range(1, 7)},
        }


class ScoreResponse(BaseModel):
    applicant_id: str | None
    probability_default_next_month: float = Field(ge=0, le=1)
    risk_band: str
    model_version: str
    decision_threshold: float
    disclaimer: str = "Benchmark de recherche historique; ne pas utiliser pour décider d'un crédit."


class BatchScoreRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    applications: list[CreditApplication] = Field(min_length=1, max_length=500)


class BatchScoreResponse(BaseModel):
    count: int
    results: list[ScoreResponse]
