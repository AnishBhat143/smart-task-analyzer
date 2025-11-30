import json
from datetime import date

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from .scoring import calculate_task_score
from .models import Task


def _task_to_dict(task):
    """Convert Task model instance to a plain dict."""
    return {
        "id": task.id,
        "title": task.title,
        "due_date": task.due_date.isoformat() if task.due_date else None,
        "importance": task.importance,
        "estimated_hours": task.estimated_hours,
        "dependencies": task.dependencies or [],
    }


@csrf_exempt
@require_http_methods(["POST"])
def analyze_tasks(request):
    """
    Accepts a POST with JSON body:
      {
        "strategy": "smart" | "fastest" | "high_impact" | "deadline",
        "tasks": [ {...}, {...} ]
      }
    or just: [ {...}, {...} ] for backward compatibility.

    Returns:
      A sorted list (highest score first), each with:
        - original fields
        - score
        - explanation
    """
    try:
        body = request.body.decode("utf-8") or "[]"
        data = json.loads(body)
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON body"}, status=400)

    # Default strategy
    strategy = "smart_balance"

    if isinstance(data, dict):
        tasks_input = data.get("tasks", [])
        raw_strategy = data.get("strategy")
        if isinstance(raw_strategy, str):
            raw_strategy = raw_strategy.lower()
            if raw_strategy in ("fastest", "high_impact", "deadline", "smart_balance"):
                strategy = raw_strategy
    else:
        tasks_input = data  # assume list

    if not isinstance(tasks_input, list):
        return JsonResponse({"error": "Expected a list of tasks"}, status=400)

    # Normalise tasks and assign internal IDs
    normalised = []
    for index, raw_task in enumerate(tasks_input):
        if not isinstance(raw_task, dict):
            continue

        internal_id = raw_task.get("id", index + 1)
        deps = raw_task.get("dependencies", [])
        if not isinstance(deps, list):
            deps = []

        normalised.append({
            "id": internal_id,
            "title": raw_task.get("title", f"Task {index + 1}"),
            "due_date": raw_task.get("due_date"),
            "importance": raw_task.get("importance"),
            "estimated_hours": raw_task.get("estimated_hours"),
            "dependencies": deps,
        })

    # Build dependency graph + reverse graph
    graph = {t["id"]: t["dependencies"] for t in normalised}
    reverse_graph = {t["id"]: [] for t in normalised}
    for t in normalised:
        for dep in t["dependencies"]:
            if dep in reverse_graph:
                reverse_graph[dep].append(t["id"])

    # Detect cycles
    cycle_nodes = _find_cycle_nodes(graph)

    # Score tasks
    scored_tasks = []
    for t in normalised:
        blocking_factor = len(reverse_graph.get(t["id"], []))
        in_cycle = t["id"] in cycle_nodes

        result = calculate_task_score(
            t,
            strategy=strategy,
            blocking_factor=blocking_factor,
            in_cycle=in_cycle,
        )

        scored_tasks.append({
            **t,
            "score": result["score"],
            "explanation": result["explanation"],
        })

    # Sort: higher score first
    scored_tasks.sort(key=lambda task: task["score"], reverse=True)

    return JsonResponse(scored_tasks, safe=False)



@csrf_exempt
@require_http_methods(["GET"])
def suggest_tasks(request):
    """
    Looks at all tasks stored in the database,
    calculates scores (smart_balance strategy),
    and returns top 3 suggestions.
    """
    all_tasks = Task.objects.all()

    # Build normalised list
    normalised = []
    for task in all_tasks:
        t_dict = _task_to_dict(task)
        normalised.append(t_dict)

    # Build graphs
    graph = {t["id"]: t["dependencies"] for t in normalised}
    reverse_graph = {t["id"]: [] for t in normalised}
    for t in normalised:
        for dep in t["dependencies"]:
            if dep in reverse_graph:
                reverse_graph[dep].append(t["id"])

    cycle_nodes = _find_cycle_nodes(graph)

    scored = []
    for t in normalised:
        blocking_factor = len(reverse_graph.get(t["id"], []))
        in_cycle = t["id"] in cycle_nodes

        result = calculate_task_score(
            t,
            strategy="smart_balance",
            blocking_factor=blocking_factor,
            in_cycle=in_cycle,
        )

        scored.append({
            **t,
            "score": result["score"],
            "explanation": result["explanation"],
        })

    # Sort by score desc
    scored.sort(key=lambda task: task["score"], reverse=True)
    top_three = scored[:3]

    # Human-readable summary lines
    lines = []
    for i, t in enumerate(top_three, start=1):
        lines.append(f"{i}. {t['title']} (score {t['score']}): {t['explanation']}")

    summary_text = "Top 3 tasks to focus on today."

    return JsonResponse({
        "summary": summary_text,
        "suggestions": top_three,
        "details": lines,
    })

def _task_to_dict(task):
    """Convert Task model instance to a plain dict."""
    return {
        "id": task.id,
        "title": task.title,
        "due_date": task.due_date.isoformat() if task.due_date else None,
        "importance": task.importance,
        "estimated_hours": task.estimated_hours,
        "dependencies": task.dependencies or [],
    }


def _find_cycle_nodes(graph):
    """
    Detect nodes that are part of any cycle in a directed graph.
    graph: { node_id: [dependency_ids] }
    Returns: set of node_ids that are in at least one cycle.
    """
    visited = set()
    stack = set()
    in_cycle = set()

    def dfs(node):
        if node in stack:
            # Mark everything in the current recursion stack as cyclic
            in_cycle.update(stack)
            return
        if node in visited:
            return
        visited.add(node)
        stack.add(node)
        for nei in graph.get(node, []):
            if nei in graph:
                dfs(nei)
        stack.remove(node)

    for node in graph.keys():
        if node not in visited:
            dfs(node)

    return in_cycle
