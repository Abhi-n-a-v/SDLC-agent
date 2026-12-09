import pytest

from backend.core.prompt_validation import (
    EMPTY_PROMPT_MESSAGE,
    GREETING_PROMPT_MESSAGE,
    UNRELATED_PROMPT_MESSAGE,
    VAGUE_PROMPT_MESSAGE,
    validate_software_project_idea,
)


@pytest.mark.parametrize(
    ("idea", "expected_message"),
    [
        ("", EMPTY_PROMPT_MESSAGE),
        (" \t\n ", EMPTY_PROMPT_MESSAGE),
        ("Hi", GREETING_PROMPT_MESSAGE),
        ("Hello there!", GREETING_PROMPT_MESSAGE),
        ("asdf qwer zxcv", UNRELATED_PROMPT_MESSAGE),
        ("What is the weather today?", UNRELATED_PROMPT_MESSAGE),
        ("Build an app", VAGUE_PROMPT_MESSAGE),
        ("I want to build a project", VAGUE_PROMPT_MESSAGE),
        ("CRM system", VAGUE_PROMPT_MESSAGE),
    ],
)
def test_rejects_empty_unrelated_and_vague_ideas(idea, expected_message):
    assert validate_software_project_idea(idea) == expected_message


@pytest.mark.parametrize(
    "idea",
    [
        "Build a task management app for remote teams with task tracking and reminders.",
        "Create a hospital patient portal for doctors to review records and schedule appointments.",
        "Develop an inventory system for a warehouse to track stock levels and supplier orders.",
    ],
)
def test_accepts_described_software_project_ideas(idea):
    assert validate_software_project_idea(idea) is None
