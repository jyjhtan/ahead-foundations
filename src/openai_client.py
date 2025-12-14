"""
OpenAI API client for AHEAD Foundation Research Application (Phase 2 scoring)
"""
import json
import logging
import time
from typing import Any, Dict, Optional

import requests


class OpenAIClient:
    """Client for interacting with the OpenAI Responses API"""

    def __init__(
        self,
        api_key: str,
        model: str,
        base_url: str = "https://api.openai.com/v1/responses",
        timeout: int = 120,
        max_retries: int = 3,
    ):
        self.api_key = api_key
        self.model = model
        self.base_url = base_url
        self.timeout = timeout
        self.max_retries = max_retries
        self.logger = logging.getLogger("ahead_foundations")

    def responses(self, prompt: str, temperature: float = 0.0, tools: Optional[list] = None) -> str:
        """
        Create a response from OpenAI using the Responses API.

        Returns:
            str: The model output text.
        """
        payload: Dict[str, Any] = {
            "model": self.model,
            "input": prompt,
            "temperature": temperature,
        }
        if tools:
            payload["tools"] = tools

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        for attempt in range(self.max_retries):
            try:
                self.logger.debug(f"OpenAI request attempt {attempt + 1}/{self.max_retries}")
                start_time = time.time()
                response = requests.post(
                    self.base_url, json=payload, headers=headers, timeout=self.timeout
                )
                elapsed = time.time() - start_time
                self.logger.debug(
                    f"OpenAI response received in {elapsed:.2f}s (status: {response.status_code})"
                )

                if response.status_code == 429:
                    retry_after = int(response.headers.get("Retry-After", 60))
                    self.logger.warning(f"OpenAI rate limited. Retrying after {retry_after}s")
                    time.sleep(retry_after)
                    continue

                if response.status_code == 401:
                    self.logger.error("OpenAI authentication failed. Check API key.")
                    raise Exception("Invalid OpenAI API key")

                if response.status_code >= 500:
                    wait_time = 2**attempt
                    self.logger.warning(
                        f"OpenAI server error {response.status_code}. Retrying in {wait_time}s..."
                    )
                    time.sleep(wait_time)
                    continue

                response.raise_for_status()
                data = response.json()
                text = self._extract_text(data)
                if not text:
                    raise Exception("OpenAI response missing text output")
                return text

            except requests.exceptions.Timeout:
                self.logger.warning(f"OpenAI request timeout (attempt {attempt + 1}/{self.max_retries})")
                if attempt == self.max_retries - 1:
                    raise Exception(f"OpenAI request timed out after {self.max_retries} attempts")

            except requests.exceptions.RequestException as e:
                self.logger.error(f"OpenAI request error: {str(e)}")
                if attempt == self.max_retries - 1:
                    raise Exception(
                        f"OpenAI request failed after {self.max_retries} attempts: {str(e)}"
                    )
                time.sleep(2**attempt)

        raise Exception(f"Failed to get OpenAI response after {self.max_retries} attempts")

    def _extract_text(self, data: Dict[str, Any]) -> str:
        """
        Best-effort extraction of model text from Responses API JSON.

        The Responses API can return content in multiple shapes; this method handles
        common variants.
        """
        if isinstance(data.get("output_text"), str) and data["output_text"].strip():
            return data["output_text"]

        output = data.get("output")
        if not isinstance(output, list):
            return ""

        chunks = []
        for item in output:
            content = item.get("content") if isinstance(item, dict) else None
            if not isinstance(content, list):
                continue
            for part in content:
                if not isinstance(part, dict):
                    continue
                if part.get("type") in ("output_text", "text") and isinstance(part.get("text"), str):
                    chunks.append(part["text"])
        return "\n".join(chunks).strip()


def extract_json_object(text: str) -> Dict[str, Any]:
    """
    Extract and parse the first JSON object found in a string.
    """
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise ValueError("No JSON object found in model output")
    candidate = text[start : end + 1]
    return json.loads(candidate)
