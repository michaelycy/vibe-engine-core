import hashlib
import json
import os
import re
from datetime import datetime

RESOURCE_ID_PATTERN = re.compile(r"^[A-Z0-9]+(?:-[A-Z0-9]+)*$")


def now_str():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def make_result(success, message, **data):
    result = {"success": success, "message": message}
    result.update(data)
    return result


# 统一使用 UTF-8 JSON 写盘，保证元数据结构稳定，便于后续扩展。
def write_json_file(file_path, payload):
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)


# 通过内容哈希判断 Spec 或 Context 是否发生了实质变化，方便排查索引和上下文失效问题。
def get_file_sha256(file_path):
    if not os.path.exists(file_path):
        return ""
    with open(file_path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


# 当前版本将 `system_spec.md` 按 `##` 二级标题切块，作为向量检索的最小语义单元。
def parse_markdown_sections(file_path):
    if not os.path.exists(file_path):
        return []
    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()
    sections = re.split(r"\n(?=## )", content)
    return [sec.strip() for sec in sections if sec.strip()]


def normalize_lines(value):
    if value is None:
        return []
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    text = str(value).strip()
    if not text:
        return []
    lines = [line.strip("- ").strip() for line in text.splitlines()]
    return [line for line in lines if line]


# 文件名会回写到业务项目目录里，这里统一做一次清洗，避免出现跨平台不兼容字符。
def sanitize_filename(value):
    cleaned = re.sub(r"[^\w\u4e00-\u9fff-]+", "_", value.strip(), flags=re.UNICODE)
    cleaned = re.sub(r"_+", "_", cleaned).strip("._")
    return cleaned or "untitled"


def next_sequential_id(prefix, directories):
    max_num = 0
    pattern = re.compile(rf"{re.escape(prefix)}-(\d+)")
    for directory in directories:
        if not os.path.exists(directory):
            continue
        for file_name in os.listdir(directory):
            match = pattern.match(file_name)
            if match:
                max_num = max(max_num, int(match.group(1)))
    return f"{prefix}-{max_num + 1:03d}"


def is_valid_resource_id(value):
    return bool(RESOURCE_ID_PATTERN.fullmatch(str(value or "").strip()))


def validate_resource_id(resource_id, label):
    normalized = str(resource_id or "").strip()
    if not normalized:
        return False, f"❌ {label} 不能为空。"
    if not is_valid_resource_id(normalized):
        return (
            False,
            f"❌ {label} 格式非法：仅允许大写字母、数字和连字符，且不能包含路径片段。",
        )
    return True, normalized


def extract_markdown_resource_id(file_name):
    if not file_name.endswith(".md"):
        return ""
    stem = file_name[:-3]
    if "_" in stem:
        return stem.split("_", 1)[0]
    return stem


def find_markdown_file_by_id(directory, resource_id):
    if not os.path.exists(directory):
        return None
    for file_name in sorted(os.listdir(directory)):
        if extract_markdown_resource_id(file_name) == resource_id:
            return os.path.join(directory, file_name)
    return None


def format_bullet_section(title, items, empty_text):
    content = [f"## {title}"]
    if items:
        content.extend([f"- {item}" for item in items])
    else:
        content.append(empty_text)
    return "\n".join(content)
