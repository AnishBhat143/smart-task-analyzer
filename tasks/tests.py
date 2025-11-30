from datetime import date, timedelta

from django.test import TestCase

from .scoring import calculate_task_score


class TaskScoringTests(TestCase):
    def test_basic_scoring_importance(self):
        """
        Tasks with higher importance should get a higher score
        when other factors are roughly the same.
        """
        today = date.today()

        low_importance_task = {
            "title": "Low importance",
            "due_date": (today + timedelta(days=5)).isoformat(),
            "importance": 3,
            "estimated_hours": 3,
            "dependencies": [],
        }

        high_importance_task = {
            "title": "High importance",
            "due_date": (today + timedelta(days=5)).isoformat(),
            "importance": 9,
            "estimated_hours": 3,
            "dependencies": [],
        }

        low_score = calculate_task_score(low_importance_task, strategy="smart_balance")[
            "score"
        ]
        high_score = calculate_task_score(high_importance_task, strategy="smart_balance")[
            "score"
        ]

        self.assertTrue(
            high_score > low_score,
            msg=f"Expected high importance task to score higher, got {high_score} <= {low_score}",
        )

    def test_overdue_task_has_higher_priority_than_future_task(self):
        """
        Overdue tasks must receive a higher score than a similar future task
        because of urgency.
        """
        today = date.today()

        future_task = {
            "title": "Future Task",
            "due_date": (today + timedelta(days=5)).isoformat(),
            "importance": 8,
            "estimated_hours": 2,
            "dependencies": [],
        }

        overdue_task = {
            "title": "Overdue Task",
            "due_date": (today - timedelta(days=3)).isoformat(),
            "importance": 5,
            "estimated_hours": 2,
            "dependencies": [],
        }

        future_score = calculate_task_score(future_task, strategy="deadline")["score"]
        overdue_score = calculate_task_score(overdue_task, strategy="deadline")["score"]

        self.assertTrue(
            overdue_score > future_score,
            msg=f"Expected overdue task score {overdue_score} to be > future task score {future_score}",
        )

    def test_dependencies_reduce_score(self):
        """
        A task with dependencies should have a lower score than an equivalent
        task without dependencies (because it might be blocked).
        """
        today = date.today()

        no_deps = {
            "title": "No deps",
            "due_date": (today + timedelta(days=2)).isoformat(),
            "importance": 7,
            "estimated_hours": 3,
            "dependencies": [],
        }

        with_deps = {
            "title": "With deps",
            "due_date": (today + timedelta(days=2)).isoformat(),
            "importance": 7,
            "estimated_hours": 3,
            "dependencies": [1, 2],
        }

        score_no_deps = calculate_task_score(no_deps, strategy="high_impact")["score"]
        score_with_deps = calculate_task_score(with_deps, strategy="high_impact")["score"]

        self.assertTrue(
            score_no_deps > score_with_deps,
            msg=f"Expected task without deps ({score_no_deps}) > task with deps ({score_with_deps})",
        )
