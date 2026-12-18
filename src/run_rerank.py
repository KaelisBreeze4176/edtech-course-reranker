from __future__ import annotations

import json
import sys
from datetime import date

from .edtech_reranker import Course, InfraiReranker, RerankRequest, rank_courses


def main() -> None:
    query = " ".join(sys.argv[1:]) or "late biology lab"
    request = RerankRequest(
        query=query,
        learner_deadline=date(2026, 12, 15),
        courses=(
            Course("bio-lab", "Biology lab practice", "Weekly wet-lab preparation and reports", "hybrid", date(2026, 11, 30), "weekly"),
            Course("history", "Modern history", "Seminar readings and source analysis", "online", date(2026, 10, 1), "monthly"),
            Course("stats", "Applied statistics", "Exercises for interpreting study data", "online", date(2026, 12, 20), "weekly"),
        ),
    )
    ranked = rank_courses(request, InfraiReranker(), date.today())
    print(json.dumps([course.__dict__ | {"deadline": course.deadline.isoformat()} for course in ranked], indent=2))


if __name__ == "__main__":
    main()
