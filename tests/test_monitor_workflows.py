from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from radar_normativo.monitor_workflows import (
    _report_day,
    _report_step_succeeded,
    missing_reports,
)


def test_accepts_successful_delayed_report_steps_later_in_rome_day():
    runs = {
        "collect.yml": [{
            "id": 1, "event": "schedule", "conclusion": "success",
            "created_at": "2026-11-03T16:30:00Z",  # 17:30 CET
        }],
        "finance.yml": [{
            "id": 2, "event": "schedule", "conclusion": "success",
            "created_at": "2026-11-03T16:20:00Z",  # 17:20 CET
        }],
    }

    assert missing_reports(
        runs, {1, 2}, datetime(2026, 11, 3, 17, 0, tzinfo=timezone.utc)
    ) == []


def test_successful_workflow_with_skipped_report_step_is_missing():
    runs = {
        "collect.yml": [{
            "id": 1, "event": "schedule", "conclusion": "success",
            "created_at": "2026-11-03T16:30:00Z",
        }],
        "finance.yml": [{
            "id": 2, "event": "schedule", "conclusion": "success",
            "created_at": "2026-11-03T16:20:00Z",
        }],
    }

    assert missing_reports(
        runs, {2}, datetime(2026, 11, 3, 17, 0, tzinfo=timezone.utc)
    ) == ["collect.yml"]


def test_failure_skipped_run_manual_run_and_previous_day_do_not_count():
    runs = {
        "collect.yml": [
            {"id": 1, "event": "schedule", "conclusion": "failure", "created_at": "2026-11-03T16:30:00Z"},
            {"id": 2, "event": "schedule", "conclusion": "success", "created_at": "2026-11-03T16:30:00Z"},
            {"id": 3, "event": "workflow_dispatch", "conclusion": "success", "created_at": "2026-11-03T16:30:00Z"},
            {"id": 4, "event": "schedule", "conclusion": "success", "created_at": "2026-11-02T16:30:00Z"},
        ],
        "finance.yml": [],
    }

    assert missing_reports(
        runs, {1, 3, 4}, datetime(2026, 11, 3, 17, 0, tzinfo=timezone.utc)
    ) == ["collect.yml", "finance.yml"]


def test_rollover_uses_previous_rome_day_until_1759():
    rome = ZoneInfo("Europe/Rome")
    assert _report_day(datetime(2026, 11, 25, 17, 59, tzinfo=rome)) == "2026-11-24"
    assert _report_day(datetime(2026, 11, 25, 18, 0, tzinfo=rome)) == "2026-11-25"


def test_monitor_before_1800_accepts_previous_evening_scheduled_deliveries():
    runs = {
        "collect.yml": [{
            "id": 1, "event": "schedule", "conclusion": "success",
            "created_at": "2026-11-24T17:30:00Z",
        }],
        "finance.yml": [{
            "id": 2, "event": "schedule", "conclusion": "success",
            "created_at": "2026-11-24T17:20:00Z",
        }],
    }

    assert missing_reports(
        runs, {1, 2}, datetime(2026, 11, 25, 17, 49, tzinfo=ZoneInfo("Europe/Rome"))
    ) == []


def test_missing_previous_cycle_delivery_is_still_reported_before_eighteen():
    runs = {
        "collect.yml": [],
        "finance.yml": [{
            "id": 2, "event": "schedule", "conclusion": "success",
            "created_at": "2026-11-24T17:20:00Z",
        }],
    }

    assert missing_reports(
        runs, {2}, datetime(2026, 11, 25, 17, 49, tzinfo=ZoneInfo("Europe/Rome"))
    ) == ["collect.yml"]


def test_dst_transition_keeps_rome_local_cycle_boundary():
    rome = ZoneInfo("Europe/Rome")
    assert _report_day(datetime(2026, 3, 30, 17, 15, tzinfo=rome)) == "2026-03-29"
    assert _report_day(datetime(2026, 3, 30, 18, 0, tzinfo=rome)) == "2026-03-30"


def test_report_monitor_requires_the_named_telegram_step_to_succeed():
    step = "Send normative daily Telegram briefing"
    assert _report_step_succeeded(
        [{"steps": [{"name": step, "conclusion": "success"}]}], step
    )
    assert not _report_step_succeeded(
        [{"steps": [{"name": step, "conclusion": "skipped"}]}], step
    )
    assert not _report_step_succeeded(
        [{"steps": [{"name": "Collect regulatory feeds", "conclusion": "success"}]}], step
    )
