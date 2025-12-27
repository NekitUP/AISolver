from config import cfg
from parser import ACMPParser
from solver import AISolver
from submitter import ACMPSubmitter

def main():

    parser = ACMPParser(cfg.base_url)
    solver = AISolver(cfg.api_key, cfg.model_name)

    with ACMPSubmitter() as sub:
        if not sub.page: return

        online_solved = sub.get_online_solved_tasks(cfg.user_id)
        solved_ids = online_solved 
        print(f" Всего решенных на сайте: {len(solved_ids)}")

        for task_id in range(cfg.start_task, cfg.end_task + 1):
            print(f"\n{'='*50}")
            print(f" Задача {task_id}")
            
            if task_id in solved_ids:
                print(f"    Задача {task_id} уже решена (ACMP Status)!")
                continue

            task = parser.get_task(task_id)
            if not task: continue

            sub.open_task_view(task_id)
            solved = False
            code = None
            error = None
            timeout_count = 0

            for i in range(cfg.max_retries):
                print(f"\n    Попытка {i+1}...")
                
                code = solver.solve(task, error, attempt=i+1)
                
                if not code:
                    print("    Не удалось сгенерировать код")
                    break
                
                print(f"    Код сгенерирован ({len(code)} симв). Отправка...")
                if sub.submit(task_id, code):
                    res = sub.check_result(task_id)
                    print(f"    Вердикт: {res.verdict}")
                    
                    if res.success:
                        print("    УСПЕХ!")
                        filename = f"N{task_id:04d}.py"
                        with open(cfg.solutions_dir / filename, "w", encoding="utf-8") as f:
                            f.write(code)
                        solved = True
                        solved_ids.add(task_id)
                        break
                    elif res.is_timeout:
                        timeout_count += 1
                        if timeout_count >= 2:
                            print("    Два таймаута подряд - пропуск задачи")
                            break
                        else:
                            print("    Повторная отправка...")
                            continue
                    else:
                        timeout_count = 0
                        fail_path = cfg.failed_dir / f"task_{task_id}_attempt_{i+1}_fail.py"
                        with open(fail_path, "w", encoding="utf-8") as f:
                            f.write(f"# Verdict: {res.verdict}\n\n{code}")

                        error = res.verdict
            
            if not solved:
                print(f"    Пропуск задачи {task_id}")

    parser.close()

if __name__ == "__main__":
    main()
