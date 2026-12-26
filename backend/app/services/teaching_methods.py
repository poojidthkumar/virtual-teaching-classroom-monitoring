"""Teaching methods and quiz levels a teacher can choose before the AI writes lessons."""
from dataclasses import dataclass

# key -> instruction for the AI. "standard" adds nothing to the prompts.
METHODS = {
    "standard": "",
    "story": "Teach through one short story with a person from daily life. The story must carry the technical idea.",
    "practical": "Teach by doing: explain what to type, open or build, and what the student sees after each step.",
    "questions": "Teach by asking: lead the student with short questions and answer each one before the next.",
    "exam": "Teach for the board exam: definition first, then the key points, then where marks are usually lost.",
    "simple": "Teach a complete beginner: very short sentences, every technical word explained when it first appears.",
}
LEVELS = {
    "mixed": "",
    "easy": "All questions are easy: recall of facts from the explanation.",
    "medium": "All questions are of medium difficulty: the student must understand the idea, not only recall it.",
    "hard": "All questions are hard: the student must apply the idea to a new situation.",
}
MIN_QUIZ, MAX_QUIZ = 1, 10
OWN_METHOD = "own"                 # the teacher describes the method in own words
MAX_OWN_METHOD = 600


@dataclass(frozen=True)
class LessonOptions:
    method: str = "standard"
    quiz_questions: int = 3
    quiz_level: str = "mixed"
    own_method: str = ""

    def with_method(self, llm_call):
        """The same LLM function, with the teaching method added to every request."""
        rule = METHODS.get(self.method, "")
        if self.method == OWN_METHOD and self.own_method:
            rule = f"{self.own_method}\nThis is about the way of teaching only. Keep the topic and the answer format asked for above."
        if not rule:
            return llm_call

        def call(messages):
            last = {**messages[-1], "content": f"{messages[-1]['content']}\nTeaching method: {rule}\n"}
            return llm_call([*messages[:-1], last])
        return call
