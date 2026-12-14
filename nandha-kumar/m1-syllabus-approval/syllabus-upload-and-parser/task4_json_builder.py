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

    # Unit தலைப்புகளைக் கண்டறியும் Regex (எ.கா: UNIT I:, UNIT-1, UNIT II -)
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
            # முந்தைய Unit இருந்தால், அதன் topics-ஐச் சேமித்துவிட்டு அடுத்த Unit-க்குச் செல்லவும்
            if current_unit is not None:
                current_unit["topics"] = extract_topics(" ".join(topic_buffer))
                structured_data["units"].append(current_unit)
                topic_buffer = []

            unit_id_raw = match.group(1).strip()
            unit_title = match.group(2).strip()
            
            # Unit எண்ணை integer-ஆக மாற்றுதல்
            unit_num = int(unit_id_raw) if unit_id_raw.isdigit() else roman_to_int(unit_id_raw)

            current_unit = {
                "unit_number": unit_num,
                "unit_title": unit_title,
                "topics": []
            }
        else:
            # Unit தலைப்புக்குக் கீழே உள்ள பாடத் தலைப்புகளைச் சேகரித்தல்
            if current_unit is not None:
                topic_buffer.append(line)

    # கடைசி Unit-ஐச் சேர்த்தல்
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
    # தேவையற்ற மணி நேரக் குறிப்புகளை (எ.கா: [9 Hrs], (10 Hours)) நீக்குதல்
    cleaned_text = re.sub(r'[\(\[]\s*\d+\s*(?:hrs?|hours?)\s*[\)\]]', '', text_block, flags=re.IGNORECASE)
    
    # கமா, செமிகோலன் அல்லது புல்லட் அடிப்படையில் பிரித்தல்
    raw_topics = re.split(r'[,;•\n]+', cleaned_text)
    
    topics = []
    for t in raw_topics:
        clean_topic = t.strip(" .-:")
        # மிகச்சிறிய தேவையற்ற எழுத்துக்களைத் தவிர்த்தல்
        if len(clean_topic) > 2:
            topics.append(clean_topic)
            
    return topics

def save_syllabus_json(data: dict, output_path: str):
    """உருவாக்கப்பட்ட JSON டேட்டாவை ஃபைலாகச் சேமிக்கும்"""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=4, ensure_ascii=False)
    print(f"✅ Structured JSON successfully saved to: {output_path}")


# --- சோதனை செய்து பார்ப்பதற்கான பகுதி (Test Execution) ---
if __name__ == "__main__":
    # Task 3 (M1-N03)-ல் இருந்து கிடைத்த மாதிரி (Sample) Syllabus Text
    sample_parsed_text = """
    UNIT I: INTRODUCTION TO OPERATING SYSTEMS (9 Hrs)
    Concept of Operating Systems, Generations of Operating systems, Types of Operating Systems, OS Services, System Calls, Structure of an OS.

    UNIT II: PROCESS MANAGEMENT (10 Hrs)
    Processes: Definition, Process Relationship, Different states of a Process, Process State transitions, Process Control Block (PCB), Context switching.
    Thread: Definition, Various states, Benefits of threads, Types of threads.

    UNIT III: MEMORY MANAGEMENT (9 Hrs)
    Basic concept, Logical and Physical address map, Memory allocation: Contiguous Memory allocation, Paging, Segmentation.
    """

    # JSON-ஆக மாற்றுதல்
    result_json = parse_text_to_hierarchy(
        raw_text=sample_parsed_text, 
        subject_name="Operating Systems"
    )

    # Terminal-ல் Output-ஐப் பார்த்தல்
    print(json.dumps(result_json, indent=4))

    # ஃபைலாகச் சேமித்தல்
    save_syllabus_json(result_json, "output/parsed_os_syllabus.json")
    