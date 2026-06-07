"""Trigger-based user filtering for experiment population qualification.

Defines conditions (user attributes or behaviors) that qualify users for
experiment inclusion. Only users meeting all trigger group conditions are
included in analysis, reducing noise from non-qualifying users and producing
cleaner, more precise experiment results.

Supports:
- Attribute triggers: gender, device, activity level, new user status
- Behavior triggers: clicked, ordered, duration, leave_10s, revenue
- Logical operators: eq, neq, gt, lt, gte, lte, in
- Grouping: AND/OR logic within groups, AND across groups
"""
from typing import Any, Optional


def parse_trigger_condition(condition: dict) -> str:
    """Parse a trigger condition dict into a human-readable description.

    Example output: "[Attribute] device = iOS" or "[Behavior] duration > 30"
    """
    cond_type = condition.get("type", "attribute")
    field = condition.get("field", "")
    operator = condition.get("operator", "eq")
    value = condition.get("value", "")

    op_map = {
        "eq": "=", "neq": "!=", "gt": ">", "lt": "<",
        "gte": ">=", "lte": "<=", "in": "in",
    }
    op_str = op_map.get(operator, operator)
    type_label = "Attribute" if cond_type == "attribute" else "Behavior"
    return f"[{type_label}] {field} {op_str} {value}"


def check_condition(user: dict, condition: dict) -> bool:
    """Check if a single user matches a trigger condition.

    Supports string equality, numeric comparisons, and set membership.
    Returns False on type conversion errors or missing fields.
    """
    field = condition.get("field", "")
    operator = condition.get("operator", "eq")
    value = condition.get("value", "")

    user_value = user.get(field)
    if user_value is None:
        return False

    try:
        if operator == "eq":
            return str(user_value) == str(value)
        elif operator == "neq":
            return str(user_value) != str(value)
        elif operator == "gt":
            return float(user_value) > float(value)
        elif operator == "lt":
            return float(user_value) < float(value)
        elif operator == "gte":
            return float(user_value) >= float(value)
        elif operator == "lte":
            return float(user_value) <= float(value)
        elif operator == "in":
            allowed = [v.strip() for v in str(value).split(",")]
            return str(user_value) in allowed
    except (ValueError, TypeError):
        return False
    return False


def check_all_conditions(user: dict, conditions: list[dict],
                          logic: str = "and") -> bool:
    """Check if a user matches a group of conditions.

    Args:
        user: User record dict.
        conditions: List of condition dicts.
        logic: "and" (all must match) or "or" (any must match).

    Returns:
        True if the user satisfies the condition group logic.
    """
    if not conditions:
        return True
    results = [check_condition(user, c) for c in conditions]
    if logic == "or":
        return any(results)
    return all(results)


def filter_users_by_triggers(
    users: list[dict],
    trigger_groups: list[dict],
) -> tuple[list[dict], list[dict]]:
    """Filter users based on trigger condition groups.

    Users must match ALL trigger groups (groups are AND-ed together).
    Within each group, conditions combine per the group's logic setting.

    Each trigger_group has:
    - logic: "and" | "or" (how conditions within this group combine)
    - conditions: list of condition dicts

    Returns:
        (qualified_users, excluded_users) tuple.
    """
    if not trigger_groups:
        return users, []

    qualified = []
    excluded = []

    for user in users:
        # User must match ALL trigger groups
        matches_all = True
        for group in trigger_groups:
            group_logic = group.get("logic", "and")
            group_conditions = group.get("conditions", [])
            if not check_all_conditions(user, group_conditions, group_logic):
                matches_all = False
                break

        if matches_all:
            qualified.append(user)
        else:
            excluded.append(user)

    return qualified, excluded


def get_available_trigger_fields() -> list[dict]:
    """Get all available trigger fields with metadata for UI rendering.

    Returns:
        List of field definitions with field name, type, label,
        supported operators, and example values.
    """
    return [
        # User attribute triggers
        {"field": "gender", "type": "attribute", "label": "Gender",
         "operators": ["eq", "neq", "in"],
         "values": ["male", "female"]},
        {"field": "device", "type": "attribute", "label": "Device",
         "operators": ["eq", "neq", "in"],
         "values": ["iOS", "Android", "Web"]},
        {"field": "active_level", "type": "attribute", "label": "Activity Level",
         "operators": ["eq", "neq", "in"],
         "values": ["high", "medium", "low"]},
        {"field": "is_new_user", "type": "attribute", "label": "Is New User",
         "operators": ["eq"],
         "values": ["true", "false"]},
        # User behavior triggers
        {"field": "clicked", "type": "behavior", "label": "Clicked",
         "operators": ["eq"],
         "values": ["1", "0"]},
        {"field": "ordered", "type": "behavior", "label": "Ordered",
         "operators": ["eq"],
         "values": ["1", "0"]},
        {"field": "duration", "type": "behavior", "label": "Duration (sec)",
         "operators": ["gt", "lt", "gte", "lte"],
         "values": []},
        {"field": "leave_10s", "type": "behavior", "label": "Bounce (<10s)",
         "operators": ["eq"],
         "values": ["1", "0"]},
        {"field": "revenue", "type": "behavior", "label": "Revenue",
         "operators": ["gt", "lt", "gte", "lte"],
         "values": []},
    ]
