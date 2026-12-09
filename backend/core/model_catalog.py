import html
import re
from typing import Any, Dict, Optional
from urllib.parse import unquote


RECOMMENDATION_BASIS = (
    "Heuristic fit based only on Ollama-declared capabilities and published context "
    "length; it is not a benchmark or a guarantee of output quality."
)


def _strip_markup(value: str) -> str:
    return html.unescape(re.sub(r"<[^>]*>", " ", value)).strip()


def _context_tokens(value: Any) -> Optional[int]:
    if isinstance(value, (int, float)):
        return int(value) if value > 0 else None
    if not isinstance(value, str):
        return None

    match = re.search(r"(\d+(?:\.\d+)?)\s*([KMB])?", value, re.IGNORECASE)
    if not match:
        return None
    amount = float(match.group(1))
    multiplier = {
        "": 1,
        "K": 1_000,
        "M": 1_000_000,
        "B": 1_000_000_000,
    }[match.group(2).upper()]
    return int(amount * multiplier)


def parse_official_cloud_catalog(markup: str) -> Dict[str, Dict[str, Any]]:
    """Extract published metadata from Ollama's public cloud-model search cards."""
    catalog: Dict[str, Dict[str, Any]] = {}
    for match in re.finditer(r"<li\b[^>]*>(.*?)</li\s*>", markup, re.IGNORECASE | re.DOTALL):
        card = match.group(1)
        href = re.search(r'<a\b[^>]*href=["\']/library/([^"\']+)', card, re.IGNORECASE)
        if not href:
            continue

        slug = unquote(href.group(1)).split("?", 1)[0].strip("/")
        title = re.search(r"<h2\b[^>]*title=[\"']([^\"']+)", card, re.IGNORECASE)
        name = html.unescape(title.group(1)).strip() if title else slug.split(":", 1)[0]
        description_match = re.search(r"<p\b[^>]*>(.*?)</p\s*>", card, re.IGNORECASE | re.DOTALL)
        description = _strip_markup(description_match.group(1)) if description_match else ""

        badge_blocks = re.findall(
            r"<span\b[^>]*class=[\"'][^\"']*bg-indigo-50[^\"']*[\"'][^>]*>(.*?)</span\s*>",
            card,
            re.IGNORECASE | re.DOTALL,
        )
        capabilities = [
            _strip_markup(badge).lower()
            for badge in badge_blocks
            if _strip_markup(badge)
        ]

        context_match = re.search(
            r"<span\b[^>]*title=[\"']Context window[\"'][^>]*>(.*?)</span\s*>",
            card,
            re.IGNORECASE | re.DOTALL,
        )
        context_text = _strip_markup(context_match.group(1)) if context_match else ""
        catalog[name.lower()] = {
            "family": name,
            "description": description or None,
            "capabilities": capabilities,
            "context_length": _context_tokens(context_text),
        }
    return catalog


def _model_context_length(model: Dict[str, Any]) -> Optional[int]:
    context = _context_tokens(model.get("context_length"))
    if context:
        return context

    model_info = model.get("model_info")
    if isinstance(model_info, dict):
        for key, value in model_info.items():
            if str(key).endswith(".context_length"):
                context = _context_tokens(value)
                if context:
                    return context
    return None


def _capability_categories(
    name: str,
    description: Optional[str],
    capabilities: list[str],
) -> list[str]:
    text = f"{name} {description or ''}".lower()
    categories = []
    if re.search(r"\b(code|coding|programming|developer|software engineering)\b", text):
        categories.append("coding")
    if "thinking" in capabilities or re.search(r"\breason(?:ing)?\b", text):
        categories.append("reasoning")
    if re.search(r"\bgeneral[- ]purpose\b|\bversatile\b", text):
        categories.append("general-purpose")
    if re.search(r"\binstruction[- ]following\b|\binstruction[- ]tuned\b|\binstruct\b", text):
        categories.append("instruction-following")
    return categories


def _scaled_context_points(context_length: Optional[int], maximum: int, target: int) -> int:
    if not context_length:
        return 0
    return min(maximum, int(context_length * maximum / target))


def _recommendation_scores(
    provider: str,
    capabilities: list[str],
    categories: list[str],
    context_length: Optional[int],
) -> Dict[str, int]:
    reasoning = "reasoning" in categories
    coding = "coding" in categories
    instruction = "instruction-following" in categories
    tool_calling = "tools" in capabilities
    context_64k = _scaled_context_points(context_length, 20, 65_536)
    context_128k = _scaled_context_points(context_length, 25, 131_072)
    structured_json_points = 50 if provider == "local" else 0

    scores = {
        "requirements_srs": 25 + 25 * reasoning + 15 * instruction + context_64k + 15 * ("general-purpose" in categories),
        "planning_wbs_risk": 20 + 30 * reasoning + 15 * tool_calling + context_128k + 10 * ("general-purpose" in categories),
        "design_hld_lld": 20 + 25 * coding + 25 * tool_calling + context_64k + 10 * reasoning,
        "manager_audit": 25 + 30 * reasoning + 15 * tool_calling + context_128k + 5 * instruction,
        "structured_json": 30 + structured_json_points + _scaled_context_points(context_length, 20, 131_072),
        "long_context_documents": min(100, int(context_length * 100 / 131_072)) if context_length else 0,
    }
    return {name: min(100, int(score)) for name, score in scores.items()}


def build_model_entry(
    provider: str,
    model: Dict[str, Any],
    catalog_metadata: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    catalog_metadata = catalog_metadata or {}
    name = model.get("name") or model.get("model")
    details = model.get("details") if isinstance(model.get("details"), dict) else {}
    raw_capabilities = model.get("capabilities")
    if not isinstance(raw_capabilities, list):
        raw_capabilities = catalog_metadata.get("capabilities")
    capabilities = sorted(
        {str(value).lower() for value in raw_capabilities or [] if isinstance(value, str)}
    )
    description = catalog_metadata.get("description")
    context_length = (
        _context_tokens(catalog_metadata.get("context_length"))
        or _model_context_length(model)
    )
    family = details.get("family") or catalog_metadata.get("family")
    categories = _capability_categories(name, description, capabilities)
    scores = _recommendation_scores(provider, capabilities, categories, context_length)
    supports_declared_capabilities = "capabilities" in model or "capabilities" in catalog_metadata
    tool_support = (
        "supported" if "tools" in capabilities
        else "unsupported" if supports_declared_capabilities
        else "unknown"
    )
    structured_support = "supported_by_local_api" if provider == "local" else "unsupported"

    entry = {
        "id": f"{provider}:{name}",
        "name": name,
        "provider": provider,
        "availability": provider,
        "description": description,
        "family": family,
        "capabilities": capabilities,
        "capability_categories": categories,
        "context_length": context_length,
        "context_length_source": (
            "Ollama catalog" if catalog_metadata.get("context_length")
            else "Ollama model metadata" if context_length
            else None
        ),
        "features": {
            "structured_json": {
                "support": structured_support,
                "note": (
                    "Local Ollama JSON mode is requested; the response is still schema-validated."
                    if provider == "local"
                    else "Ollama Cloud documents native structured outputs as unsupported; the assistant uses prompt-based JSON plus schema validation and retries."
                ),
            },
            "tool_calling": {"support": tool_support},
            "streaming": {
                "support": "supported_by_ollama_chat_api",
                "note": "Streaming is an Ollama chat API feature, not a model benchmark.",
            },
        },
        "recommendation_scores": scores,
        "recommendation_score": round(sum(scores.values()) / len(scores)),
        "recommendation_basis": RECOMMENDATION_BASIS,
    }
    if provider == "local":
        entry["local_details"] = {
            key: value
            for key, value in details.items()
            if key in {"parameter_size", "quantization_level", "format"}
        }
    return entry
