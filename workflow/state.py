
from typing import TypedDict


class WorkflowState(TypedDict, total=False):

    # Original user input
    case: dict

    # Collected source evidence
    evidence: dict
    source_index: dict

    # Agent execution results
    agent1_output: dict
    agent2_output: dict
    agent3_output: dict

    last_successful_verifier_output: dict

    # Evidence validation results
    agent1_validation: dict
    agent2_validation: dict
    agent3_validation: dict

    last_successful_verifier_validation: dict

    validation_history: list[dict]

    # Recheck management
    recheck_count: int
    recheck_target: str
    recheck_instructions: dict[str, str]

    # Execution tracking
    execution_log: list[dict]
    errors: list[str]

    # Final output
    workflow_status: str
    final_report: dict
    review_status: str
