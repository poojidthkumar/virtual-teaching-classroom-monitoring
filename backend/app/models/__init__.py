# Import every model here so that it is registered on Base.metadata.
from app.models.classroom import CourseLook, CoursePost, LessonReference, LogEntry, TeacherTask  # noqa: F401
from app.models.course import Course  # noqa: F401
from app.models.device import DeviceStatus  # noqa: F401
from app.models.enrollment import Enrollment, LessonPosition, LessonProgress  # noqa: F401
from app.models.teaching_options import OwnTeachingMethod, TeachingOptions  # noqa: F401
from app.models.generation import GenerationJob  # noqa: F401
from app.models.lesson import Lesson, LessonApproval, LessonTranslation, Topic  # noqa: F401
from app.models.monitoring import ClassroomEvent, ClassroomSession, Question  # noqa: F401
from app.models.user import User  # noqa: F401
