import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

@dataclass
class Config:
    api_key: str = os.getenv("API_KEY", "")
    base_url: str = "https://acmp.ru"
    model_name: str = os.getenv("MODEL_NAME", "xiaomi/mimo-v2-flash:free")

    username: str = os.getenv("ACMP_USERNAME", "")
    password: str = os.getenv("ACMP_PASSWORD", "")
    full_name: str = os.getenv("ACMP_FULL_NAME", "")
    user_id: str = os.getenv("ACMP_USER_ID", "")
    
    start_task: int = 550
    end_task: int = 1000
    max_retries: int = 3

    auth_file: Path = Path("auth.json")

    solutions_dir: Path = Path(os.getenv("SOLUTIONS_DIR", "/home/nekit/Algorithms/solutions/"))
    failed_dir: Path = Path("solutions/failed")

cfg = Config()

cfg.solutions_dir.mkdir(parents=True, exist_ok=True)
if not cfg.failed_dir.exists():
    cfg.failed_dir.mkdir(parents=True)
