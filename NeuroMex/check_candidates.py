#!/usr/bin/env python3
"""
检查现有candidate文件的工具
"""

import json
from pathlib import Path
from genlog_c import Config

def check_candidates():
    """检查候选文件"""
    
    print("📁 Checking candidates...")
    
    # 检查候选目录
    candidates_dir = Config.CANDIDATE_DIR
    print(f"Candidates directory: {candidates_dir}")
    
    if not candidates_dir.exists():
        print("❌ Candidates directory does not exist!")
        return
    
    # 获取候选文件
    candidates = [p for p in candidates_dir.iterdir() 
                   if p.suffix.lower() in Config.VIDEO_EXTS and p.is_file()]
    
    if not candidates:
        print("❌ No candidate files found!")
        return
    
    print(f"\n🎬 Found {len(candidates)} candidate files:")
    total_size = 0
    
    for i, candidate in enumerate(sorted(candidates), 1):
        size_mb = candidate.stat().st_size / (1024 * 1024)
        total_size += candidate.stat().st_size
        print(f"  {i:2d}. {candidate.name:<30} {size_mb:6.1f} MB")
    
    total_size_mb = total_size / (1024 * 1024)
    print(f"\n📊 Total size: {total_size_mb:.1f} MB")
    
    # 检查输出文件
    output_file = Config.OUTPUT_FILE
    if output_file.exists():
        print(f"\n💾 Existing output file found: {output_file}")
        try:
            with open(output_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                if 'timeline' in data:
                    print(f"   Contains {len(data['timeline'])} timeline segments")
        except Exception as e:
            print(f"   Error reading output file: {e}")
    else:
        print(f"\n📄 No existing output file")
    
    print("\n✅ Check complete!")

if __name__ == "__main__":
    check_candidates()