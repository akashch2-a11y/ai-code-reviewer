"""
AI client wrapper. Supports Azure OpenAI or OpenAI API.
Environment variables:
- AZURE_OPENAI_ENDPOINT
- AZURE_OPENAI_KEY
- AZURE_OPENAI_DEPLOYMENT  (deployment name)
or
- OPENAI_API_KEY
"""

import os
import requests
import json
import time

class AIClient:
    def __init__(self):
        # Azure OpenAI variables
        self.azure_endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
        self.azure_key = os.getenv("AZURE_OPENAI_KEY")
        self.azure_deployment = os.getenv("AZURE_OPENAI_DEPLOYMENT")

        # OpenAI
        self.openai_key = os.getenv("OPENAI_API_KEY")

        # prefer Azure if available
        if self.azure_endpoint and self.azure_key and self.azure_deployment:
            self.mode = "azure"
        elif self.openai_key:
            self.mode = "openai"
        else:
            self.mode = None

    def review_prompt(self, prompt_text, max_tokens=600):
        """Call the chosen LLM with the prompt and return text response."""
        if not self.mode:
            raise RuntimeError("No AI API credentials found. Set AZURE_OPENAI_* or OPENAI_API_KEY.")

        if self.mode == "azure":
            return self._call_azure(prompt_text, max_tokens)
        else:
            return self._call_openai(prompt_text, max_tokens)

    def _call_azure(self, prompt_text, max_tokens):
        """
        Azure OpenAI completions (or chat completion) - example using REST API to completion endpoint.
        Make sure your deployment is set up for 'gpt-4o-mini' or 'gpt-4o' or other model.
        """
        url = f"{self.azure_endpoint}/openai/deployments/{self.azure_deployment}/completions?api-version=2023-06-01-preview"
        headers = {
            "api-key": self.azure_key,
            "Content-Type": "application/json"
        }
        payload = {
            "prompt": prompt_text,
            "max_tokens": max_tokens,
            "temperature": 0.0,
            "top_p": 1.0,
            "n": 1,
            "stop": None
        }
        resp = requests.post(url, headers=headers, json=payload, timeout=60)
        resp.raise_for_status()
        data = resp.json()
        # response shape may vary; attempt to extract text
        text = ""
        if data.get("choices"):
            text = data["choices"][0].get("text") or ""
        else:
            text = json.dumps(data)
        return text.strip()

    def _call_openai(self, prompt_text, max_tokens):
        """OpenAI REST call for completion (if using OpenAI API key)."""
        url = "https://api.openai.com/v1/completions"
        headers = {"Authorization": f"Bearer {self.openai_key}", "Content-Type": "application/json"}
        payload = {
            "model": "gpt-4o-mini" if True else "gpt-4",  # choose available model
            "prompt": prompt_text,
            "max_tokens": max_tokens,
            "temperature": 0.0,
            "n": 1
        }
        resp = requests.post(url, headers=headers, json=payload, timeout=60)
        resp.raise_for_status()
        data = resp.json()
        if data.get("choices"):
            return data["choices"][0].get("text", "").strip()
        return json.dumps(data)