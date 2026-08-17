import json
import random
import os

FILE_PATH = 'apikeys.json'

def shuffle_file():
    # 1. 检查文件是否存在
    if not os.path.exists(FILE_PATH):
        print(f"❌ 错误: 找不到文件 {FILE_PATH}")
        return

    # 2. 读取文件
    try:
        with open(FILE_PATH, 'r', encoding='utf-8') as f:
            keys = json.load(f)
    except Exception as e:
        print(f"❌ JSON 读取失败: {e}")
        return

    # 3. 校验格式
    if not isinstance(keys, list):
        print("❌ 错误: apikeys.json 的内容必须是一个列表 (Array)！")
        return

    count = len(keys)
    if count < 2:
        print("⚠️ Key 数量太少，不需要打乱。")
        return

    print(f"🔍 读取到 {count} 个 Key")
    
    # 4. 执行打乱 (In-place shuffle)
    random.shuffle(keys)
    
    # 5. 写回文件
    try:
        with open(FILE_PATH, 'w', encoding='utf-8') as f:
            # indent=4 让 json 保持美观的缩进格式
            json.dump(keys, f, indent=4, ensure_ascii=False)
        
        print("✅ 成功！Key 顺序已随机打乱并保存。")
        print(f"🔑 新的第一个 Key 是: {keys[0][:10]}...")
        
    except Exception as e:
        print(f"❌ 写入文件失败: {e}")

if __name__ == "__main__":
    shuffle_file()