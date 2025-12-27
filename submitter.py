import os
import time
import re
from pathlib import Path
from typing import Set
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright
from models import SubmissionResult
from config import cfg

class ACMPSubmitter:
    def __init__(self):
        self.u = cfg.username
        self.p = cfg.password
        self.fn = cfg.full_name
        self.af = cfg.auth_file
        self.pw = None
        self.browser = None
        self.context = None
        self.page = None

    def __enter__(self):
        self.start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.stop()

    def start(self):
        self.pw = sync_playwright().start()
        if self.af.exists():
            self.browser = self.pw.chromium.launch(headless=False)
            self.context = self.browser.new_context(storage_state=str(self.af))
        else:
            self.browser = self.pw.chromium.launch(headless=False)
            self.context = self.browser.new_context()
        
        self.page = self.context.new_page()
        self.page.goto(cfg.base_url)
        if not self.is_logged_in(): self.login()

    def login(self):
        print(" Вход...")
        try:
            self.page.fill("input[name='lgn']", self.u)
            self.page.fill("input[name='password']", self.p)
            self.page.press("input[name='password']", "Enter")
            self.page.wait_for_load_state("networkidle")
        except: pass
        
        if not self.is_logged_in():
            print(" Войдите вручную (45 сек)...")
            time.sleep(45)
        self.context.storage_state(path=str(self.af))

    def is_logged_in(self):
        return self.page.locator("input[name='lgn']").count() == 0
    
    def get_online_solved_tasks(self, user_id: str) -> Set[int]:
        print(f"Парсинг профиля ID: {user_id}")
        try:
            self.page.goto(f"{cfg.base_url}/index.asp?main=user&id={user_id}")
            self.page.wait_for_load_state("domcontentloaded")
            soup = BeautifulSoup(self.page.content(), "html.parser")
            solved = set()

            labels = soup.find_all(string=re.compile("Решенные задачи"))
            for label in labels:
                parent = label.parent
                if parent:
                    for link in parent.find_all('a'):
                        txt = link.get_text().strip()
                        if txt.isdigit():
                            solved.add(int(txt))
                    next_p = parent.find_next('p', class_='text')
                    if next_p:
                        for link in next_p.find_all('a'):
                            txt = link.get_text().strip()
                            if txt.isdigit():
                                solved.add(int(txt))
            
            print(f"   На профиле найдено решенных: {len(solved)}")
            return solved
        except Exception as e:
            print(f"   Ошибка парсинга профиля: {e}")
            return set()

    def open_task_view(self, task_id):
        try: self.page.goto(f"{cfg.base_url}/index.asp?main=task&id_task={task_id}")
        except: pass

    def submit(self, task_id, code):
        filename = f"sol_{task_id}.py"
        with open(filename, "w", encoding='utf-8') as f: f.write(code)
        
        try:
            if f"id_task={task_id}" not in self.page.url:
                self.page.goto(f"{cfg.base_url}/index.asp?main=task&id_task={task_id}")
            
            try:
                select = self.page.locator("select[name='lang']")
                if select.count() > 0:
                    for label in ["Python 3.12.1", "Python 3", "Python"]:
                        if select.locator(f"option:has-text('{label}')").count() > 0:
                            select.select_option(label=label)
                            break
            except: pass

            self.page.set_input_files("input[type='file']", os.path.abspath(filename))
            
            submit_btn = self.page.locator("input[type='submit'][value='Отправить']")
            if submit_btn.count() > 0:
                with self.page.expect_navigation(timeout=15000):
                    submit_btn.click()
            else:
                self.page.evaluate("document.querySelector('input[type=\"file\"]').form.submit()")
                time.sleep(2)
            return True
            
        except Exception as e:
            print(f" Ошибка отправки: {e}")
            return False
        finally:
            if os.path.exists(filename): os.remove(filename)

    def check_result(self, task_id):
        print("   Проверка...", end="", flush=True)
        for _ in range(15):
            try:
                self.page.reload()
                rows = self.page.locator("table.main tr").all()
                for row in rows[1:]:
                    cells = row.locator("td").all()
                    if len(cells) < 7: continue
                    
                    author = cells[2].inner_text().strip()
                    task_str = cells[3].inner_text().strip()
                    verdict = cells[5].inner_text().strip()
                    test_num = cells[6].inner_text().strip()
                    
                    try: current_id = int(task_str)
                    except: continue

                    if (self.fn in author or self.u in author) and current_id == task_id:
                        status = verdict.lower()
                        if any(w in status for w in ["wait", "compil", "run", "test", "ожид", "queu"]) and "error" not in status:
                            print(".", end="", flush=True)
                            break
                        print("")
                        full_msg = verdict
                        if test_num: full_msg += f" (Test {test_num})"
                        return SubmissionResult("accepted" in status, full_msg, is_timeout=False)
            except: pass
            time.sleep(2)
        print("")
        return SubmissionResult(False, "Timeout", is_timeout=True)

    def stop(self):
        if self.pw: self.pw.stop()
