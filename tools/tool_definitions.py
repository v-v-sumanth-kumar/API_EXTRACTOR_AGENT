import os
import re

BLACKLISTED_DIRS = {
    'node_modules', '.git', 'dist', 'build', 'out', 'coverage',
    'venv', '__pycache__', '.next', '.nuxt', 'vendor', '.idea',
}

# ── Tool schemas (OpenAI-compatible format) ──

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "list_directory",
            "description": "List files and subdirectories at a given path in the repository. Use '' or '.' for root.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Relative path from repo root"}
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read the contents of a source code file. Returns up to 40000 characters.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Relative file path from repo root"}
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_files",
            "description": "Search for a regex pattern across all source code files. Returns matching lines with file paths. Use to find route registrations, model definitions, etc.",
            "parameters": {
                "type": "object",
                "properties": {
                    "pattern": {"type": "string", "description": "Regex pattern to search for"}
                },
                "required": ["pattern"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "done",
            "description": "Call when you have finished your task. Pass your final result as a JSON string.",
            "parameters": {
                "type": "object",
                "properties": {
                    "result": {"type": "string", "description": "JSON string of your final result"}
                },
                "required": ["result"],
            },
        },
    },
]


# ── Tool execution ──

def execute_tool(name: str, args: dict, repo_path: str) -> str:
    try:
        if name == "list_directory":
            return _list_directory(args.get("path", "."), repo_path)
        elif name == "read_file":
            return _read_file(args["path"], repo_path)
        elif name == "search_files":
            return _search_files(args["pattern"], repo_path)
        elif name == "done":
            return args.get("result", "{}")
    except Exception as e:
        return f"Error: {e}"


def _list_directory(path: str, repo_path: str) -> str:
    target = os.path.join(repo_path, path) if path and path != "." else repo_path
    if not os.path.isdir(target):
        return f"Error: '{path}' is not a directory"
    entries = []
    for entry in sorted(os.listdir(target)):
        if entry.lower() in BLACKLISTED_DIRS:
            continue
        full = os.path.join(target, entry)
        prefix = "[DIR]" if os.path.isdir(full) else "[FILE]"
        entries.append(f"{prefix} {entry}")
    return "\n".join(entries) if entries else "(empty directory)"


def _read_file(path: str, repo_path: str) -> str:
    full = os.path.join(repo_path, path)
    if not os.path.isfile(full):
        return f"Error: '{path}' not found"
    with open(full, "r", encoding="utf-8", errors="ignore") as f:
        content = f.read(40000)
    if len(content) == 40000:
        content += "\n...[TRUNCATED]..."
    return content


def _search_files(pattern: str, repo_path: str) -> str:
    try:
        regex = re.compile(pattern, re.IGNORECASE)
    except re.error as e:
        return f"Invalid regex: {e}"

    matches = []
    code_exts = {'.ts', '.js', '.py', '.java', '.go', '.cs', '.rb', '.php', '.rs', '.kt'}
    for root, dirs, files in os.walk(repo_path):
        dirs[:] = [d for d in dirs if d.lower() not in BLACKLISTED_DIRS]
        for fname in files:
            if os.path.splitext(fname)[1].lower() not in code_exts:
                continue
            fpath = os.path.join(root, fname)
            rel = os.path.relpath(fpath, repo_path)
            try:
                with open(fpath, "r", encoding="utf-8", errors="ignore") as f:
                    for i, line in enumerate(f, 1):
                        if regex.search(line):
                            matches.append(f"{rel}:{i}: {line.rstrip()}")
                            if len(matches) >= 150:
                                return "\n".join(matches) + "\n...[TRUNCATED — too many matches]..."
            except Exception:
                continue
    return "\n".join(matches) if matches else "No matches found."
