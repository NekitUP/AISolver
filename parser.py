import re
import requests
from bs4 import BeautifulSoup
from typing import Optional
from models import ParsedTask

class ACMPParser:
    def __init__(self, base_url: str):
        self.base_url = base_url
        self.session = requests.Session()
        self.session.headers.update({'User-Agent': 'Mozilla/5.0'})

    def get_task(self, task_id: int) -> Optional[ParsedTask]:
        print(f"    Парсинг задачи {task_id}...", end="", flush=True)
        url = f"{self.base_url}/index.asp?main=task&id_task={task_id}"
        
        try:
            resp = self.session.get(url, timeout=15)
            resp.encoding = 'windows-1251'
            if resp.status_code != 200: 
                print(" Ошибка доступа")
                return None
            
            soup = BeautifulSoup(resp.text, 'html.parser')
            candidates = soup.find_all('td')
            task_td = None
            min_length = 10**9
            
            for td in candidates:
                text = td.get_text()
                if "Входные данные" in text and "Выходные данные" in text:
                    if len(text) < min_length:
                        min_length = len(text)
                        task_td = td
            
            if not task_td:
                print(" Не найдено условие")
                return None

            full_text = task_td.get_text(separator='\n', strip=True)
            title_tag = task_td.find('h1')
            title = title_tag.get_text(strip=True) if title_tag else f"Задача {task_id}"
            
            meta = ""
            meta_match = re.search(r'\((Время:.*?Память:.*?Сложность:.*?)\)', full_text, re.IGNORECASE)
            if meta_match: meta = meta_match.group(1)

            clean = full_text
            if title: clean = clean.replace(title, "")
            if meta: clean = clean.replace(meta, "")
            clean = re.sub(r'ЗАДАЧА №\d+', '', clean).strip()
            clean = re.sub(r'^\(\)\s*', '', clean).strip()
            
            parts = re.split(r'\n\s*(?:Входные данные|Input)\s*\n', clean, maxsplit=1, flags=re.IGNORECASE)
            condition = parts[0].strip()
            input_desc, output_desc = "Не указано", "Не указано"
            
            if len(parts) > 1:
                parts2 = re.split(r'\n\s*(?:Выходные данные|Output)\s*\n', parts[1], maxsplit=1, flags=re.IGNORECASE)
                input_desc = parts2[0].strip()
                if len(parts2) > 1:
                    parts3 = re.split(r'\n\s*(?:Пример|Примеры|Sample)\s*', parts2[1], maxsplit=1, flags=re.IGNORECASE)
                    output_desc = parts3[0].strip()

            input_desc = input_desc.replace('\n', ' ')
            output_desc = output_desc.replace('\n', ' ')
            condition = condition.replace('\n', ' ')

            examples = []
            inner_tables = task_td.find_all('table')
            for tbl in inner_tables:
                rows = tbl.find_all('tr')
                if len(rows) < 2: continue
                h = rows[0].get_text(strip=True).upper()
                if ("INPUT.TXT" in h and "OUTPUT.TXT" in h) or ("ВВОД" in h and "ВЫВОД" in h):
                    for row in rows[1:]:
                        cols = row.find_all('td')
                        inp, out = "", ""
                        if len(cols) >= 3:
                            inp = cols[1].get_text(separator='\n', strip=True)
                            out = cols[2].get_text(separator='\n', strip=True)
                        elif len(cols) == 2:
                            inp = cols[0].get_text(separator='\n', strip=True)
                            out = cols[1].get_text(separator='\n', strip=True)
                        if inp or out: examples.append({"input": inp, "output": out})
                    break

            print(" OK")
            return ParsedTask(id=task_id, title=title, metadata=meta, condition=condition, 
                            input_desc=input_desc, output_desc=output_desc, examples=examples)
        except Exception as e:
            print(f" Ошибка парсера: {e}")
            return None

    def close(self):
        self.session.close()
