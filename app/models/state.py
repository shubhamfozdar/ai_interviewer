from dataclasses import dataclass
from typing import List, Dict

@dataclass
class InterviewState:
    extracted_content: str
    transcript: str
    questions: List[str]
    answers: List[str]
    score: Dict
