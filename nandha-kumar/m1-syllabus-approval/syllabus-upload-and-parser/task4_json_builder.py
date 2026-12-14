import re
import json
import os

def roman_to_int(roman: str) -> int:
    """ரோமன் எண்களை (I, II, III, IV, V) சாதாரண எண்களாக மாற்றும்"""
    roman_map = {
        'I': 1, 'II': 2, 'III': 3, 'IV': 4, 'V': 5,
        'VI': 6, 'VII': 7, 'VIII': 8, 'IX': 9, 'X': 10
    }
    return roman_map.get(roman.upper().strip(), 0)

def parse_text_to_hierarchy(raw_text: str, subject_name: str = "Unknown Subject") -> dict:
    """
    Raw syllabus text-ஐ எடுத்து Unit-wise மற்றும் Topic-wise
    Structured JSON-ஆக மாற்றும் முக்கிய Function.
    """
    structured_data = {
        "subject": subject_name,
        "total_units": 0,
        "units": []
    }

    unit_pattern = re.compile(r'(?i)UNIT\s*[-:]?\s*([IVX\d]+)\s*[:.-]?\s*(.+)')
    
    lines = raw_text.strip().split('\n')
    current_unit = None
    topic_buffer = []

    for line in lines:
        line = line.strip()
        if not line:
            continue

        match = unit_pattern.match(line)
        if match:
            if current_unit is not None:
                current_unit["topics"] = extract_topics(" ".join(topic_buffer))
                structured_data["units"].append(current_unit)
                topic_buffer = []

            unit_id_raw = match.group(1).strip()
            unit_title = match.group(2).strip()
            
            unit_num = int(unit_id_raw) if unit_id_raw.isdigit() else roman_to_int(unit_id_raw)

            current_unit = {
                "unit_number": unit_num,
                "unit_title": unit_title,
                "topics": []
            }
        else:
            if current_unit is not None:
                topic_buffer.append(line)
    if current_unit is not None:
        current_unit["topics"] = extract_topics(" ".join(topic_buffer))
        structured_data["units"].append(current_unit)

    structured_data["total_units"] = len(structured_data["units"])
    return structured_data

def extract_topics(text_block: str) -> list:
    """
    கமா (,), செமிகோலன் (;), அல்லது புல்லட் பாயிண்ட்களால் பிரிக்கப்பட்ட
    தலைப்புகளைச் சுத்தமான List-ஆக மாற்றும்.
    """
    cleaned_text = re.sub(r'[\(\[]\s*\d+\s*(?:hrs?|hours?)\s*[\)\]]', '', text_block, flags=re.IGNORECASE)
    
    raw_topics = re.split(r'[,;•\n]+', cleaned_text)
    
    topics = []
    for t in raw_topics:
        clean_topic = t.strip(" .-:")
        if len(clean_topic) > 2:
            topics.append(clean_topic)
            
    return topics

def save_syllabus_json(data: dict, output_path: str):
    """உருவாக்கப்பட்ட JSON டேட்டாவை ஃபைலாகச் சேமிக்கும்"""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=4, ensure_ascii=False)
    print(f"✅ Structured JSON successfully saved to: {output_path}")

if __name__ == "__main__":
    sample_parsed_text = """
    UNIT I: INTRODUCTION TO OPERATING SYSTEMS (9 Hrs)
    Concept of Operating Systems, Generations of Operating systems, Types of Operating Systems, OS Services, System Calls, Structure of an OS.

    UNIT II: PROCESS MANAGEMENT (10 Hrs)
    Processes: Definition, Process Relationship, Different states of a Process, Process State transitions, Process Control Block (PCB), Context switching.
    Thread: Definition, Various states, Benefits of threads, Types of threads.

    UNIT III: MEMORY MANAGEMENT (9 Hrs)
    Basic concept, Logical and Physical address map, Memory allocation: Contiguous Memory allocation, Paging, Segmentation.
    """
    result_json = parse_text_to_hierarchy(
        raw_text=sample_parsed_text, 
        subject_name="Operating Systems"
    )
    print(json.dumps(result_json, indent=4))
    save_syllabus_json(result_json, "output/parsed_os_syllabus.json")
