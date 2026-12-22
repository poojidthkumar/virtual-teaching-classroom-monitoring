# Import every model here so that it is registered on Base.metadata.
from app.models.course import Course  # noqa: F401
from app.models.enrollment import Enrollment, LessonProgress  # noqa: F401
from app.models.generation import GenerationJob  # noqa: F401
from app.models.lesson import Lesson, LessonApproval, Topic  # noqa: F401
from app.models.user import User  # noqa: F401
