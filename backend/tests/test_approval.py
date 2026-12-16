"""Lesson approval API tests.

The lesson review and approval endpoints (Draft -> Approved / Rejected) belong
to task M1-T05 and are not in the backend yet. These tests are skipped until
those routes exist, so the test report shows the gap instead of hiding it.
"""
import pytest

from app.main import app

APPROVAL_ROUTES = [r.path for r in app.routes if "approv" in getattr(r, "path", "")]

pytestmark = pytest.mark.skipif(
    not APPROVAL_ROUTES,
    reason="Lesson approval API (M1-T05) not implemented yet",
)


def test_only_teachers_can_approve_lessons():
    """To be written with the approval API: teacher 200, student 403, no token 401."""
    pytest.fail("Write approval tests now that the approval routes exist: " + ", ".join(APPROVAL_ROUTES))
