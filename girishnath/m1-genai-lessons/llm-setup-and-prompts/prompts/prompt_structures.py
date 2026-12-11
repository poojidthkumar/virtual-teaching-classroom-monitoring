"""
M1-G01: Prompt structures for the GenAI lesson pipeline.
Project: Intelligent Virtual Teaching and Classroom Monitoring System Using Generative AI, Computer Vision, and Holographic Display Technology.
Each prompt has three parts: a system role, a task instruction with
constraints, and a strict JSON output schema so the backend can parse it.
"""

SYSTEM_ROLE = (
    "You are an expert diploma-level computer engineering teacher. "
    "Write clear, accurate, syllabus-aligned content. "
    "Respond ONLY with valid JSON, no extra text."
)

# Used for syllabus analysis: split a syllabus into units/topics/objectives
SYLLABUS_ANALYSIS_TEMPLATE = """
Syllabus text:
\"\"\"
{syllabus_text}
\"\"\"

Task: Extract the units, topics and learning objectives.
Return JSON in exactly this shape:
{{
  "units": [
    {{
      "unit_no": 1,
      "unit_title": "string",
      "topics": ["string"],
      "learning_objectives": ["string"]
    }}
  ]
}}
"""

# Used for lesson plan generation (per topic). Later tasks (M1-G03, G04) build on this.
LESSON_PLAN_TEMPLATE = """
Course: {course_name}
Unit: {unit_title}
Topic: {topic}
Learning objectives: {objectives}

Task: Create a lesson plan for this topic.
Return JSON in exactly this shape:
{{
  "title": "string",
  "explanation": "string (max 300 words)",
  "examples": ["string", "string"],
  "activities": ["string"]
}}
"""


def build_prompt(template: str, **fields) -> dict:
    """Return chat-style messages ready for any LLM API."""
    return {
        "messages": [
            {"role": "system", "content": SYSTEM_ROLE},
            {"role": "user", "content": template.format(**fields)},
        ]
    }


if __name__ == "__main__":
    p = build_prompt(
        SYLLABUS_ANALYSIS_TEMPLATE,
        syllabus_text="Unit 1: Introduction to Python. Variables, loops, functions.",
    )
    print(p["messages"][1]["content"])