"""Pipeline comparison service."""

from __future__ import annotations

from typing import Any


def compare_pipelines(
    parsed_a: dict[str, Any],
    parsed_b: dict[str, Any],
) -> dict[str, Any]:
    """Compare two pipeline versions and highlight differences."""
    differences: list[dict[str, Any]] = []

    _compare_dict(parsed_a, parsed_b, "", differences)

    summary = _generate_comparison_summary(differences, parsed_a, parsed_b)

    return {
        "pipeline_a": parsed_a.get("name", "Pipeline A"),
        "pipeline_b": parsed_b.get("name", "Pipeline B"),
        "differences": differences,
        "summary": summary,
    }


def _compare_dict(
    dict_a: dict[str, Any],
    dict_b: dict[str, Any],
    path: str,
    differences: list[dict[str, Any]],
) -> None:
    """Recursively compare two dictionaries."""
    all_keys = set(dict_a.keys()) | set(dict_b.keys())

    for key in sorted(all_keys):
        current_path = f"{path}.{key}" if path else key

        if key not in dict_a:
            differences.append(
                {
                    "path": current_path,
                    "type": "added",
                    "old_value": None,
                    "new_value": dict_b[key],
                }
            )
        elif key not in dict_b:
            differences.append(
                {
                    "path": current_path,
                    "type": "removed",
                    "old_value": dict_a[key],
                    "new_value": None,
                }
            )
        elif dict_a[key] != dict_b[key]:
            if isinstance(dict_a[key], dict) and isinstance(dict_b[key], dict):
                _compare_dict(dict_a[key], dict_b[key], current_path, differences)
            elif isinstance(dict_a[key], list) and isinstance(dict_b[key], list):
                _compare_lists(
                    dict_a[key], dict_b[key], current_path, differences
                )
            else:
                differences.append(
                    {
                        "path": current_path,
                        "type": "modified",
                        "old_value": dict_a[key],
                        "new_value": dict_b[key],
                    }
                )


def _compare_lists(
    list_a: list[Any],
    list_b: list[Any],
    path: str,
    differences: list[dict[str, Any]],
) -> None:
    """Compare two lists, matching items by name if available."""
    if _is_named_list(list_a) and _is_named_list(list_b):
        names_a = {item["name"]: item for item in list_a}
        names_b = {item["name"]: item for item in list_b}
        all_names = set(names_a.keys()) | set(names_b.keys())

        for name in sorted(all_names):
            item_path = f"{path}[{name}]"
            if name not in names_a:
                differences.append(
                    {
                        "path": item_path,
                        "type": "added",
                        "old_value": None,
                        "new_value": names_b[name],
                    }
                )
            elif name not in names_b:
                differences.append(
                    {
                        "path": item_path,
                        "type": "removed",
                        "old_value": names_a[name],
                        "new_value": None,
                    }
                )
            elif names_a[name] != names_b[name]:
                _compare_dict(
                    names_a[name], names_b[name], item_path, differences
                )
    else:
        if list_a != list_b:
            differences.append(
                {
                    "path": path,
                    "type": "modified",
                    "old_value": list_a,
                    "new_value": list_b,
                }
            )


def _is_named_list(lst: list[Any]) -> bool:
    """Check if a list contains named items (dicts with 'name' key)."""
    return all(isinstance(item, dict) and "name" in item for item in lst)


def _generate_comparison_summary(
    differences: list[dict[str, Any]],
    parsed_a: dict[str, Any],
    parsed_b: dict[str, Any],
) -> str:
    """Generate a human-readable summary of differences."""
    added = sum(1 for d in differences if d["type"] == "added")
    removed = sum(1 for d in differences if d["type"] == "removed")
    modified = sum(1 for d in differences if d["type"] == "modified")

    parts = []
    if added:
        parts.append(f"{added} addition(s)")
    if removed:
        parts.append(f"{removed} removal(s)")
    if modified:
        parts.append(f"{modified} modification(s)")

    count_a = parsed_a.get("activity_count", 0)
    count_b = parsed_b.get("activity_count", 0)

    summary = f"Found {', '.join(parts) if parts else 'no differences'}. "
    if count_a != count_b:
        summary += (
            f"Activity count changed from {count_a} to {count_b}. "
        )

    return summary
