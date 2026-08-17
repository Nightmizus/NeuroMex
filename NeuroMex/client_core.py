"""
client_core.py - Config & Utils (保持不变)
"""
import re
import requests
import subprocess
import platform
from pathlib import Path
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

class Config:
    SERVER_URL = "http://142.171.172.124:8000"
    BASE_DIR = Path(__file__).parent
    VIDEO_ROOT = BASE_DIR / "videos"         
    CANDIDATE_DIR = BASE_DIR / "candidates"  
    OUTPUT_FILE = BASE_DIR / "final_timeline.json"
    
    # 状态文件区分
    STATE_ROUGH = BASE_DIR / "state_rough.json"
    STATE_FINAL = BASE_DIR / "state_final.json"
    
    FONT_PATH = "C\\:/Windows/Fonts/arial.ttf" if platform.system() == "Windows" else "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

    @staticmethod
    def get_session():
        session = requests.Session()
        retries = Retry(total=3, backoff_factor=1, status_forcelist=[500, 502, 503, 504])
        session.mount('http://', HTTPAdapter(max_retries=retries))
        # 设置默认超时：连接超时30秒，读取超时7200秒(2小时)
        session.timeout = (30, 7200)
        return session

def clean_filename(name: str) -> str:
    return re.sub(r'[^a-zA-Z0-9._-]', '', Path(name).name)

def compress_video(input_path: Path, temp_path: Path) -> bool:
    safe_name = clean_filename(str(input_path))
    font = Config.FONT_PATH
    filters = [
        "fps=1,scale=-2:720",
        f"drawtext=fontfile='{font}':text='SRC\\: {safe_name}':x=10:y=10:fontsize=24:fontcolor=white:box=1:boxcolor=0x00000099"
    ]
    cmd = ['ffmpeg', '-y', '-i', str(input_path), '-vf', ",".join(filters), 
           '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '32', '-an', str(temp_path)]
    try:
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        return True
    except:
        return False

def cut_clip(source: Path, start: str, end: str, output_path: Path) -> bool:
    cmd = ['ffmpeg', '-y', '-ss', start, '-to', end, '-i', str(source),
           '-c:v', 'libx264', '-preset', 'medium', '-crf', '23', '-c:a', 'aac', str(output_path)]
    try:
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        return True
    except:
        return False