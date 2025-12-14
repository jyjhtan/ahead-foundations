"""
Utility functions for AHEAD Foundation Research Application
"""
import logging
import os
import re
from datetime import datetime


def setup_logging(log_file, console_level=logging.INFO, file_level=logging.DEBUG):
    """
    Setup logging configuration with both console and file handlers

    Args:
        log_file: Path to log file
        console_level: Logging level for console output
        file_level: Logging level for file output

    Returns:
        logging.Logger: Configured logger instance
    """
    # Create logs directory if it doesn't exist
    os.makedirs(os.path.dirname(log_file), exist_ok=True)

    # Create logger
    logger = logging.getLogger('ahead_foundations')
    logger.setLevel(logging.DEBUG)

    # Remove existing handlers to avoid duplicates
    logger.handlers = []

    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(console_level)
    console_formatter = logging.Formatter('%(levelname)s: %(message)s')
    console_handler.setFormatter(console_formatter)

    # File handler
    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    file_handler.setLevel(file_level)
    file_formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
    file_handler.setFormatter(file_formatter)

    # Add handlers
    logger.addHandler(console_handler)
    logger.addHandler(file_handler)

    return logger


def sanitize_filename(name):
    """
    Sanitize a string to be safe for use as a filename.

    Prevents directory traversal attacks by:
    - Stripping any path components (only keeping the base filename)
    - Removing dangerous characters like /, \\, and ..
    - Validating the result is not empty
    - Limiting filename length

    Args:
        name: String to sanitize

    Returns:
        str: Sanitized filename safe for filesystem use

    Raises:
        ValueError: If the sanitized filename would be empty or invalid

    Security:
        This function prevents directory traversal attacks by ensuring
        the output is always a simple filename without path components.
    """
    if not name or not isinstance(name, str):
        raise ValueError("Filename cannot be empty or non-string")

    # First, strip any path components to prevent directory traversal
    # This handles cases like "../../../etc/passwd" or "C:\Windows\System32\file"
    name = os.path.basename(name)

    # Remove any remaining directory traversal attempts
    # (in case basename didn't catch everything on all platforms)
    name = name.replace('..', '').replace('/', '').replace('\\', '')

    # Strip whitespace and replace spaces with underscores
    name = name.strip().replace(' ', '_')

    # Remove or replace special characters (keep only ASCII alphanumeric, dash, underscore, dot)
    # Note: We allow dots for file extensions
    # Using explicit ASCII range to avoid unicode issues
    name = re.sub(r'[^a-zA-Z0-9\-_.]', '_', name)

    # Replace multiple underscores with single underscore
    while '__' in name:
        name = name.replace('__', '_')

    # Ensure we don't have multiple consecutive dots (another traversal vector)
    while '..' in name:
        name = name.replace('..', '.')

    # Remove leading/trailing dots and dashes (can cause issues on some filesystems)
    name = name.strip('.-_')

    # Validate the result is not empty after sanitization
    if not name:
        raise ValueError("Sanitized filename is empty - original name contained only invalid characters")

    # Convert to lowercase for consistency
    name = name.lower()

    # Limit length (leaving room for extensions and timestamps)
    # Using 100 as max to be conservative across filesystems
    max_length = 100
    if len(name) > max_length:
        # If there's an extension, try to preserve it
        if '.' in name:
            name_parts = name.rsplit('.', 1)
            extension = name_parts[1]
            base = name_parts[0]
            # Reserve space for extension + dot
            available = max_length - len(extension) - 1
            if available > 0:
                name = base[:available] + '.' + extension
            else:
                # Extension too long, just truncate everything
                name = name[:max_length]
        else:
            name = name[:max_length]

    return name


def ensure_directories_exist(paths):
    """
    Ensure that all specified directories exist

    Args:
        paths: List of directory paths to create
    """
    for path in paths:
        os.makedirs(path, exist_ok=True)


def format_timestamp():
    """
    Get current timestamp in a consistent format

    Returns:
        str: Formatted timestamp (YYYYMMDD_HHMMSS)
    """
    return datetime.now().strftime('%Y%m%d_%H%M%S')


def format_iso_timestamp():
    """
    Get current timestamp in ISO format

    Returns:
        str: ISO formatted timestamp
    """
    return datetime.now().isoformat()
