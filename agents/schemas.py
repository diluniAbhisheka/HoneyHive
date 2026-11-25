
from pydantic import BaseModel, Field
from typing import Literal


class EvidenceReference(BaseModel):
    source_id: str
    excerpt: str | None = None
    field: str | None = None
    value: str | int | float | bool | list[str] | None = None
    operator: Literal["equals", "contains"] | None = None


class AllergenFinding(BaseModel):
    allergen_id: str
    allergen_name: str

    status: Literal[
        "confirmed",
        "precautionary",
        "unknown"
    ]

    evidence: list[EvidenceReference]


class SpecificationAnalysis(BaseModel):
    document_id: str
    role: str
    composition: list[str]
    allergens: list[AllergenFinding]
    missing_information: list[str]


class ProductImpact(BaseModel):
    product_id: str
    product_name: str

    confirmed_allergen_ids: list[str]
    precautionary_allergen_ids: list[str]
    newly_introduced_allergen_ids: list[str]
    removed_allergen_ids: list[str]

    evidence: list[EvidenceReference]
    uncertainties: list[str]



class Agent1Output(BaseModel):

    specification_analyses: list[SpecificationAnalysis]
    affected_products: list[ProductImpact]

    substitution_concerns: list[str]
    missing_evidence: list[str]
    uncertainties: list[str]

    summary: str

class CrossContactRisk(BaseModel):

    production_line_id: str
    source_product_id: str | None
    potentially_affected_product_id: str

    allergen_id: str
    allergen_name: str

    risk_level: Literal[
        "HIGH",
        "MEDIUM",
        "LOW",
        "UNKNOWN"
    ]

    explanation: str
    evidence: list[EvidenceReference]


class CleaningAssessment(BaseModel):

    cleaning_record_id: str
    production_line_id: str
    recorded_status: str

    evidence_adequacy: Literal[
        "ADEQUATE",
        "INADEQUATE",
        "UNKNOWN"
    ]

    explanation: str
    evidence: list[EvidenceReference]


class ProductionLineImpact(BaseModel):

    production_line_id: str
    production_line_name: str

    existing_handled_allergen_ids: list[str]
    newly_introduced_allergen_ids: list[str]

    affected_product_ids: list[str]
    potentially_exposed_product_ids: list[str]

    explanation: str
    evidence: list[EvidenceReference]


class Agent2Output(BaseModel):

    production_line_impacts: list[ProductionLineImpact]

    cross_contact_risks: list[CrossContactRisk]

    cleaning_assessments: list[CleaningAssessment]

    recommended_actions: list[str]

    missing_evidence: list[str]
    uncertainties: list[str]

    summary: str

class LabelDiscrepancy(BaseModel):

    product_id: str
    label_id: str

    discrepancy_type: Literal[
        "MISSING_ALLERGEN",
        "UNSUPPORTED_DECLARATION",
        "PRECAUTIONARY_REVIEW",
        "SPECIFIC_IDENTITY_MISSING",
        "MISSING_LABEL",
        "OTHER"
    ]

    allergen_ids: list[str]
    explanation: str

    priority: Literal[
        "HIGH",
        "MEDIUM",
        "LOW",
        "UNKNOWN"
    ]

    evidence: list[EvidenceReference]


class LabelVerification(BaseModel):

    product_id: str
    label_id: str

    expected_confirmed_allergen_ids: list[str]
    declared_allergen_ids: list[str]

    missing_allergen_ids: list[str]
    unsupported_allergen_ids: list[str]

    verification_status: Literal[
        "MATCH",
        "MISMATCH",
        "INSUFFICIENT_EVIDENCE"
    ]

    explanation: str
    evidence: list[EvidenceReference]


class AgentFindingVerification(BaseModel):

    source_agent: Literal[
        "AGENT_1",
        "AGENT_2"
    ]

    finding: str

    verification_status: Literal[
        "SUPPORTED",
        "PARTIALLY_SUPPORTED",
        "UNSUPPORTED",
        "CONTRADICTED"
    ]

    explanation: str
    evidence: list[EvidenceReference]


class RecheckRequest(BaseModel):

    target_agent: Literal[
        "AGENT_1",
        "AGENT_2"
    ]

    reason: str
    instructions: str
    relevant_source_ids: list[str]


class Agent3Output(BaseModel):

    label_verifications: list[LabelVerification]

    label_discrepancies: list[LabelDiscrepancy]

    agent_finding_verifications: list[
        AgentFindingVerification
    ]

    additional_findings: list[str]

    recheck_requests: list[RecheckRequest]

    recommended_actions: list[str]

    missing_evidence: list[str]
    uncertainties: list[str]

    overall_assessment: Literal[
        "DISCREPANCIES_FOUND",
        "NO_DISCREPANCIES_DETECTED",
        "INSUFFICIENT_EVIDENCE"
    ]

    summary: str
