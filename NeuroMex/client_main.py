"""
client_main.py - Minimalist, Robust, Parallel Grouping
"""
import argparse
import sys
import json
import time
import re
import uuid
import subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from client_core import Config, compress_video, cut_clip, clean_filename

# ================= 工具函数 =================

def get_video_duration(file_path):
    """获取视频时长(秒)"""
    try:
        cmd = [
            'ffprobe', '-v', 'error', '-show_entries', 'format=duration', 
            '-of', 'default=noprint_wrappers=1:nokey=1', str(file_path)
        ]
        result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        return float(result.stdout.strip())
    except:
        print(f"⚠️ 无法获取时长: {file_path.name}")
        return 0.0

def parse_raw_response(raw_text):
    """
    通用解析器：使用正则提取最外层的 JSON 列表，忽略 AI 的废话
    """
    try:
        # 1. 尝试直接清理 Markdown
        clean_text = raw_text.replace("```json", "").replace("```", "").strip()
        
        # 2. 如果直接解析失败，或者包含非 JSON 内容，使用正则提取 [...]
        # 寻找最外层的方括号对，这能处理 AI 在 JSON 前后加废话的情况
        import re
        match = re.search(r'\[\s*\[.*\]\s*\]', clean_text, re.DOTALL)
        
        if match:
            json_str = match.group(0)
            data = json.loads(json_str)
            return True, data
        else:
            # 兜底：尝试直接解析（有时候 AI 没写最外层括号，但格式是合法的）
            data = json.loads(clean_text)
            return True, data
            
    except json.JSONDecodeError as e:
        return False, f"JSON Decode Error: {e}"
    except Exception as e:
        return False, f"Unknown Parse Error: {e}"

def save_error_log(raw, stage):
    fn = f"ERROR_{stage}_{int(time.time())}.txt"
    Path(fn).write_text(raw, encoding='utf-8')
    print(f"💾 解析失败，原文已存: {fn}")

# ================= Prompt 构造 =================

def construct_rough_prompt(instruction, target_minutes):
    """粗剪 Prompt：强制单纯筛选，禁止叙事，强化时长和理由"""
    return f"""
ROLE: Raw Footage Filter (Rough Cut Assistant).
TASK: Select the best raw segments from the video based on the user's instruction.
TARGET TOTAL DURATION: Approximately {target_minutes:.2f} minutes.

CRITICAL RULES:
1. NO NARRATIVE: Do not try to tell a story. Do not group clips by chapters. Just output a flat list of good clips.
2. DURATION:
   - Minimum 5 seconds per clip.
   - IMPORTANT: Do not make every clip 5 seconds. Capture the FULL interesting event (context -> action -> reaction).
   - Clips should vary in length (e.g., some 10s, some 30s, some 60s) depending on the content.
3. SELECTION CRITERIA:
   - Select moments of High Energy, Humor, Skill, Failure, or Key Info.
   - SKIP boring parts (walking, inventory management, silence).
4. "REASON" FIELD:
   - Must explain the *Entertainment Value* (WHY is it good?), not just a summary.
   - Bad: "Player kills a zombie."
   - Good: "Intense close-call survival moment."
   - Bad: "Player talks to NPC."
   - Good: "Funny dialogue interaction."

INSTRUCTION: {instruction}

OUTPUT FORMAT:
- Return ONLY a single valid JSON array.
- No markdown formatting outside the JSON. No introductory text.
- Structure: Array of Arrays [[filename, start, end, reason], ...]
- Start and End must be in HH:MM:SS format.

Example Output:
[
  ["video1.mp4", "00:01:10", "00:01:45", "Hilarious reaction to a trap"],
  ["video1.mp4", "05:20:00", "05:21:30", "Key plot twist revealed"],
  ["video2.mp4", "00:10:05", "00:10:20", "Showcasing high-level mechanics"]
]
"""

def construct_final_prompt(instruction, final_duration):
    """精剪 Prompt：保持精简"""
    return f"""
TASK: Finalize Video Editing.
INSTRUCTION: {instruction}
TARGET DURATION: {final_duration}

RULES:
1. Output ONLY a valid JSON list. No intro/outro text.
2. Maintain the timeline order.
3. Refine the 'reason' to be a short subtitle or caption idea.

OUTPUT FORMAT:
JSON list of segments: [[filename, reason], [filename, reason], ...]
"""

# ================= 上传核心 =================

def upload_task(files, prompt, stage):
    """单个上传任务（用于线程池）"""
    import client_core
    session = client_core.Config.get_session()
    job_id = str(uuid.uuid4())
    
    files_payload = []
    opened = []
    temp_paths = []

    try:
        # 1. 压缩
        for v in files:
            import tempfile
            td = tempfile.gettempdir()
            # 这里的 clean_filename 只是为了临时文件名安全，不影响 prompt 中的原始文件名
            tp = Path(td) / f"temp_{clean_filename(v.name)}"
            if compress_video(v, tp):
                fh = open(tp, 'rb')
                opened.append(fh)
                # 注意：Prompt中AI看到的文件名是 v.name (带后缀)
                files_payload.append(('files', (v.name, fh, 'video/mp4')))
                temp_paths.append(tp)
        
        if not files_payload: return None

        # 2. 上传
        print(f"🚀 [Job {job_id}] 开始上传 {len(files)} 个文件...")
        resp = session.post(
            f"{Config.SERVER_URL}/submit_job",
            files=files_payload,
            data={'prompt': prompt, 'job_id': job_id},
            timeout=(60, 7200)
        )
        resp.raise_for_status()
        
        if resp.json().get('status') == 'success':
            print(f"✅ [Job {job_id}] 提交成功")
            return job_id
        return None

    except Exception as e:
        print(f"❌ [Job {job_id}] 失败: {e}")
        return None
    finally:
        for f in opened: f.close()
        for p in temp_paths: 
            try: p.unlink() 
            except: pass

# ================= Phase 1: Rough =================

def run_submit_rough():
    print("=== [Phase 1: 粗剪提交 (自动分组/并行)] ===")
    instruction = input("👉 粗剪要求 (Instruction): ").strip()
    
    # 1. 扁平化读取所有视频
    all_videos = []
    total_duration = 0.0
    print("⏳ 正在扫描视频并计算总时长...")
    
    # 支持常见格式，递归搜索
    exts = {'.mp4', '.mov', '.mkv', '.avi'}
    raw_files = [p for p in Config.VIDEO_ROOT.rglob('*') if p.suffix.lower() in exts]
    
    if not raw_files:
        print("❌ videos/ 目录下无视频")
        return

    # 计算时长
    video_meta = [] # (path, duration)
    for v in raw_files:
        d = get_video_duration(v)
        video_meta.append((v, d))
        total_duration += d
    
    print(f"📊 总视频数: {len(raw_files)}, 总时长: {total_duration/60:.2f} 分钟")

    # 2. 自动分组 (贪婪算法: 累计 > 35分钟则切分)
    groups = []
    current_group = []
    current_dur = 0.0
    
    GROUP_LIMIT = 35 * 60 # 35分钟
    
    for v, d in video_meta:
        if current_dur + d > GROUP_LIMIT and current_group:
            # 当前已满，封包
            groups.append({"files": current_group, "duration": current_dur})
            current_group = [(v)]
            current_dur = d
        else:
            current_group.append(v)
            current_dur += d
    
    # 最后一个组
    if current_group:
        groups.append({"files": current_group, "duration": current_dur})

    print(f"✂️ 自动分为 {len(groups)} 组")

    # 3. 并行提交
    job_data = {"jobs": [], "file_mapping": {}}
    # 记录所有文件的绝对路径映射
    for v, _ in video_meta:
        job_data["file_mapping"][v.name] = str(v.resolve())

    futures = []
    with ThreadPoolExecutor(max_workers=3) as executor: # 同时传3个组
        for i, grp in enumerate(groups):
            # 权重计算: 35 * (组时长 / 总时长)
            # 如果总时长很小，就直接按实际时长限制，防止算出 target > 实际
            weight_ratio = grp['duration'] / total_duration if total_duration > 0 else 1
            target_mins = 35 * weight_ratio
            
            prompt = construct_rough_prompt(instruction, target_mins)
            print(f"🔹 Group {i+1}: {len(grp['files'])} Videos, {grp['duration']/60:.1f}m -> Target: {target_mins:.2f}m")
            
            futures.append(executor.submit(upload_task, grp['files'], prompt, 'rough'))

        for f in as_completed(futures):
            jid = f.result()
            if jid:
                job_data["jobs"].append({"job_id": jid})

    Config.STATE_ROUGH.write_text(json.dumps(job_data, indent=2))
    print(f"📝 粗剪任务已保存: {Config.STATE_ROUGH}")

def run_retrieve_rough():
    print("=== [Phase 1: 粗剪接收] ===")
    if not Config.STATE_ROUGH.exists(): return
    
    state = json.loads(Config.STATE_ROUGH.read_text())
    file_map = state.get("file_mapping", {})
    
    import client_core
    session = client_core.Config.get_session()
    Config.CANDIDATE_DIR.mkdir(exist_ok=True)

    all_jobs_completed = True
    for job in state['jobs']:
        job_id = job['job_id']
        print(f"🔍 Checking Job: {job_id}")
        
        try:
            status = session.get(f"{Config.SERVER_URL}/check_status/{job_id}").json().get('status')
            if status == 'completed':
                raw = session.get(f"{Config.SERVER_URL}/get_result/{job_id}").json().get('raw', '')
                ok, res = parse_raw_response(raw)
                
                if not ok:
                    save_error_log(raw, "rough")
                    continue
                
                if not isinstance(res, list): res = [res] if isinstance(res, dict) else []

                for clip in res:
                    # 格式: [filename, start, end, reason]
                    if isinstance(clip, list) and len(clip) >= 3:
                        fname, start, end = clip[0], clip[1], clip[2]
                    elif isinstance(clip, dict):
                        fname, start, end = clip.get('filename'), clip.get('start'), clip.get('end')
                    else: continue
                    
                    if not fname or not start or not end: continue
                    
                    orig_path = file_map.get(fname)
                    if not orig_path:
                        print(f"⚠️ 找不到源文件: {fname}")
                        continue
                    
                    # 命名规则: cand_原始文件名(含后缀)_HHMMSS_HHMMSS.mp4
                    # clean_filename会保留点号: video.mp4 -> video.mp4
                    safe_name = clean_filename(fname) 
                    t_str = f"{start.replace(':','')}_{end.replace(':','')}"
                    out_name = f"cand_{safe_name}_{t_str}.mp4"
                    
                    print(f"✂️ Cutting: {out_name}")
                    cut_clip(Path(orig_path), start, end, Config.CANDIDATE_DIR / out_name)
                    
            elif status == 'failed':
                print("❌ Job Failed")
            else:
                # 如果有job还在处理中，不删除state文件
                all_jobs_completed = False
                print(f"⏳ Job {job_id} still processing...")
        except Exception as e:
            print(f"⚠️ Error: {e}")
            all_jobs_completed = False

    # 如果所有job都已完成或失败，删除state文件
    if all_jobs_completed and Config.STATE_ROUGH.exists():
        Config.STATE_ROUGH.unlink()
        print("🗑️ 粗剪状态文件已删除")

    print("👉 Phase 1 Done.")

# ================= Phase 2: Final =================

def run_submit_final():
    print("=== [Phase 2: 精剪提交] ===")
    cands = list(Config.CANDIDATE_DIR.glob("*.mp4"))
    if not cands:
        print("❌ 无候选视频")
        return
    
    instruction = input("👉 最终要求: ").strip()
    duration = input("👉 最终时长 (如 '3 minutes'): ").strip()
    
    prompt = construct_final_prompt(instruction, duration)
    # 精剪一次性提交所有候选
    job_id = upload_task(cands, prompt, 'final')
    
    if job_id:
        Config.STATE_FINAL.write_text(json.dumps({"job_id": job_id}, indent=2))

def run_retrieve_final():
    print("=== [Phase 2: 精剪结果] ===")
    if not Config.STATE_FINAL.exists(): return
    
    job_id = json.loads(Config.STATE_FINAL.read_text())['job_id']
    import client_core
    session = client_core.Config.get_session()
    
    print(f"🔍 Checking Final Job: {job_id}")
    try:
        status = session.get(f"{Config.SERVER_URL}/check_status/{job_id}").json().get('status')
        if status == 'completed':
            raw = session.get(f"{Config.SERVER_URL}/get_result/{job_id}").json().get('raw', '')
            ok, res = parse_raw_response(raw)
            
            if not ok:
                save_error_log(raw, "final")
                return

            if not isinstance(res, list): res = [res] if isinstance(res, dict) else []
            
            timeline = []
            for item in res:
                # 格式: [filename, reason]
                # filename 此时是 cand_video.mp4_000000_000010.mp4
                if isinstance(item, list) and len(item) >= 2:
                    c_name, reason = item[0], item[1]
                elif isinstance(item, dict):
                    c_name, reason = item.get('filename'), item.get('reason')
                else: continue
                
                # 正则反解: cand_(原始名含后缀)_(Start)_(End).mp4
                # 例如: cand_my.video.mp4_000000_000010.mp4
                # 贪婪匹配中间部分
                match = re.search(r'cand_(.+)_(\d{6})_(\d{6})\.mp4$', c_name)
                
                if match:
                    orig_name = match.group(1)
                    s_raw, e_raw = match.group(2), match.group(3)
                    
                    # 还原时间格式 HH:MM:SS
                    def fmt_t(t): return f"{t[0:2]}:{t[2:4]}:{t[4:6]}"
                    
                    timeline.append([orig_name, fmt_t(s_raw), fmt_t(e_raw), reason])
                else:
                    print(f"⚠️ 无法从文件名解析时间: {c_name}")

            Config.OUTPUT_FILE.write_text(json.dumps({"timeline": timeline}, indent=2, ensure_ascii=False))
            print(f"✅ 最终时间轴已保存: {Config.OUTPUT_FILE}")
            
            # 删除state文件
            if Config.STATE_FINAL.exists():
                Config.STATE_FINAL.unlink()
                print("🗑️ 精剪状态文件已删除")
                
        elif status == 'failed':
            print("❌ Final Job Failed")
            # 删除state文件
            if Config.STATE_FINAL.exists():
                Config.STATE_FINAL.unlink()
                print("🗑️ 精剪状态文件已删除")
        else:
            print(f"⏳ Final Job {job_id} still processing...")
            
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['submit', 'retrieve'])
    parser.add_argument('stage', choices=['rough', 'final'])
    parser.add_argument('--instruction', type=str, default="", help="Prompt instruction")
    parser.add_argument('--duration', type=str, default="30", help="Target duration")
    
    args = parser.parse_args()

    # 重定向 stdout，防止之前的 print 干扰 JSON 输出
    # 建议：把你代码里所有的 print 改成 logging 或者只在最后 print 结果
    # 这里做一个简单的处理：只在 retrieve 成功时 print JSON
    
    if args.stage == 'rough':
        if args.action == 'submit':
            # 假设 run_submit_rough 返回 job_id 或 None
            # 你需要修改 run_submit_rough 让它接受 instruction 参数
            jid = run_submit_rough(args.instruction) 
            if jid: print(f"JOB_ID:{jid}") # 用特殊前缀标记

        elif args.action == 'retrieve':
            # 假设 run_retrieve_rough 返回列表数据而不是直接写文件
            # 你需要修改 run_retrieve_rough 让它返回 data list
            data = run_retrieve_rough() 
            if data:
                print(json.dumps(data)) # 关键：只打印纯 JSON