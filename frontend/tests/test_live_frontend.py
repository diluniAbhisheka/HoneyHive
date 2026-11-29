
"""Mocked live execution tests for the AllerGuard AI frontend."""

from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from frontend.services.mock_service import (
    get_default_dev001_case,
    run_simulated_assessment,
)


APP_PATH = str(
    Path(__file__).resolve().parents[1] / "app.py"
)

READINESS_PATH = (
    "frontend.views.new_assessment.check_backend_readiness"
)

ASSESSMENT_PATH = (
    "frontend.views.new_assessment.run_assessment"
)


READY = {
    "modules_available": True,
    "missing_modules": [],
    "live_execution_enabled": True,
    "api_key_configured": True,
    "status_label": "Backend Ready — Live Available",
}

NOT_READY = {
    "modules_available": True,
    "missing_modules": [],
    "live_execution_enabled": False,
    "api_key_configured": False,
    "status_label": "Backend Ready — API Key Missing",
}


def open_execution_step():
    """Navigate to Step 5 without making API calls."""

    at = AppTest.from_file(
        APP_PATH,
        default_timeout=30,
    ).run()

    at.button(
        key="nav_New Assessment"
    ).click().run()

    at.button(
        key="wiz_load_sample"
    ).click().run()

    for key in (
        "wiz_s1_next",
        "wiz_s2_next",
        "wiz_s3_next",
        "wiz_s4_next",
    ):
        at.button(key=key).click().run()
        assert not at.exception

    assert at.session_state["wizard_step"] == 5

    return at


def make_mock_live_result():
    """Create a test-only response resembling live output."""

    result = deepcopy(
        run_simulated_assessment(
            get_default_dev001_case(),
            scenario_variant="DEV-001",
        )
    )

    result.update({
        "mode": "LIVE",
        "workflow_status": "COMPLETED",
        "is_fixture_result": False,
        "fixture_source": None,
        "custom_inputs_not_analyzed": False,
        "review_status": "HUMAN_REVIEW_REQUIRED",
        "production_release_authorized": False,
    })

    result["final_report"].update({
        "registered_source_count": 40,
        "evidence_validation_status": "CHECKS_PASSED",
        "review_status": "HUMAN_REVIEW_REQUIRED",
        "production_release_authorized": False,
    })

    return result


def make_mock_failure():
    return {
        "mode": "LIVE",
        "workflow_status": "FAILED",
        "error": "Mock Gemini service unavailable",
        "final_report": None,
        "review_status": "HUMAN_REVIEW_REQUIRED",
        "production_release_authorized": False,
    }


# TEST 1
def test_live_button_disabled_without_confirmation():

    with patch(
        READINESS_PATH,
        return_value=READY,
    ), patch(ASSESSMENT_PATH) as runner:

        at = open_execution_step()

        assert not at.checkbox(
            key="wiz_live_confirm"
        ).value

        assert at.button(
            key="wiz_run_live_btn"
        ).disabled

        runner.assert_not_called()


# TEST 2
def test_live_button_enabled_after_confirmation():

    with patch(
        READINESS_PATH,
        return_value=READY,
    ), patch(ASSESSMENT_PATH) as runner:

        at = open_execution_step()

        at.checkbox(
            key="wiz_live_confirm"
        ).check().run()

        assert not at.exception

        assert not at.button(
            key="wiz_run_live_btn"
        ).disabled

        runner.assert_not_called()


# TEST 3
def test_live_button_disabled_when_backend_unavailable():

    with patch(
        READINESS_PATH,
        return_value=NOT_READY,
    ), patch(ASSESSMENT_PATH) as runner:

        at = open_execution_step()

        assert at.button(
            key="wiz_run_live_btn"
        ).disabled

        assert at.checkbox(
            key="wiz_live_confirm"
        ).disabled

        assert any(
            "Live mode unavailable" in warning.value
            for warning in at.warning
        )

        runner.assert_not_called()


# TEST 4
def test_successful_live_execution():

    mock_result = make_mock_live_result()

    with patch(
        READINESS_PATH,
        return_value=READY,
    ), patch(
        ASSESSMENT_PATH,
        return_value=mock_result,
    ) as runner:

        at = open_execution_step()

        at.checkbox(
            key="wiz_live_confirm"
        ).check().run()

        at.button(
            key="wiz_run_live_btn"
        ).click().run()

        assert not at.exception

        runner.assert_called_once()

        args, kwargs = runner.call_args

        assert kwargs["mode"] == "LIVE"
        assert args[0]["case_id"] == "DEV-001"

        result = at.session_state["assessment_result"]

        assert result["mode"] == "LIVE"
        assert result["workflow_status"] == "COMPLETED"
        assert result["is_fixture_result"] is False

        assert any(
            "Live AI assessment completed" in msg.value
            for msg in at.success
        )

        assert not at.session_state[
            "is_submitting_assessment"
        ]


# TEST 5
def test_failed_live_execution_no_simulated_fallback():

    with patch(
        READINESS_PATH,
        return_value=READY,
    ), patch(
        ASSESSMENT_PATH,
        return_value=make_mock_failure(),
    ) as runner:

        at = open_execution_step()

        at.checkbox(
            key="wiz_live_confirm"
        ).check().run()

        at.button(
            key="wiz_run_live_btn"
        ).click().run()

        assert not at.exception

        runner.assert_called_once()

        result = at.session_state["assessment_result"]

        assert result["mode"] == "LIVE"
        assert result["workflow_status"] == "FAILED"
        assert result["final_report"] is None

        assert any(
            "Live assessment failed" in msg.value
            for msg in at.error
        )

        assert any(
            "No simulated results" in msg.value
            for msg in at.info
        )

        assert result[
            "production_release_authorized"
        ] is False


# TEST 6
def test_live_exception_handled_safely():

    with patch(
        READINESS_PATH,
        return_value=READY,
    ), patch(
        ASSESSMENT_PATH,
        side_effect=RuntimeError("Mock API failure"),
    ) as runner:

        at = open_execution_step()

        at.checkbox(
            key="wiz_live_confirm"
        ).check().run()

        at.button(
            key="wiz_run_live_btn"
        ).click().run()

        assert not at.exception

        runner.assert_called_once()

        result = at.session_state["assessment_result"]

        assert result["mode"] == "LIVE"
        assert result["workflow_status"] == "FAILED"
        assert result["final_report"] is None

        assert result[
            "production_release_authorized"
        ] is False

        assert not at.session_state[
            "is_submitting_assessment"
        ]


# TEST 7
def test_new_live_execution_clears_previous_qa():

    mock_result = make_mock_live_result()

    with patch(
        READINESS_PATH,
        return_value=READY,
    ):

        at = open_execution_step()

        at.session_state["assessment_result"] = {
            "mode": "SIMULATED",
            "workflow_status": "COMPLETED",
            "old_result_marker": True,
        }

        at.session_state["qa_review"] = {
            "decision": "Review recorded",
            "reviewer_name": "Previous Reviewer",
            "comments": "Previous assessment",
            "timestamp": "2026-11-25",
        }

        def inspect_execution(payload, **kwargs):

            assert at.session_state[
                "assessment_result"
            ] is None

            assert at.session_state[
                "qa_review"
            ]["reviewer_name"] == ""

            assert at.session_state[
                "qa_review"
            ]["decision"] == "Review pending"

            return mock_result

        with patch(
            ASSESSMENT_PATH,
            side_effect=inspect_execution,
        ) as runner:

            at.checkbox(
                key="wiz_live_confirm"
            ).check().run()

            at.button(
                key="wiz_run_live_btn"
            ).click().run()

            assert not at.exception

            runner.assert_called_once()

            result = at.session_state["assessment_result"]

            assert result["workflow_status"] == "COMPLETED"
            assert "old_result_marker" not in result

            qa = at.session_state["qa_review"]

            assert qa["decision"] == "Review pending"
            assert qa["reviewer_name"] == ""
            assert qa["comments"] == ""
            assert qa["timestamp"] == ""


# TEST 8
def test_human_qa_remains_mandatory():

    with patch(
        READINESS_PATH,
        return_value=READY,
    ), patch(
        ASSESSMENT_PATH,
        return_value=make_mock_live_result(),
    ):

        at = open_execution_step()

        at.checkbox(
            key="wiz_live_confirm"
        ).check().run()

        at.button(
            key="wiz_run_live_btn"
        ).click().run()

        assert not at.exception

        result = at.session_state["assessment_result"]
        report = result["final_report"]

        assert report[
            "review_status"
        ] == "HUMAN_REVIEW_REQUIRED"

        assert report[
            "production_release_authorized"
        ] is False

        assert any(
            "do not authorize production release"
            in warning.value
            for warning in at.warning
        )


# TEST 9
def test_invalid_upload_blocks_live_execution():

    with patch(
        READINESS_PATH,
        return_value=READY,
    ), patch(ASSESSMENT_PATH) as runner:

        at = open_execution_step()

        wdata = dict(at.session_state["wizard_data"])

        wdata["new_spec_upload"] = {
            "valid": False,
        }

        at.session_state["wizard_data"] = wdata

        at.run()

        assert not at.exception

        assert at.button(
            key="wiz_run_live_btn"
        ).disabled

        assert any(
            "failed validation" in msg.value
            for msg in at.error
        )

        runner.assert_not_called()


# TEST 10
def test_invalid_supporting_upload_blocks_live_execution():
    with patch(
        READINESS_PATH,
        return_value=READY,
    ), patch(ASSESSMENT_PATH) as runner:
        at = open_execution_step()
        wdata = dict(
            at.session_state["wizard_data"]
        )
        wdata["invalid_supporting_uploads"] = True
        at.session_state["wizard_data"] = wdata
        at.run()

        assert not at.exception
        assert at.button(
            key="wiz_run_live_btn"
        ).disabled
        assert at.checkbox(
            key="wiz_live_confirm"
        ).disabled
        assert any(
            "failed validation" in msg.value
            for msg in at.error
        )
        runner.assert_not_called()


def get_header_html(at):
    return next(
        element.value
        for element in at.html
        if 'class="ag-header"' in element.value
    )


# TEST 11
def test_header_without_assessment():

    at = AppTest.from_file(
        APP_PATH,
        default_timeout=30,
    ).run()

    assert not at.exception

    header = get_header_html(at)

    assert ">Ready<" in header
    assert "Simulated Mode" not in header


# TEST 12
def test_header_displays_simulated_mode():

    at = AppTest.from_file(
        APP_PATH,
        default_timeout=30,
    ).run()

    at.button(
        key="ov_load_dev001"
    ).click().run()

    assert not at.exception

    header = get_header_html(at)

    assert "Simulated Mode" in header


# TEST 13
def test_header_displays_live_mode():

    at = AppTest.from_file(
        APP_PATH,
        default_timeout=30,
    ).run()

    at.session_state["assessment_result"] = (
        make_mock_live_result()
    )

    at.session_state["active_assessment"] = (
        get_default_dev001_case()
    )

    at.run()

    assert not at.exception

    header = get_header_html(at)

    assert "Live Mode" in header
    assert "Simulated Mode" not in header


# TEST 14
def test_header_displays_failed_live_mode():

    at = AppTest.from_file(
        APP_PATH,
        default_timeout=30,
    ).run()

    at.button(
        key="nav_New Assessment"
    ).click().run()

    at.session_state["assessment_result"] = (
        make_mock_failure()
    )

    at.session_state["active_assessment"] = (
        get_default_dev001_case()
    )

    at.run()

    assert not at.exception

    header = get_header_html(at)

    assert "Live Mode - Failed" in header
    assert "Simulated Mode" not in header


# TEST 15
def test_header_returns_to_ready_after_reset():

    at = AppTest.from_file(
        APP_PATH,
        default_timeout=30,
    ).run()

    at.button(
        key="ov_load_dev001"
    ).click().run()

    at.button(
        key="hdr_reset_btn"
    ).click().run()

    at.button(
        key="hdr_confirm_reset_btn"
    ).click().run()

    assert not at.exception

    assert at.session_state[
        "assessment_result"
    ] is None

    header = get_header_html(at)

    assert ">Ready<" in header
    assert "Simulated Mode" not in header
    assert "Live Mode" not in header
