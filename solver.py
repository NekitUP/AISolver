import re
from datetime import datetime
from typing import Optional
from openai import OpenAI
from models import ParsedTask

class AISolver:
    def __init__(self, api_key: str, model: str):
        self.model = model
        self.client = OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=api_key,
        )
        self.current_messages = []

    def solve(self, task: ParsedTask, error: Optional[str] = None, attempt: int = 1) -> Optional[str]:

        if attempt == 1:
            prompt = self._build_initial_prompt(task)
            self.current_messages = [
                {"role": "system", "content": "You are a highly skilled competitive programmer. You write efficient Python 3 code. Output ONLY valid python code inside markdown blocks."},
                {"role": "user", "content": prompt}
            ]
        else:
            error_msg = f"Previous solution failed with verdict: '{error}'.\n{self._analyze_error(error)}\nPlease fix the code. Do not output explanations, just the corrected code."
            self.current_messages.append({"role": "user", "content": error_msg})

        start_time = datetime.now().strftime("%H:%M:%S")
        print(f"   [{start_time}] Генерация ({self.model})...")

        try:
            extra_body = {"reasoning": {"enabled": True}}
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=self.current_messages,
                temperature=0.1,
                extra_body=extra_body
            )
            
            msg = response.choices[0].message
            content = msg.content
            
            if not content:
                raise Exception("Пустой ответ от модели")

            self.current_messages.append({"role": "assistant", "content": content})

            return self._extract_code(content)

        except Exception as e:
            print(f"   Ошибка API: {e}")
            return None

    def _build_initial_prompt(self, task: ParsedTask):
        examples_str = ""
        for idx, ex in enumerate(task.examples, 1):
            examples_str += f"Example {idx}:\nInput:\n{ex['input']}\nExpected Output:\n{ex['output']}\n\n"

        return f"""
PROBLEM: {task.title}
CONSTRAINTS: {task.metadata}
DESCRIPTION: {task.condition}
INPUT SPECIFICATION: {task.input_desc}
OUTPUT SPECIFICATION: {task.output_desc}
TEST CASES:
{examples_str}

REQUIREMENTS:
1. Read from 'INPUT.TXT', write to 'OUTPUT.TXT'
2. Use Python 3.
3. Handle edge cases.
4. Output ONLY executable code.
"""

    def _analyze_error(self, error: str) -> str:
        error_lower = error.lower() if error else ""
        if "time limit" in error_lower or "tl" in error_lower:
            return "Hint: Algorithm is too slow. Optimize complexity."
        elif "wrong answer" in error_lower or "wa" in error_lower:
            return "Hint: Check edge cases or formatting."
        elif "compilation error" in error_lower:
            return "Hint: Syntax error."
        return "Analyze the failure and correct logic."

    def _extract_code(self, text):
        marker = "`" * 3
        pattern = marker + r"(?:python)?\s*(.*?)" + marker
        match = re.search(pattern, text, re.DOTALL)
        if match: code = match.group(1).strip()
        else: code = text.strip()
        
        clean = []
        for line in code.split('\n'):
            s = line.strip()
            if s.startswith(marker): continue
            if s.startswith('#') and "Verdict" not in s: continue 
            clean.append(line)
        
        code = '\n'.join(clean)
        if "import " in code:
            idx = code.find("import ")
            if idx == 0 or code[idx-1] == '\n': code = code[idx:]
        elif "with open" in code:
            idx = code.find("with open")
            if idx == 0 or code[idx-1] == '\n': code = code[idx:]
        return code.strip()
