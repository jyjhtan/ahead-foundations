"""
Custom exceptions for AHEAD Foundation Research Application

This module defines a hierarchy of exceptions for better error handling
and more informative error messages throughout the application.
"""


class AHEADException(Exception):
    """
    Base exception for all AHEAD application errors.

    All custom exceptions in the application should inherit from this class.
    This allows catching all application-specific errors with a single except clause.
    """

    def __init__(self, message: str, error_code: str = None, **context):
        """
        Initialize exception with message and optional context.

        Args:
            message: Human-readable error message
            error_code: Optional error code (e.g., "AHEAD-API-001")
            **context: Additional context information (foundation_name, file_path, etc.)
        """
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.context = context

    def __str__(self):
        """Format error message with code and context"""
        parts = []

        if self.error_code:
            parts.append(f"[{self.error_code}]")

        parts.append(self.message)

        if self.context:
            context_str = ", ".join(f"{k}={v}" for k, v in self.context.items())
            parts.append(f"({context_str})")

        return " ".join(parts)


# ==================== API Errors ====================

class APIError(AHEADException):
    """
    Base class for API-related errors.

    Includes HTTP status code and response details.
    """

    def __init__(self, message: str, status_code: int = None, response_text: str = None, **context):
        """
        Initialize API error.

        Args:
            message: Error message
            status_code: HTTP status code (e.g., 401, 429, 500)
            response_text: Raw response text from API
            **context: Additional context
        """
        super().__init__(message, **context)
        self.status_code = status_code
        self.response_text = response_text


class PerplexityAPIError(APIError):
    """
    Perplexity API specific errors.

    Raised when Perplexity API calls fail.
    """

    def __init__(self, message: str, status_code: int = None, **context):
        error_code = f"AHEAD-PERPLEXITY-{status_code}" if status_code else "AHEAD-PERPLEXITY"
        super().__init__(message, status_code=status_code, error_code=error_code, **context)


class OpenAIAPIError(APIError):
    """
    OpenAI API specific errors.

    Raised when OpenAI API calls fail.
    """

    def __init__(self, message: str, status_code: int = None, **context):
        error_code = f"AHEAD-OPENAI-{status_code}" if status_code else "AHEAD-OPENAI"
        super().__init__(message, status_code=status_code, error_code=error_code, **context)


class AuthenticationError(APIError):
    """
    API authentication failed (401 errors).

    Raised when API key is invalid or missing.
    """

    def __init__(self, message: str, api_name: str = None, **context):
        super().__init__(
            message,
            status_code=401,
            error_code="AHEAD-AUTH-001",
            api_name=api_name,
            **context
        )


class RateLimitError(APIError):
    """
    API rate limit exceeded (429 errors).

    Raised when too many requests are made to the API.
    """

    def __init__(self, message: str, retry_after: int = None, **context):
        super().__init__(
            message,
            status_code=429,
            error_code="AHEAD-RATE-001",
            retry_after=retry_after,
            **context
        )


class APITimeoutError(APIError):
    """
    API request timed out.

    Raised when API call exceeds timeout limit.
    """

    def __init__(self, message: str, timeout_seconds: int = None, **context):
        super().__init__(
            message,
            error_code="AHEAD-TIMEOUT-001",
            timeout_seconds=timeout_seconds,
            **context
        )


# ==================== Data Validation Errors ====================

class ValidationError(AHEADException):
    """
    Data validation failed.

    Raised when input data doesn't meet requirements.
    """

    def __init__(self, message: str, field_name: str = None, invalid_value = None, **context):
        super().__init__(
            message,
            error_code="AHEAD-VALIDATION-001",
            field_name=field_name,
            invalid_value=invalid_value,
            **context
        )


class CSVValidationError(ValidationError):
    """
    CSV file validation failed.

    Raised when CSV file has invalid structure or data.
    """

    def __init__(self, message: str, row_number: int = None, column_name: str = None, **context):
        super().__init__(
            message,
            error_code="AHEAD-CSV-001",
            row_number=row_number,
            column_name=column_name,
            **context
        )


class PromptValidationError(ValidationError):
    """
    Prompt template validation failed.

    Raised when prompt template is missing required placeholders.
    """

    def __init__(self, message: str, template_path: str = None, missing_placeholder: str = None, **context):
        super().__init__(
            message,
            error_code="AHEAD-PROMPT-001",
            template_path=template_path,
            missing_placeholder=missing_placeholder,
            **context
        )


# ==================== Configuration Errors ====================

class ConfigurationError(AHEADException):
    """
    Configuration is invalid or missing.

    Raised when required configuration values are missing or invalid.
    """

    def __init__(self, message: str, config_key: str = None, **context):
        super().__init__(
            message,
            error_code="AHEAD-CONFIG-001",
            config_key=config_key,
            **context
        )


class MissingAPIKeyError(ConfigurationError):
    """
    API key is missing from configuration.

    Raised when required API key environment variable is not set.
    """

    def __init__(self, api_name: str, env_var_name: str = None):
        message = (
            f"{api_name} API key not found. "
            f"Please set {env_var_name or api_name + '_API_KEY'} in your .env file. "
            f"See .env.example for template."
        )
        super().__init__(
            message,
            error_code="AHEAD-CONFIG-002",
            api_name=api_name,
            env_var_name=env_var_name
        )


# ==================== File Operation Errors ====================

class FileOperationError(AHEADException):
    """
    File operation failed.

    Raised when file read/write operations fail.
    """

    def __init__(self, message: str, file_path: str = None, operation: str = None, **context):
        super().__init__(
            message,
            error_code="AHEAD-FILE-001",
            file_path=file_path,
            operation=operation,
            **context
        )


class CheckpointError(FileOperationError):
    """
    Checkpoint file operation failed.

    Raised when checkpoint loading or saving fails.
    """

    def __init__(self, message: str, checkpoint_path: str = None, **context):
        super().__init__(
            message,
            file_path=checkpoint_path,
            operation="checkpoint",
            error_code="AHEAD-CHECKPOINT-001",
            **context
        )


# ==================== Processing Errors ====================

class ProcessingError(AHEADException):
    """
    Foundation processing failed.

    Raised when foundation research or scoring fails.
    """

    def __init__(self, message: str, foundation_name: str = None, phase: str = None, **context):
        super().__init__(
            message,
            error_code="AHEAD-PROCESS-001",
            foundation_name=foundation_name,
            phase=phase,
            **context
        )


class DossierNotFoundError(ProcessingError):
    """
    Dossier file not found for scoring.

    Raised when attempting to score a foundation without a dossier.
    """

    def __init__(self, foundation_name: str, dossier_dir: str = None):
        message = f"No dossier found for '{foundation_name}'"
        if dossier_dir:
            message += f" in directory: {dossier_dir}"

        super().__init__(
            message,
            error_code="AHEAD-DOSSIER-001",
            foundation_name=foundation_name,
            dossier_dir=dossier_dir
        )


class ScoringError(ProcessingError):
    """
    Foundation scoring failed.

    Raised when OpenAI scoring evaluation fails.
    """

    def __init__(self, message: str, foundation_name: str = None, dossier_path: str = None, **context):
        super().__init__(
            message,
            foundation_name=foundation_name,
            phase="scoring",
            error_code="AHEAD-SCORE-001",
            dossier_path=dossier_path,
            **context
        )


# ==================== Helper Functions ====================

def format_error_message(
    error_type: str,
    message: str,
    suggestion: str = None,
    **context
) -> str:
    """
    Format a comprehensive error message with suggestion.

    Args:
        error_type: Type of error (e.g., "API Error", "Configuration Error")
        message: Main error message
        suggestion: Suggested fix for the user
        **context: Additional context to include

    Returns:
        Formatted error message string
    """
    parts = [f"{error_type}: {message}"]

    if context:
        parts.append("\nContext:")
        for key, value in context.items():
            parts.append(f"  - {key}: {value}")

    if suggestion:
        parts.append(f"\nSuggestion: {suggestion}")

    return "\n".join(parts)
