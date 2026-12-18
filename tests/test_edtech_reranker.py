from datetime import date

from src.edtech_reranker import Course, RerankRequest, active_courses


def test_expired_course_is_removed_before_ranking() -> None:
    courses = (
        Course("late", "Old lab", "Past delivery", "online", date(2026, 1, 1), "weekly"),
        Course("open", "Biology lab", "Active delivery", "hybrid", date(2026, 12, 1), "weekly"),
    )
    request = RerankRequest("late biology lab", date(2026, 12, 15), courses)

    result = active_courses(request, date(2026, 10, 25))

    assert [course.course_id for course in result] == ["open"]
