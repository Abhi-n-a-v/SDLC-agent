import re


EMPTY_PROMPT_MESSAGE = "Please enter a software project idea to continue."
GREETING_PROMPT_MESSAGE = "Please describe the software project you want to build."
UNRELATED_PROMPT_MESSAGE = "Please describe a relevant software project idea before continuing."
VAGUE_PROMPT_MESSAGE = (
    "Please provide more information about the software project. "
    "What should it do, who will use it, and which problem should it solve?"
)

_PROJECT_MARKERS = {
    "app",
    "application",
    "software",
    "system",
    "website",
    "web",
    "site",
    "platform",
    "portal",
    "tool",
    "program",
    "dashboard",
    "mobile",
    "desktop",
    "service",
    "game",
    "solution",
    "product",
}
_PROJECT_DOMAINS = {
    "booking",
    "cart",
    "chat",
    "clinic",
    "crm",
    "customer",
    "doctor",
    "ecommerce",
    "erp",
    "forum",
    "health",
    "hospital",
    "inventory",
    "jira",
    "kanban",
    "lead",
    "messaging",
    "patient",
    "pipeline",
    "project",
    "sales",
    "scheduling",
    "social",
    "stock",
    "supply",
    "task",
    "telehealth",
    "todo",
    "warehouse",
}
_PROJECT_ACTIONS = {"automate", "build", "create", "develop", "design", "implement"}
_GENERIC_WORDS = {
    "a",
    "an",
    "and",
    "app",
    "application",
    "are",
    "as",
    "based",
    "build",
    "can",
    "create",
    "develop",
    "do",
    "for",
    "from",
    "help",
    "i",
    "implement",
    "in",
    "it",
    "make",
    "me",
    "my",
    "of",
    "on",
    "or",
    "our",
    "please",
    "project",
    "software",
    "some",
    "system",
    "that",
    "the",
    "this",
    "to",
    "want",
    "we",
    "with",
    "would",
    "you",
}
_GREETING_PATTERN = re.compile(
    r"^(?:hi|hello|hey|hiya|howdy|good\s+morning|good\s+afternoon|good\s+evening)"
    r"(?:\s+there)?$"
)


def validate_software_project_idea(idea: str) -> str | None:
    """Return a user-facing validation message, or None for a sufficiently clear idea."""
    normalized = (idea or "").strip().lower()
    if not normalized:
        return EMPTY_PROMPT_MESSAGE

    words = re.findall(r"[a-z0-9]+", normalized.replace("e-commerce", "ecommerce"))
    if _GREETING_PATTERN.fullmatch(" ".join(words)):
        return GREETING_PROMPT_MESSAGE

    word_set = set(words)
    has_project_context = bool(
        word_set & (_PROJECT_MARKERS | _PROJECT_DOMAINS | _PROJECT_ACTIONS)
    )
    if not has_project_context:
        return UNRELATED_PROMPT_MESSAGE

    specific_words = word_set - _GENERIC_WORDS
    has_explicit_project_type = bool(word_set & _PROJECT_MARKERS)
    has_project_action = bool(word_set & _PROJECT_ACTIONS)

    if len(specific_words) < 2 or (not has_explicit_project_type and not has_project_action):
        return VAGUE_PROMPT_MESSAGE

    return None


def require_valid_software_project_idea(idea: str) -> None:
    message = validate_software_project_idea(idea)
    if message:
        raise ValueError(message)
