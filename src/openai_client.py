"""
OpenAI API client for AHEAD Foundation Research Application (Phase 2 scoring)
"""
import json
import logging
import time
from typing import Any, Dict, Optional

import requests

from src.exceptions import (
    OpenAIAPIError,
    AuthenticationError,
    RateLimitError,
    APITimeoutError
)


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
                    if attempt == self.max_retries - 1:
                        raise RateLimitError(
                            f"OpenAI API rate limit exceeded after {self.max_retries} attempts. "
                            f"Please wait {retry_after} seconds before retrying. "
                            f"Consider upgrading your API plan or implementing request throttling.",
                            retry_after=retry_after,
                            model=self.model
                        )
                    self.logger.warning(f"OpenAI rate limited. Retrying after {retry_after}s")
                    time.sleep(retry_after)
                    continue

                if response.status_code == 401:
                    raise AuthenticationError(
                        "OpenAI API authentication failed. "
                        "Please verify your API key is correct in the .env file. "
                        "Expected format: OPENAI_API_KEY=sk-xxxxxxxx "
                        "Get your API key at: https://platform.openai.com/api-keys",
                        api_name="OpenAI"
                    )

                if response.status_code >= 500:
                    if attempt == self.max_retries - 1:
                        raise OpenAIAPIError(
                            f"OpenAI API server error ({response.status_code}) after {self.max_retries} attempts. "
                            f"The OpenAI service may be experiencing issues. "
                            f"Please check https://status.openai.com/ for service status.",
                            status_code=response.status_code
                        )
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
                    raise OpenAIAPIError(
                        "OpenAI response missing text output. "
                        "The API returned a successful response but contained no usable text content. "
                        "This may indicate an issue with the prompt or model configuration.",
                        status_code=200
                    )
                return text

            except requests.exceptions.Timeout:
                self.logger.warning(f"OpenAI request timeout (attempt {attempt + 1}/{self.max_retries})")
                if attempt == self.max_retries - 1:
                    raise APITimeoutError(
                        f"OpenAI API request timed out after {self.max_retries} attempts. "
                        f"Timeout limit: {self.timeout} seconds. "
                        f"Try increasing the timeout value in your configuration or check your network connection.",
                        timeout=self.timeout,
                        api_name="OpenAI"
                    )

            except requests.exceptions.RequestException as e:
                self.logger.error(f"OpenAI request error: {str(e)}")
                if attempt == self.max_retries - 1:
                    raise OpenAIAPIError(
                        f"OpenAI request failed after {self.max_retries} attempts: {str(e)}. "
                        f"This may be due to network issues or API service problems.",
                        error_code="OPENAI_REQUEST_FAILED"
                    )
                time.sleep(2**attempt)

        raise OpenAIAPIError(
            f"Failed to get OpenAI response after {self.max_retries} attempts. "
            f"All retry attempts exhausted.",
            error_code="OPENAI_MAX_RETRIES_EXCEEDED"
        )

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

    Raises:
        ValueError: If no valid JSON object is found in the text
        json.JSONDecodeError: If the extracted text is not valid JSON
    """
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise ValueError(
            "No JSON object found in model output. "
            "The model response should contain a JSON object enclosed in curly braces {}. "
            "Please check the prompt template and ensure the model is configured to return JSON."
        )
    candidate = text[start : end + 1]
    try:
        return json.loads(candidate)
    except json.JSONDecodeError as e:
        raise ValueError(
            f"Invalid JSON in model output: {str(e)}. "
            f"The extracted text appears to be malformed. "
            f"First 200 chars: {candidate[:200]}"
        )
