"""
GitHub commenter: posts a comment to a PR using GitHub REST API.
Requires GITHUB_TOKEN (a repo-scoped token with permissions to post comments).
"""
import requests

class GitHubCommenter:
    def __init__(self, repo, token):
        # repo: owner/repo
        self.repo = repo
        self.token = token
        self.api_base = "https://api.github.com"

    def post_comment(self, pr_number, body):
        url = f"{self.api_base}/repos/{self.repo}/issues/{pr_number}/comments"
        headers = {
            "Authorization": f"token {self.token}",
            "Accept": "application/vnd.github+json"
        }
        data = {"body": body}
        resp = requests.post(url, headers=headers, json=data, timeout=30)
        if resp.status_code in (200, 201):
            print("[INFO] Comment posted successfully.")
        else:
            print(f"[WARN] Failed to post comment: {resp.status_code} {resp.text}")