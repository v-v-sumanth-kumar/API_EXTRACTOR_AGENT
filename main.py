import argparse
from dotenv import load_dotenv

load_dotenv()

from tools.github_cloner import clone_repo
from agent.orchestrator import run_orchestrator
from tools.report_generator import generate_report


def main():
    parser = argparse.ArgumentParser(description="AI API Extractor Agent — extracts API endpoints from any GitHub repo")
    parser.add_argument("--url", required=True, help="GitHub repository URL")
    parser.add_argument("--local", default=None, help="Path to already-cloned repo (skips git clone)")
    parser.add_argument("--output", default="./output", help="Output directory for reports")
    args = parser.parse_args()

    # 1. Clone or use local
    repo_path = args.local if args.local else clone_repo(args.url)

    # 2. Run the multi-agent orchestrator
    endpoints = run_orchestrator(repo_path, args.url)

    # 3. Generate reports
    if endpoints:
        json_path, html_path = generate_report(endpoints, args.url, args.output)
        print(f"\n{'='*60}")
        print(f"✨ Done! Extracted {len(endpoints)} API endpoints.")
        print(f"📄 JSON: {json_path}")
        print(f"🌐 HTML: {html_path}")
        print(f"{'='*60}")
    else:
        print("\n❌ No API endpoints found.")


if __name__ == "__main__":
    main()
