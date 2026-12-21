from pydantic import BaseModel


class TopicOut(BaseModel):
    id: int
    topic_name: str
    lesson_count: int = 0


class UnitOut(BaseModel):
    unit_name: str
    topics: list[TopicOut]


class CourseTopicsOut(BaseModel):
    course_id: int
    course_name: str
    syllabus_status: str
    topic_count: int
    units: list[UnitOut]
