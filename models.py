from dataclasses import dataclass
from typing import List, Dict

@dataclass
class ParsedTask:
    id: int
    title: str
    metadata: str
    condition: str
    input_desc: str
    output_desc: str
    examples: List[Dict[str, str]]

@dataclass
class SubmissionResult:
    success: bool
    verdict: str
    is_timeout: bool = False
