# 🤖 AI Code Reviewer

An **AI-powered code reviewer** that combines **static analysis** (pylint, bandit) with **AI suggestions** (Azure OpenAI or OpenAI).  
It runs locally or as a **GitHub Action** on every Pull Request to provide automatic code review feedback.

---

## 🚀 Features
- ✅ Runs **pylint** for style & bug detection.  
- ✅ Runs **bandit** for Python security issues.  
- ✅ Summarizes findings into a **Markdown report**.  
- ✅ Uses **AI (Azure OpenAI / OpenAI)** to provide human-like review suggestions:
  - Prioritized issues (bug, performance, readability, security).
  - Refactoring recommendations with small code snippets.
  - Risk levels (High/Medium/Low).  
- ✅ Posts review as a **comment on PRs** automatically.  

---

## 📂 Project Structure
