from typing import Any, List


def coerce_text(v: Any) -> str:
    """Safely converts LLM dict/list/scalar outputs into clean human-readable prose (never raw Python dict strings)."""
    if v is None:
        return ""
    if isinstance(v, str):
        return v.strip()
    if isinstance(v, dict):
        title = v.get("title") or v.get("name")
        desc = (
            v.get("description")
            or v.get("summary")
            or v.get("overview")
            or v.get("details")
            or v.get("content")
            or v.get("text")
        )
        if desc and title:
            # Avoid redundant headers like "**Project Scope:** ..."
            if str(title).lower() in ("project scope", "project overview", "project summary", "overview", "description"):
                return str(desc).strip()
            return f"**{title}:** {desc}".strip()
        if desc:
            return str(desc).strip()
        if title:
            return str(title).strip()
        # Handle communication / flow dicts
        if "from_component" in v or "to_component" in v:
            frm = v.get("from_component", "Source")
            to = v.get("to_component", "Target")
            msg = v.get("description") or v.get("protocol") or "communicates with"
            return f"**{frm} → {to}:** {msg}"
        return "; ".join(f"**{k}:** {coerce_text(val)}" for k, val in v.items() if val is not None)
    if isinstance(v, list):
        lines = []
        for item in v:
            txt = coerce_text(item)
            if txt:
                lines.append(f"- {txt}" if not txt.startswith("- ") else txt)
        return "\n".join(lines)
    return str(v)


def coerce_str_list(v: Any) -> List[str]:
    """Safely converts LLM string/dict/list outputs into clean list of plain strings."""
    if v is None:
        return []
    if isinstance(v, str):
        return [v.strip()] if v.strip() else []
    if isinstance(v, dict):
        # If single wrapper dict {"title": ..., "description": ...}, return description
        desc = v.get("description") or v.get("summary") or v.get("text")
        if desc and set(v.keys()).issubset({"title", "name", "description", "summary", "text"}):
            return [str(desc).strip()]
        return [f"{k}: {coerce_text(val)}" for k, val in v.items() if val is not None]
    if isinstance(v, list):
        out: List[str] = []
        for item in v:
            if isinstance(item, dict):
                title = item.get("title") or item.get("name")
                desc = item.get("description") or item.get("rule") or item.get("detail") or item.get("summary")
                if title and desc:
                    out.append(f"**{title}:** {desc}")
                elif desc:
                    out.append(str(desc).strip())
                elif title:
                    out.append(str(title).strip())
                else:
                    txt = coerce_text(item)
                    if txt:
                        out.append(txt)
            elif item is not None:
                s = str(item).strip()
                if s:
                    out.append(s)
        return out
    return [str(v)]
