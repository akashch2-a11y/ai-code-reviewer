#!/usr/bin/env python3
"""
Main runner for AI Code Reviewer:
- runs static analysis (pylint, bandit)
- prepares context and calls AI review (optional)
- outputs a Markdown report and can post to PR via GitHub
"""

import argparse
import subprocess
import json
import os
import textwrap
from pathlib import Path
from ai_client import AIClient
from github_commenter import GitHubCommenter

# ---------- Helpers: run shell commands ----------
def run_cmd(cmd, cwd=None):
    """Run shell command and return (returncode, stdout, stderr)"""
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, cwd=cwd)
    out, err = proc.communicate()
    return proc.returncode, out.strip(), err.strip()

# ---------- Static checks ----------
def run_pylint(file_paths):
    """Run pylint programmatically via CLI and return output (text)"""
    cmd = ["pylint", "--output-format=json"] + file_paths
    rc, out, err = run_cmd(cmd)
    if out:
        try:
            parsed = json.loads(out)
            return parsed
        except Exception:
            # fallback: raw text
            return [{"raw": out}]
    return []

def run_bandit(file_paths):
    """Run bandit on files and return JSON output"""
    # bandit CLI: -f json -r <path(s)>
    # If file_paths is a list of files, pass them individually
    cmd = ["bandit", "-f", "json", "-r"] + file_paths
    rc, out, err = run_cmd(cmd)
    if out:
        try:
            return json.loads(out)
        except Exception:
            return {"raw": out}
    return {}

# ---------- Compose AI prompt ----------
def build_ai_prompt(static_findings, files_snippets):
    """
    Construct a concise prompt summarizing static findings and small code snippets
    for the AI model to review. Keep it <= model token limits (trim large files).
    """
    prompt = []
    prompt.append("You are an experienced senior software engineer and code reviewer.")
    prompt.append("Given the static analysis findings and small code snippets, provide:")
    prompt.append("1) Short summary of issues (bug, performance, security, style).")
    prompt.append("2) Prioritized actionable suggestions (bullet points).")
    prompt.append("3) Example small code fixes (if applicable).")
    prompt.append("4) Risk rating for each issue (High/Medium/Low).")
    prompt.append("")
    prompt.append("Static analysis summary:")
    prompt.append(json.dumps(static_findings, indent=2)[:10000])  # safety trim
    prompt.append("")
    prompt.append("Files / snippets (trimmed):")
    for p, snippet in files_snippets.items():
        prompt.append(f"--- FILE: {p} ---\n{snippet}\n")
    prompt_text = "\n".join(prompt)
    return prompt_text

# ---------- Read small snippets from files to send to AI ----------
def gather_snippets(file_paths, max_chars=2500):
    snippets = {}
    for p in file_paths:
        try:
            text = Path(p).read_text()
        except Exception:
            continue
        # take head + tail or trim to max_chars
        if len(text) > max_chars:
            snippet = text[:max_chars//2] + "\n\n# ...snip...\n\n" + text[-max_chars//2:]
        else:
            snippet = text
        snippets[p] = snippet
    return snippets

# ---------- Markdown report ----------
def create_markdown_report(static_results, ai_review_text):
    md = []
    md.append("# Automated Code Review Report\n")
    md.append("## Static Analysis Summary\n")
    # pylint findings (list of dicts)
    pylint_results = static_results.get("pylint", [])
    bandit_results = static_results.get("bandit", {})

    md.append("### pylint findings (sample)\n")
    if isinstance(pylint_results, list) and pylint_results:
        for item in pylint_results[:20]:
            path = item.get("path") or item.get("module") or item.get("name")
            msg = item.get("message") or item.get("raw") or ""
            md.append(f"- **{path}** — {msg}")
    else:
        md.append("_No pylint issues found or pylint output not parseable._")

    md.append("\n### bandit findings (sample)\n")
    if isinstance(bandit_results, dict) and bandit_results.get("results"):
        for r in bandit_results["results"][:20]:
            md.append(f"- **{r.get('filename')}:{r.get('line_number')}** — {r.get('issue_text')} (severity: {r.get('issue_severity')})")
    else:
        md.append("_No bandit issues found or bandit output empty._")

    md.append("\n## AI Review Suggestions\n")
    md.append(ai_review_text or "_No AI review was generated (missing API keys or AI call failed)._")

    return "\n".join(md)

# ---------- Main ----------
def main():
    parser = argparse.ArgumentParser(description="AI-Based Code Reviewer")
    parser.add_argument("--files", nargs="+", help="List of files or directories to review", required=True)
    parser.add_argument("--pr-number", help="PR number (if posting to GitHub)")
    parser.add_argument("--repo", help="GitHub repo in owner/repo format (used with posting comment)")
    parser.add_argument("--output", help="Write markdown report to this path", default="code_review_report.md")
    parser.add_argument("--no-ai", action="store_true", help="Skip AI call (only static checks)")
    args = parser.parse_args()

    file_paths = []
    for f in args.files:
        p = Path(f)
        if p.is_dir():
            # gather .py files
            file_paths += [str(x) for x in p.rglob("*.py")]
        elif p.exists():
            file_paths.append(str(p))
        else:
            print(f"[WARN] Path not found: {f}")

    if not file_paths:
        print("No files found to analyze. Exiting.")
        return

    print("[INFO] Running pylint...")
    pylint_out = run_pylint(file_paths)

    print("[INFO] Running bandit...")
    bandit_out = run_bandit(file_paths)

    static_results = {"pylint": pylint_out, "bandit": bandit_out}

    ai_text = None
    if not args.no_ai:
        print("[INFO] Preparing AI review (if API keys present)...")
        snippets = gather_snippets(file_paths)
        prompt = build_ai_prompt(static_results, snippets)
        ai_client = AIClient()
        try:
            ai_text = ai_client.review_prompt(prompt)
        except Exception as e:
            ai_text = f"_AI review failed: {e}_"

    # Create report
    md = create_markdown_report(static_results, ai_text)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(md)
    print(f"[INFO] Report written to {args.output}")

    # Optionally post to GitHub PR as a comment
    if args.pr_number and args.repo:
        token = os.getenv("GITHUB_TOKEN")
        if not token:
            print("[WARN] GITHUB_TOKEN not set; skipping comment post.")
        else:
            commenter = GitHubCommenter(repo=args.repo, token=token)
            commenter.post_comment(pr_number=int(args.pr_number), body=md)
            print("[INFO] Posted report as PR comment.")

if __name__ == "__main__":
    main()