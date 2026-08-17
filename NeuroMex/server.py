"""
server.py - Multi-Key Rotation & Auto-Schema Fix
"""
import os, json, time, shutil, sqlite3, threading, random
from pathlib import Path
from fastapi import FastAPI, UploadFile, File, Form, BackgroundTasks
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
from google import genai

# === 配置 ===
# 确保 apikeys.json 是一个字符串列表 ["key1", "key2", "key3"...]
try:
    API_KEYS = json.load(open("apikeys.json"))
    if isinstance(API_KEYS, str): API_KEYS = [API_KEYS] # 兼容单key情况
    if not API_KEYS: raise Exception("Empty key list")
except Exception as e:
    print(f"❌ API Key Error: {e}")
    API_KEYS = []

MODEL = "gemini-2.5-flash"
UPLOAD_DIR = Path("server_storage")
DB_PATH = "jobs.db"

# === 数据库工具 (增强版：自动修复Schema) ===
def db_exec(sql, params=(), fetch=False):
    with sqlite3.connect(DB_PATH, timeout=60.0) as conn: # 增加timeout抗并发
        conn.execute("PRAGMA journal_mode=WAL;") 
        cur = conn.execute(sql, params)
        if fetch: return cur.fetchone()
        conn.commit()

def check_and_fix_db():
    """启动时检查数据库结构，防止 'no such column' 错误"""
    db_exec("CREATE TABLE IF NOT EXISTS jobs (job_id TEXT PRIMARY KEY, status TEXT, result TEXT, error TEXT)")
    
    # 检查是否存在 error 列 (处理旧数据库兼容性)
    try:
        db_exec("SELECT error FROM jobs LIMIT 1")
    except sqlite3.OperationalError:
        print("⚠️ Detected old DB schema, adding 'error' column...")
        try:
            db_exec("ALTER TABLE jobs ADD COLUMN error TEXT")
        except: pass # 可能已经存在

def cleanup_loop():
    while True:
        try:
            threshold = time.time() - 86400 
            for item in UPLOAD_DIR.iterdir():
                if item.is_dir() and item.stat().st_mtime < threshold:
                    shutil.rmtree(item, ignore_errors=True)
        except: pass
        time.sleep(3600)

@asynccontextmanager
async def lifespan(app: FastAPI):
    check_and_fix_db()
    UPLOAD_DIR.mkdir(exist_ok=True)
    t = threading.Thread(target=cleanup_loop, daemon=True)
    t.start()
    print(f"🚀 Server started with {len(API_KEYS)} API Keys loaded.")
    yield

app = FastAPI(lifespan=lifespan)

# === 核心业务 (随机轮询 Key) ===
def process_gemini(job_id: str, job_dir: Path, prompt: str):
    db_exec("UPDATE jobs SET status='processing' WHERE job_id=?", (job_id,))
    
    # 🎲 核心修改：随机抽取 Key 实现负载均衡
    if not API_KEYS:
        db_exec("UPDATE jobs SET status='failed', error=? WHERE job_id=?", ("No API Keys available", job_id))
        return

    current_key = random.choice(API_KEYS)
    # 打印 Key 的后4位，方便调试是哪个 Key 出了问题
    print(f"[{job_id}] Using Key ending in ...{current_key[-4:]}")

    client = genai.Client(api_key=current_key, http_options={'timeout': 600000})
    uploaded_files = []

    try:
        paths = list(job_dir.glob("*"))
        print(f"[{job_id}] Uploading {len(paths)} files...")
        
        # 上传文件
        uploaded_files = [client.files.upload(file=p) for p in paths]
        
        # 立即删除本地文件
        shutil.rmtree(job_dir, ignore_errors=True)

        # 等待云端处理
        while True:
            states = [client.files.get(name=f.name).state for f in uploaded_files]
            if all(s == "ACTIVE" for s in states): break
            if any(s == "FAILED" for s in states): raise Exception("Gemini processing failed")
            time.sleep(2)

        # 生成结果
        print(f"[{job_id}] AI Analyzing...")
        resp = client.models.generate_content(model=MODEL, contents=uploaded_files + [prompt])
        
        if not resp.text: raise Exception("Empty Response")
        db_exec("UPDATE jobs SET status='completed', result=? WHERE job_id=?", (resp.text, job_id))
        print(f"[{job_id}] Done.")

    except Exception as e:
        error_str = str(e)
        print(f"[{job_id}] Error: {error_str}")
        
        # 如果是 429 错误，在日志里特别标注一下，提示用户去加 Key
        if "429" in error_str or "RESOURCE_EXHAUSTED" in error_str:
            print(f"⚠️ Key ...{current_key[-4:]} is exhausted! Please add more keys.")
            
        shutil.rmtree(job_dir, ignore_errors=True)
        # 这里现在肯定有 error 列了，不会报错
        db_exec("UPDATE jobs SET status='failed', error=? WHERE job_id=?", (error_str, job_id))
        
    finally:
        for f in uploaded_files:
            try: client.files.delete(name=f.name)
            except: pass

# === 接口 ===

@app.post("/submit_job")
def submit_job(bg: BackgroundTasks, files: list[UploadFile] = File(...), prompt: str = Form(...), job_id: str = Form(...)):
    try:
        job_dir = UPLOAD_DIR / job_id
        job_dir.mkdir(exist_ok=True)
        
        for f in files:
            with open(job_dir / f.filename, "wb") as buffer:
                shutil.copyfileobj(f.file, buffer)

        db_exec("INSERT INTO jobs (job_id, status) VALUES (?, 'queued')", (job_id,))
        bg.add_task(process_gemini, job_id, job_dir, prompt)
        
        return {"status": "success", "job_id": job_id}
    except Exception as e:
        return JSONResponse({"status": "error", "message": str(e)}, 500)

@app.get("/check_status/{job_id}")
def check_status(job_id: str):
    # 这里的查询也加上 error 字段
    row = db_exec("SELECT status, error FROM jobs WHERE job_id=?", (job_id,), fetch=True)
    if not row: return JSONResponse({"error": "Not Found"}, 404)
    return {"status": row[0], "error": row[1]}

@app.get("/get_result/{job_id}")
def get_result(job_id: str):
    row = db_exec("SELECT result FROM jobs WHERE job_id=?", (job_id,), fetch=True)
    return {"raw": row[0] if row and row[0] else ""}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, timeout_keep_alive=300, limit_concurrency=200)