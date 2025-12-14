"""
Perplexity API client for AHEAD Foundation Research Application
"""
import time
import logging
import requests
from typing import Dict, List

from src.exceptions import (
    PerplexityAPIError,
    AuthenticationError,
    RateLimitError,
    APITimeoutError
)


class PerplexityClient:
    """Client for interacting with Perplexity Chat Completions API"""

    def __init__(self, api_key, model='sonar-pro', timeout=120, max_retries=3,
                 search_recency_filter='', search_context_size='medium',
                 return_related_questions=False, return_images=False):
        """
        Initialize Perplexity API client

        Args:
            api_key: Perplexity API key
            model: Model to use (sonar or sonar-pro)
            timeout: Request timeout in seconds
            max_retries: Maximum number of retry attempts
            search_recency_filter: Time filter (day, week, month, year)
            search_context_size: Context size (low, medium, high)
            return_related_questions: Whether to return related questions
            return_images: Whether to return images in results
        """
        self.api_key = api_key
        self.model = model
        self.timeout = timeout
        self.max_retries = max_retries
        self.search_recency_filter = search_recency_filter
        self.search_context_size = search_context_size
        self.return_related_questions = return_related_questions
        self.return_images = return_images
        self.base_url = 'https://api.perplexity.ai/chat/completions'
        self.logger = logging.getLogger('ahead_foundations')

    def chat_completion(self, messages: List[Dict[str, str]]) -> str:
        """
        Send a chat completion request to Perplexity API

        Args:
            messages: List of message dictionaries with 'role' and 'content'

        Returns:
            str: Response content from the API

        Raises:
            AuthenticationError: If API key is invalid (401)
            RateLimitError: If rate limit exceeded (429)
            APITimeoutError: If request times out
            PerplexityAPIError: For other API errors
        """
        payload = {
            'model': self.model,
            'messages': messages
        }

        # Add search options if configured
        if self.search_recency_filter:
            payload['search_recency_filter'] = self.search_recency_filter

        if self.search_context_size:
            payload['web_search_options'] = {
                'search_context_size': self.search_context_size
            }

        if self.return_related_questions:
            payload['return_related_questions'] = True

        if self.return_images:
            payload['return_images'] = True

        headers = {
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json'
        }

        # Log request details
        self.logger.debug(f"Preparing API request:")
        self.logger.debug(f"  Model: {self.model}")
        if self.search_recency_filter:
            self.logger.debug(f"  Recency filter: {self.search_recency_filter}")
        self.logger.debug(f"  Context size: {self.search_context_size}")
        self.logger.debug(f"  Timeout: {self.timeout}s")

        for attempt in range(self.max_retries):
            try:
                self.logger.debug(f"API request attempt {attempt + 1}/{self.max_retries}")
                start_time = time.time()

                response = requests.post(
                    self.base_url,
                    json=payload,
                    headers=headers,
                    timeout=self.timeout
                )

                elapsed = time.time() - start_time
                self.logger.debug(f"API response received in {elapsed:.2f}s (status: {response.status_code})")

                # Handle rate limiting
                if response.status_code == 429:
                    retry_after = int(response.headers.get('Retry-After', 60))
                    self.logger.warning(f"Rate limited. Retrying after {retry_after}s")
                    if attempt == self.max_retries - 1:
                        # Last attempt - raise error
                        raise RateLimitError(
                            f"Perplexity API rate limit exceeded. "
                            f"Please wait {retry_after} seconds before retrying.",
                            retry_after=retry_after,
                            model=self.model
                        )
                    time.sleep(retry_after)
                    continue

                # Handle authentication errors
                if response.status_code == 401:
                    self.logger.error("Authentication failed. Check API key.")
                    raise AuthenticationError(
                        "Perplexity API authentication failed. "
                        "Please verify your API key is correct in the .env file. "
                        "Expected format: PERPLEXITY_API_KEY=pplx-xxxxxxxx "
                        "Get your API key at: https://www.perplexity.ai/settings/api",
                        api_name="Perplexity"
                    )

                # Handle server errors with exponential backoff
                if response.status_code >= 500:
                    wait_time = 2 ** attempt  # Exponential backoff: 1s, 2s, 4s
                    self.logger.warning(
                        f"Server error {response.status_code}. "
                        f"Retrying in {wait_time}s..."
                    )
                    if attempt == self.max_retries - 1:
                        # Last attempt - raise error
                        raise PerplexityAPIError(
                            f"Perplexity API server error after {self.max_retries} attempts. "
                            f"Status code: {response.status_code}",
                            status_code=response.status_code,
                            response_text=response.text[:500],  # First 500 chars
                            model=self.model
                        )
                    time.sleep(wait_time)
                    continue

                # Raise for other error status codes
                response.raise_for_status()

                # Parse and return response
                data = response.json()

                if 'choices' not in data or len(data['choices']) == 0:
                    raise PerplexityAPIError(
                        "Invalid API response format: missing 'choices' in response",
                        status_code=response.status_code,
                        response_text=str(data)[:500],
                        model=self.model
                    )

                content = data['choices'][0]['message']['content']
                self.logger.debug(f"Successfully received response ({len(content)} chars)")

                return content

            except requests.exceptions.Timeout:
                self.logger.warning(f"Request timeout (attempt {attempt + 1}/{self.max_retries})")
                if attempt == self.max_retries - 1:
                    raise APITimeoutError(
                        f"Perplexity API request timed out after {self.max_retries} attempts. "
                        f"Each request waited {self.timeout} seconds. "
                        f"Consider increasing REQUEST_TIMEOUT in your .env file.",
                        timeout_seconds=self.timeout,
                        attempts=self.max_retries,
                        model=self.model
                    )

            except requests.exceptions.RequestException as e:
                self.logger.error(f"Request error: {str(e)}")
                if attempt == self.max_retries - 1:
                    raise PerplexityAPIError(
                        f"Perplexity API request failed after {self.max_retries} attempts: {str(e)}",
                        attempts=self.max_retries,
                        model=self.model,
                        original_error=str(e)
                    )

                # Exponential backoff for retries
                wait_time = 2 ** attempt
                time.sleep(wait_time)

        raise PerplexityAPIError(
            f"Failed to get response from Perplexity API after {self.max_retries} attempts",
            attempts=self.max_retries,
            model=self.model
        )
