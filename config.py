"""
Configuration management for AHEAD Foundation Research Application
"""
import os
from dotenv import load_dotenv
from src.exceptions import ConfigurationError, MissingAPIKeyError, FileOperationError

# Load environment variables from .env file
load_dotenv()


class Config:
    """Configuration class for application settings"""

    # Perplexity API Configuration
    PERPLEXITY_API_KEY = os.getenv('PERPLEXITY_API_KEY')
    PERPLEXITY_MODEL = os.getenv('PERPLEXITY_MODEL', 'sonar-pro')
    BASE_URL = 'https://api.perplexity.ai/chat/completions'

    # OpenAI API Configuration (Phase 2: scoring)
    OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')
    OPENAI_MODEL = os.getenv('OPENAI_MODEL', 'gpt-5.2')
    OPENAI_BASE_URL = os.getenv('OPENAI_BASE_URL', 'https://api.openai.com/v1/responses')
    OPENAI_WEB_SEARCH_TOOL = os.getenv('OPENAI_WEB_SEARCH_TOOL', 'web_search')

    # Request Settings
    REQUEST_TIMEOUT = int(os.getenv('REQUEST_TIMEOUT', '120'))
    MAX_RETRIES = int(os.getenv('MAX_RETRIES', '3'))
    RATE_LIMIT_DELAY = float(os.getenv('RATE_LIMIT_DELAY', '2.0'))

    # Search Options
    SEARCH_RECENCY_FILTER = os.getenv('SEARCH_RECENCY_FILTER', '')
    SEARCH_CONTEXT_SIZE = os.getenv('SEARCH_CONTEXT_SIZE', 'medium')
    RETURN_RELATED_QUESTIONS = os.getenv('RETURN_RELATED_QUESTIONS', 'false').lower() == 'true'
    RETURN_IMAGES = os.getenv('RETURN_IMAGES', 'false').lower() == 'true'

    # File Paths
    PROMPT_TEMPLATE_PATH = 'prompts/foundation_research.txt'
    SCORING_PROMPT_TEMPLATE_PATH = 'prompts/foundation_scoring.txt'
    INPUT_CSV_PATH = 'input/foundations.csv'
    OUTPUT_DIR = 'output'
    LOG_FILE = 'logs/processing.log'

    # Research output (Phase 1)
    RESEARCH_OUTPUT_DIR = os.path.join(OUTPUT_DIR, 'research')
    RESEARCH_CHECKPOINT_FILE = 'logs/research_checkpoint.json'
    LEGACY_RESEARCH_CHECKPOINT_FILE = 'logs/checkpoint.json'

    # Scoring output (Phase 2)
    SCORING_OUTPUT_DIR = os.path.join(OUTPUT_DIR, 'prioritization')
    SCORING_CHECKPOINT_FILE = 'logs/scoring_checkpoint.json'
    SCORING_SCORECARDS_DIR = os.path.join(SCORING_OUTPUT_DIR, 'scorecards')
    SCORING_SCORES_CSV = os.path.join(SCORING_OUTPUT_DIR, 'scores.csv')
    SCORING_SCORES_MD = os.path.join(SCORING_OUTPUT_DIR, 'scores.md')

    @classmethod
    def validate(cls):
        """
        Validate required configuration.

        Raises:
            MissingAPIKeyError: If Perplexity API key is missing
            FileOperationError: If required template files are missing
            ConfigurationError: If other configuration is invalid
        """
        if not cls.PERPLEXITY_API_KEY:
            raise MissingAPIKeyError(
                api_name="Perplexity",
                env_var_name="PERPLEXITY_API_KEY"
            )

        if not os.path.exists(cls.PROMPT_TEMPLATE_PATH):
            raise FileOperationError(
                f"Research prompt template not found. "
                f"Please ensure the file exists at: {cls.PROMPT_TEMPLATE_PATH}",
                file_path=cls.PROMPT_TEMPLATE_PATH,
                operation="read"
            )

        if not os.path.exists(cls.SCORING_PROMPT_TEMPLATE_PATH):
            raise FileOperationError(
                f"Scoring prompt template not found. "
                f"Please ensure the file exists at: {cls.SCORING_PROMPT_TEMPLATE_PATH}",
                file_path=cls.SCORING_PROMPT_TEMPLATE_PATH,
                operation="read"
            )

        return True

    @classmethod
    def validate_openai(cls):
        """
        Validate OpenAI configuration (only required for phase-2 scoring).

        Raises:
            MissingAPIKeyError: If OpenAI API key is missing
        """
        if not cls.OPENAI_API_KEY:
            raise MissingAPIKeyError(
                api_name="OpenAI",
                env_var_name="OPENAI_API_KEY"
            )
        return True
