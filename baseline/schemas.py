
from pydantic import BaseModel
from typing import Literal

from agents.schemas import (
    SpecificationAnalysis,
    ProductImpact,
    ProductionLineImpact,
    CrossContactRisk,
    CleaningAssessment,
    LabelVerification,
    LabelDiscrepancy
)


class SingleAgentOutput(BaseModel):

    # Ingredient and recipe analysis
    specification_analyses: list[SpecificationAnalysis]

    affected_products: list[ProductImpact]

    substitution_concerns: list[str]

    # Production risk analysis
    production_line_impacts: list[ProductionLineImpact]

    cross_contact_risks: list[CrossContactRisk]

    cleaning_assessments: list[CleaningAssessment]

    # Label verification
    label_verifications: list[LabelVerification]

    label_discrepancies: list[LabelDiscrepancy]

    # Final findings
    additional_findings: list[str]

    recommended_actions: list[str]

    missing_evidence: list[str]

    uncertainties: list[str]

    overall_assessment: Literal[
        "DISCREPANCIES_FOUND",
        "NO_DISCREPANCIES_DETECTED",
        "INSUFFICIENT_EVIDENCE"
    ]

    summary: str
