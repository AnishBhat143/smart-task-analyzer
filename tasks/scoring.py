from datetime import date, datetime

# --- Tunable weights (document these in README) ---
BASE_IMPORTANCE_WEIGHT = 5

OVERDUE_BASE_BOOST = 60
DUE_SOON_DAYS = 3
DUE_SOON_BOOST = 40

QUICK_WIN_HOURS = 2
QUICK_WIN_BONUS = 10
HEAVY_TASK_HOURS = 8
HEAVY_TASK_PENALTY = 5


def _parse_due_date(raw_due_date):
    """
    Accepts:
      - Python date object
      - 'YYYY-MM-DD' string
      - None

    Returns:
      date object or None
    """
    if raw_due_date is None:
        return None

    if isinstance(raw_due_date, date):
        return raw_due_date

    if isinstance(raw_due_date, str):
        try:
            return datetime.fromisoformat(raw_due_date).date()
        except ValueError:
            return None

    return None


def _get_importance(raw_importance):
    """Clamp importance to 1–10, default 5."""
    try:
        value = int(raw_importance)
    except (TypeError, ValueError):
        return 5
    return max(1, min(10, value))


def _get_estimated_hours(raw_hours):
    """Ensure a positive integer number of hours, default = 1."""
    try:
        value = int(raw_hours)
    except (TypeError, ValueError):
        return 1
    return max(1, value)


def calculate_task_score(
    task_data,
    strategy: str = "smart_balance",
    blocking_factor: int = 0,
    in_cycle: bool = False,
):
    """
    Calculate a priority score for a task.

    Args:
        task_data: dict with keys
            - title
            - due_date
            - importance
            - estimated_hours
            - dependencies (list)
        strategy: one of
            - "fastest"
            - "high_impact"
            - "deadline"
            - "smart_balance"
        blocking_factor: how many other tasks depend on this one
        in_cycle: True if this task is part of a circular dependency

    Returns:
        dict: { "score": int, "explanation": str }
    """
    today = date.today()
    score = 0
    reasons = []

    # Normalised fields
    due_date = _parse_due_date(task_data.get("due_date"))
    importance = _get_importance(task_data.get("importance"))
    hours = _get_estimated_hours(task_data.get("estimated_hours"))
    deps = task_data.get("dependencies") or []
    if not isinstance(deps, list):
        deps = []

    # --- 1. Urgency (due date) with strategy weight ---
    # urgency_multiplier adjusts how much due date matters per strategy
    urgency_multiplier = 1.0
    if strategy == "deadline":
        urgency_multiplier = 1.4
    elif strategy == "high_impact":
        urgency_multiplier = 0.7
    elif strategy == "fastest":
        urgency_multiplier = 0.9
    # smart_balance uses 1.0

    if due_date is None:
        # No due date – treat as medium urgency
        base = 5
        score += int(base * urgency_multiplier)
        reasons.append(
            f"No due date given → treated as medium urgency (+{int(base * urgency_multiplier)})."
        )
    else:
        days_until_due = (due_date - today).days
        if days_until_due < 0:
            overdue_days = abs(days_until_due)
            base = OVERDUE_BASE_BOOST + min(overdue_days, 7) * 2
            boost = int(base * urgency_multiplier)
            score += boost
            reasons.append(
                f"Overdue by {overdue_days} day(s) → +{boost} (very urgent)."
            )
        elif days_until_due <= DUE_SOON_DAYS:
            base = DUE_SOON_BOOST
            boost = int(base * urgency_multiplier)
            score += boost
            reasons.append(
                f"Due soon (in {days_until_due} day(s)) → +{boost}."
            )
        else:
            base = max(0, 15 - min(days_until_due, 15))
            boost = int(base * urgency_multiplier)
            score += boost
            reasons.append(
                f"Due in {days_until_due} day(s) → +{boost} (moderate urgency)."
            )

    # --- 2. Importance (impact) with strategy weight ---
    importance_weight = BASE_IMPORTANCE_WEIGHT
    if strategy == "high_impact":
        importance_weight = int(BASE_IMPORTANCE_WEIGHT * 1.5)
    elif strategy == "deadline":
        importance_weight = int(BASE_IMPORTANCE_WEIGHT * 0.8)
    elif strategy == "fastest":
        importance_weight = BASE_IMPORTANCE_WEIGHT  # neutral
    # smart_balance uses base

    imp_score = importance * importance_weight
    score += imp_score
    reasons.append(
        f"Importance {importance}/10 with weight {importance_weight} → +{imp_score}."
    )

    # --- 3. Effort (quick wins) with strategy behaviour ---
    if strategy == "fastest":
        if hours <= QUICK_WIN_HOURS:
            bonus = QUICK_WIN_BONUS + 5  # stronger boost
            score += bonus
            reasons.append(f"Fastest-wins: very quick task ({hours}h) → +{bonus}.")
        elif hours >= HEAVY_TASK_HOURS:
            penalty = HEAVY_TASK_PENALTY + 5
            score -= penalty
            reasons.append(f"Fastest-wins: big task ({hours}h) → -{penalty}.")
        else:
            reasons.append(f"Fastest-wins: medium effort ({hours}h) → neutral.")
    else:
        if hours <= QUICK_WIN_HOURS:
            score += QUICK_WIN_BONUS
            reasons.append(f"Quick win ({hours}h) → +{QUICK_WIN_BONUS}.")
        elif hours >= HEAVY_TASK_HOURS:
            score -= HEAVY_TASK_PENALTY
            reasons.append(f"Big task ({hours}h) → -{HEAVY_TASK_PENALTY}.")
        else:
            reasons.append(f"Medium effort ({hours}h) → neutral for effort.")

    # --- 4. Dependencies / blocking & circular deps ---
    if deps:
        score -= 5
        reasons.append(f"Has {len(deps)} dependency/ies → -5 (may be blocked).")
    else:
        reasons.append("No dependencies → easy to start anytime.")

    if blocking_factor > 0:
        # reward tasks that unblock many others
        bonus = blocking_factor * 3
        score += bonus
        reasons.append(
            f"Unblocks {blocking_factor} other task(s) → +{bonus} (good leverage)."
        )

    if in_cycle:
        score -= 20
        reasons.append(
            "Detected potential circular dependency → -20 (needs clarification)."
        )

    explanation = " ".join(reasons)
    return {
        "score": int(score),
        "explanation": explanation,
    }
