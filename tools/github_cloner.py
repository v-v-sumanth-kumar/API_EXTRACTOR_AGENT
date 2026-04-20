import os
import subprocess
import tempfile


def clone_repo(github_url: str, target_dir: str = None) -> str:
    if target_dir is None:
        target_dir = tempfile.mkdtemp(prefix="api_agent_")

    url = github_url.strip()
    if url.startswith("https://github.com") and not url.endswith(".git"):
        url += ".git"
    elif url.startswith("git@github.com:"):
        url = f"https://github.com/{url.replace('git@github.com:', '')}"
    elif "/" in url and not url.startswith("http"):
        url = f"https://github.com/{url}.git"

    repo_name = url.rstrip("/").split("/")[-1].replace(".git", "")
    clone_path = os.path.join(target_dir, repo_name)

    print(f"📥 Cloning {url} → {clone_path}")
    result = subprocess.run(
        ["git", "clone", "--depth=1", url, clone_path],
        capture_output=True, text=True, timeout=120,
    )
    if result.returncode != 0:
        raise RuntimeError(f"Git clone failed:\n{result.stderr}")

    print(f"✅ Cloned successfully")
    return clone_path
