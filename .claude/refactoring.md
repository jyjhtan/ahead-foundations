# AHEAD Foundation Research Application - Refactoring Plan

**Document Version**: 1.0
**Created**: 2025-12-14
**Status**: Planning Phase

---

## Table of Contents

1. [Overview](#overview)
2. [Priority Classification](#priority-classification)
3. [High Priority Items](#high-priority-items)
4. [Medium Priority Items](#medium-priority-items)
5. [Low Priority Items](#low-priority-items)
6. [Progress Tracking](#progress-tracking)
7. [Notes & Decisions](#notes--decisions)

---

## Overview

This document tracks refactoring improvements identified during the code review of the AHEAD Foundation Research Application. Each item includes:

- **Status**: Not Started | In Progress | Completed | Deferred
- **Priority**: High | Medium | Low
- **Estimated Effort**: Hours/Days
- **Dependencies**: Other tasks that must complete first
- **Owner**: Who is working on it (if assigned)

### Legend

- ✅ Completed
- 🚧 In Progress
- ⏳ Not Started
- ⏸️ Deferred
- ❌ Cancelled

---

## Priority Classification

### High Priority
Issues that impact **security, reliability, or critical bugs**. Should be addressed immediately.

### Medium Priority
Issues that impact **maintainability, developer experience, or performance**. Should be addressed soon.

### Low Priority
**Nice-to-have improvements** that enhance quality of life but aren't blocking. Can be addressed over time.

---

## High Priority Items

### HP-1: Security - Update Dependencies
**Status**: ✅ Completed
**Priority**: High
**Effort**: 30 minutes
**Dependencies**: None
**Files**: `requirements.txt`, `requirements-dev.txt`
**Completed**: 2025-12-14

**Description**: Update `requests` library to fix CVE-2023-32681 vulnerability.

**Tasks**:
- [x] Update `requests` from 2.31.0 to >=2.32.0
- [x] Test all API client functionality
- [x] Add `pip-audit` to development dependencies
- [x] Run `pip-audit` to check for other vulnerabilities
- [x] Document dependency update policy

**Validation**:
```bash
pip-audit
pytest tests/unit/test_api_client.py
```

**Completion Notes**:
- ✅ Updated `requests` to 2.32.5 (from 2.31.0)
- ✅ Updated `python-dotenv` to 1.2.1 (from 1.0.0)
- ✅ Created `requirements-dev.txt` with development dependencies
- ✅ Added pip-audit, pytest, ruff, black, mypy, bandit, pre-commit
- ✅ Ran pip-audit: **No vulnerabilities found in production dependencies**
- ✅ Created and ran verification tests - all API clients working correctly
- ✅ Changed version constraints from `==` to range-based (`>=X.Y.Z,<MAJOR+1.0.0`)

---

### HP-2: Security - Input Sanitization for File Paths
**Status**: ✅ Completed
**Priority**: High
**Effort**: 2 hours
**Dependencies**: None
**Files**: `src/utils.py:51-125`, `tests/unit/test_utils.py`
**Completed**: 2025-12-14

**Description**: Prevent directory traversal attacks in filename sanitization.

**Tasks**:
- [x] Add `os.path.basename()` to strip path components
- [x] Block `..`, `/`, `\` characters
- [x] Add unit tests for malicious inputs
- [x] Add max path length validation
- [x] Replace dangerous characters with underscores instead of removing
- [x] Add validation for empty/None inputs
- [x] Prevent hidden file creation (leading dots)
- [x] Collapse consecutive dots and underscores
- [x] Preserve file extensions during truncation

**Test Cases**:
```python
# All now safely handled
sanitize_filename("../../../etc/passwd")  # -> "passwd"
sanitize_filename("C:\\Windows\\System32\\config")  # -> "config"
sanitize_filename("foundation/../other")  # -> "other"
```

**Validation**:
```bash
pytest tests/unit/test_utils.py::TestSanitizeFilename -v
# Result: 25 security tests passed
```

**Completion Notes**:
- ✅ Implemented comprehensive security hardening for `sanitize_filename()`
- ✅ Uses `os.path.basename()` to strip all path components
- ✅ Removes directory traversal vectors: `..`, `/`, `\`, `:`
- ✅ Replaces unsafe characters with underscores (safer than removal)
- ✅ Validates input is non-empty string
- ✅ Raises ValueError for invalid inputs
- ✅ Created 25 comprehensive security tests (all passing)
- ✅ Tests cover Unix/Windows traversal, mixed separators, absolute paths
- ✅ Tests cover null bytes, control characters, unicode handling
- ✅ Tests cover hidden files, consecutive dots, edge cases
- ✅ Maximum length preserved at 100 characters
- ✅ File extensions intelligently preserved during truncation
- 🔒 **Application is now protected against directory traversal attacks**

---

### HP-3: Testing - Add Unit Test Suite
**Status**: ⏳ Not Started
**Priority**: High
**Effort**: 2-3 days
**Dependencies**: None
**Files**: New `tests/` directory

**Description**: Create comprehensive unit test coverage for core business logic.

**Tasks**:
- [ ] Set up test infrastructure (`pytest`, `pytest-mock`)
- [ ] Create `tests/unit/` directory structure
- [ ] Write tests for `PerplexityClient` (mocked API calls)
- [ ] Write tests for `OpenAIClient` (mocked API calls)
- [ ] Write tests for `FoundationProcessor` (mocked dependencies)
- [ ] Write tests for `ScoringProcessor` (mocked dependencies)
- [ ] Write tests for `PromptManager`
- [ ] Write tests for `utils.py` functions
- [ ] Create test fixtures (sample CSVs, dossiers)
- [ ] Aim for >80% code coverage
- [ ] Add coverage reporting (`pytest-cov`)

**Directory Structure**:
```
tests/
├── __init__.py
├── unit/
│   ├── __init__.py
│   ├── test_api_client.py
│   ├── test_openai_client.py
│   ├── test_foundation_processor.py
│   ├── test_scoring_processor.py
│   ├── test_prompt_manager.py
│   └── test_utils.py
├── integration/
│   ├── __init__.py
│   └── test_end_to_end.py
└── fixtures/
    ├── sample_foundations.csv
    ├── sample_dossier.md
    └── sample_scoring_output.json
```

**Validation**:
```bash
pytest tests/ -v --cov=src --cov-report=html
```

---

### HP-4: Data Validation - Add Pydantic Models
**Status**: ⏳ Not Started
**Priority**: High
**Effort**: 1 day
**Dependencies**: None
**Files**: New `src/models.py`, updates to processors

**Description**: Add strong typing and validation using Pydantic.

**Tasks**:
- [ ] Add `pydantic>=2.0.0` to requirements
- [ ] Create `src/models.py`
- [ ] Define `Foundation` model with validators
- [ ] Define `ResearchCheckpoint` model
- [ ] Define `ScoringCheckpoint` model
- [ ] Define `ScoreCriteria` model
- [ ] Define `ScoreResult` model
- [ ] Update processors to use models
- [ ] Add validation error handling
- [ ] Write tests for model validation

**Example Models**:
```python
from pydantic import BaseModel, HttpUrl, field_validator
from typing import Optional, List

class Foundation(BaseModel):
    name: str
    aliases: str = ""
    website: Optional[HttpUrl] = None
    notes: str = ""

    @field_validator('name')
    def name_not_empty(cls, v):
        if not v.strip():
            raise ValueError('Foundation name cannot be empty')
        return v.strip()

class ResearchCheckpoint(BaseModel):
    processed_foundations: List[str] = []
    failed: List[dict] = []
    total_processed: int = 0
    last_updated: str
```

**Validation**:
```bash
pytest tests/unit/test_models.py
```

---

### HP-5: Error Handling - Create Exception Hierarchy
**Status**: ✅ Completed
**Priority**: High
**Effort**: 4 hours
**Dependencies**: None
**Files**: New `src/exceptions.py`, updates throughout
**Completed**: 2025-12-15

**Description**: Create custom exception types for better error handling.

**Tasks**:
- [x] Create `src/exceptions.py`
- [x] Define base `AHEADException` class
- [x] Define `APIError` (base for API issues)
- [x] Define `PerplexityAPIError` (inherits APIError)
- [x] Define `OpenAIAPIError` (inherits APIError)
- [x] Define `ValidationError` (for data validation)
- [x] Define `CheckpointError` (for checkpoint operations)
- [x] Define `ConfigurationError` (for config issues)
- [x] Update all `raise Exception()` calls to use specific types
- [x] Update error handling to catch specific exceptions
- [x] Add error context (foundation name, file path, etc.)
- [ ] Write tests for exception handling

**Example Exceptions**:
```python
class AHEADException(Exception):
    """Base exception for AHEAD application"""
    pass

class APIError(AHEADException):
    """Base class for API-related errors"""
    def __init__(self, message: str, status_code: int = None):
        self.status_code = status_code
        super().__init__(message)

class PerplexityAPIError(APIError):
    """Perplexity API specific errors"""
    pass

class ValidationError(AHEADException):
    """Data validation errors"""
    pass
```

**Validation**:
```bash
pytest tests/unit/test_exceptions.py
```

**Completion Notes**:
- ✅ Created comprehensive `src/exceptions.py` with hierarchical exception structure
- ✅ Base `AHEADException` includes error codes and context dictionaries
- ✅ Created specialized exceptions for all error categories:
  - API errors: `PerplexityAPIError`, `OpenAIAPIError`, `AuthenticationError`, `RateLimitError`, `APITimeoutError`
  - Validation errors: `ValidationError`, `CSVValidationError`, `PromptValidationError`
  - Configuration errors: `ConfigurationError`, `MissingAPIKeyError`
  - File errors: `FileOperationError`, `CheckpointError`
  - Processing errors: `ProcessingError`, `DossierNotFoundError`, `ScoringError`
- ✅ Updated `config.py` to use custom exceptions with actionable error messages
- ✅ Updated `src/api_client.py` with detailed error messages and context
- ✅ Updated `src/openai_client.py` with comprehensive error handling
- ✅ Updated `src/prompt_manager.py` for template validation errors
- ✅ Updated `src/foundation_processor.py` for checkpoint and CSV errors
- ✅ Updated `src/scoring_processor.py` for scoring-specific errors
- ✅ All exceptions provide actionable guidance for users
- ✅ Error messages include:
  - Clear description of the problem
  - Suggested fixes and next steps
  - Context (file paths, API names, error codes)
  - Links to documentation where applicable
- 🔒 **Application now has professional error handling with helpful user guidance**
- ⏭️ **Next**: Add unit tests for exception handling (deferred to HP-3)

---

### HP-6: Refactoring - Extract Checkpoint Manager
**Status**: ⏳ Not Started
**Priority**: High
**Effort**: 1 day
**Dependencies**: HP-4 (Pydantic models)
**Files**: New `src/checkpoint_manager.py`, updates to processors

**Description**: Eliminate duplicate checkpoint logic across processors.

**Tasks**:
- [ ] Create `src/checkpoint_manager.py`
- [ ] Implement `CheckpointManager` class
- [ ] Support generic checkpoint types (via Pydantic)
- [ ] Implement atomic file writes (temp file + rename)
- [ ] Add file locking for concurrent safety
- [ ] Migrate `FoundationProcessor` to use CheckpointManager
- [ ] Migrate `ScoringProcessor` to use CheckpointManager
- [ ] Remove duplicate checkpoint code
- [ ] Write comprehensive tests
- [ ] Test atomic writes and error recovery

**Example Implementation**:
```python
from typing import TypeVar, Generic
from pydantic import BaseModel

T = TypeVar('T', bound=BaseModel)

class CheckpointManager(Generic[T]):
    def __init__(self, checkpoint_path: str, model_class: type[T]):
        self.checkpoint_path = checkpoint_path
        self.model_class = model_class

    def load(self) -> T:
        """Load checkpoint with validation"""

    def save(self, data: T) -> None:
        """Atomically save checkpoint"""

    def add_processed_item(self, item: str) -> None:
        """Atomically add item to processed list"""
```

**Validation**:
```bash
pytest tests/unit/test_checkpoint_manager.py
```

---

## Medium Priority Items

### MP-1: Architecture - Refactor Config to Dependency Injection
**Status**: ⏳ Not Started
**Priority**: Medium
**Effort**: 1 day
**Dependencies**: None
**Files**: `config.py`, `main.py`, all processors

**Description**: Convert Config from static class to instance-based for testability.

**Tasks**:
- [ ] Refactor `Config` class to use `__init__` method
- [ ] Support loading from different `.env` files
- [ ] Update all references to Config (processors, main.py)
- [ ] Create `ConfigBuilder` for test configurations
- [ ] Add validation in `__init__` instead of class method
- [ ] Update tests to use instance configs
- [ ] Document configuration patterns

**Example Refactor**:
```python
class Config:
    def __init__(self, env_file: Optional[str] = None):
        if env_file:
            load_dotenv(env_file)
        else:
            load_dotenv()

        self.perplexity_api_key = os.getenv('PERPLEXITY_API_KEY')
        self.openai_api_key = os.getenv('OPENAI_API_KEY')
        # ... load all settings

        self.validate()

    def validate(self) -> None:
        """Validate required configuration"""
        if not self.perplexity_api_key:
            raise ConfigurationError(
                "PERPLEXITY_API_KEY not found. "
                "Please set it in your .env file."
            )
```

**Validation**:
```bash
pytest tests/unit/test_config.py
```

---

### MP-2: Refactoring - Extract Base API Client
**Status**: ⏳ Not Started
**Priority**: Medium
**Effort**: 1 day
**Dependencies**: HP-5 (Exception hierarchy)
**Files**: New `src/base_api_client.py`, updates to API clients

**Description**: Eliminate duplicate retry/error handling logic.

**Tasks**:
- [ ] Create `src/base_api_client.py`
- [ ] Implement `BaseAPIClient` class
- [ ] Extract common retry logic with exponential backoff
- [ ] Extract rate limiting handling (429)
- [ ] Extract authentication error handling (401)
- [ ] Extract server error handling (500+)
- [ ] Extract timeout handling
- [ ] Update `PerplexityClient` to inherit from base
- [ ] Update `OpenAIClient` to inherit from base
- [ ] Remove duplicate code
- [ ] Write tests for base client

**Example Base Class**:
```python
class BaseAPIClient:
    def __init__(self, api_key: str, timeout: int, max_retries: int):
        self.api_key = api_key
        self.timeout = timeout
        self.max_retries = max_retries
        self.logger = logging.getLogger(self.__class__.__name__)

    def _request_with_retry(
        self,
        method: str,
        url: str,
        **kwargs
    ) -> requests.Response:
        """Generic retry logic with exponential backoff"""
        for attempt in range(self.max_retries):
            try:
                response = requests.request(
                    method, url, timeout=self.timeout, **kwargs
                )
                self._handle_response_errors(response, attempt)
                return response
            except requests.exceptions.Timeout:
                self._handle_timeout(attempt)
        raise APIError("Max retries exceeded")
```

**Validation**:
```bash
pytest tests/unit/test_base_api_client.py
```

---

### MP-3: Refactoring - Break Down Long Methods
**Status**: ⏳ Not Started
**Priority**: Medium
**Effort**: 2 days
**Dependencies**: None
**Files**: `main.py`, `foundation_processor.py`, `scoring_processor.py`

**Description**: Refactor methods over 50 lines into smaller, focused functions.

**Tasks**:
- [ ] Refactor `main()` (177 lines → ~30 lines)
  - [ ] Extract `_initialize_components()`
  - [ ] Extract `_handle_checkpoint_resets()`
  - [ ] Extract `_run_research_phase()`
  - [ ] Extract `_run_scoring_phase()`
  - [ ] Extract `_report_completion()`
- [ ] Refactor `FoundationProcessor.process_all()` (115 lines → ~40 lines)
  - [ ] Extract `_initialize_processing()`
  - [ ] Extract `_get_foundations_to_process()`
  - [ ] Extract `_process_foundations_batch()`
  - [ ] Extract `_report_summary()`
- [ ] Refactor `ScoringProcessor.score_all()` (105 lines → ~40 lines)
  - [ ] Extract `_prepare_scoring_context()`
  - [ ] Extract `_score_single_dossier()`
  - [ ] Extract `_handle_scoring_error()`
- [ ] Update tests for new methods
- [ ] Verify all functionality unchanged

**Example Refactor**:
```python
# Before: 177 line main() function
def main():
    args = parse_arguments()
    logger = setup_logging(Config.LOG_FILE)
    # ... 170+ lines of logic

# After: Broken into focused functions
def main():
    args = parse_arguments()
    logger = setup_logging(Config.LOG_FILE)

    config = _initialize_configuration(args)
    _handle_checkpoint_resets(args, config)
    components = _initialize_components(args, config)

    if args.dry_run:
        _run_dry_run_validation(args, components)
        return

    if args.phase in ("research", "both"):
        _run_research_phase(args, components)

    if args.phase in ("score", "both"):
        _run_scoring_phase(args, components)

    _report_completion(args, config)
```

**Validation**:
```bash
pytest tests/integration/test_end_to_end.py
```

---

### MP-4: Code Quality - Extract Magic Numbers to Constants
**Status**: ⏳ Not Started
**Priority**: Medium
**Effort**: 4 hours
**Dependencies**: None
**Files**: `scoring_processor.py`, `foundation_processor.py`, `utils.py`

**Description**: Replace hard-coded values with named constants.

**Tasks**:
- [ ] Create constants module or section in each file
- [ ] Extract band thresholds (22, 18, 14)
- [ ] Extract rationale max chars (600)
- [ ] Extract max filename length (100)
- [ ] Extract CSV header row number (2)
- [ ] Extract default retry wait times
- [ ] Document what each constant represents
- [ ] Update all references to use constants

**Example Constants**:
```python
# scoring_processor.py
# Priority Band Thresholds (based on AHEAD scoring rubric)
BAND_A_MIN_SCORE = 22
BAND_A_MAX_SCORE = 25
BAND_B_MIN_SCORE = 18
BAND_B_MAX_SCORE = 21
BAND_C_MIN_SCORE = 14
BAND_C_MAX_SCORE = 17
BAND_D_MAX_SCORE = 13

# Output formatting
RATIONALE_MAX_CHARS = 600

# utils.py
MAX_FILENAME_LENGTH = 100
FILENAME_SAFE_PATTERN = r'[^\w\-_]'

# foundation_processor.py
CSV_HEADER_ROW = 1  # 0-indexed
CSV_DATA_START_ROW = 2  # 1-indexed for error messages
```

**Validation**:
```bash
pytest tests/  # All tests should pass
```

---

### MP-5: Performance - Add Concurrent Processing
**Status**: ⏳ Not Started
**Priority**: Medium
**Effort**: 2 days
**Dependencies**: HP-6 (Checkpoint Manager with locking)
**Files**: `foundation_processor.py`, `scoring_processor.py`, `main.py`

**Description**: Add option to process multiple foundations concurrently.

**Tasks**:
- [ ] Add `--concurrency N` CLI argument
- [ ] Implement concurrent processing in `FoundationProcessor`
- [ ] Implement concurrent processing in `ScoringProcessor`
- [ ] Add thread-safe checkpoint updates
- [ ] Add proper error aggregation across threads
- [ ] Add rate limiting across concurrent requests
- [ ] Respect API rate limits with semaphore
- [ ] Add progress tracking for concurrent execution
- [ ] Write concurrency tests
- [ ] Document concurrency behavior and limits

**Example Implementation**:
```python
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

class FoundationProcessor:
    def process_all_concurrent(
        self,
        input_csv: str,
        max_workers: int = 3
    ):
        """Process foundations concurrently with rate limiting"""
        foundations = self._get_foundations_to_process(input_csv)

        # Semaphore for rate limiting
        rate_limiter = threading.Semaphore(max_workers)

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {
                executor.submit(
                    self._process_with_rate_limit,
                    foundation,
                    rate_limiter
                ): foundation
                for foundation in foundations
            }

            for future in as_completed(futures):
                foundation = futures[future]
                try:
                    result = future.result()
                    self._handle_result(foundation, result)
                except Exception as e:
                    self._handle_error(foundation, e)
```

**Validation**:
```bash
pytest tests/integration/test_concurrent_processing.py
python main.py --phase research --concurrency 3
```

---

### MP-6: Error Handling - Improve Error Messages
**Status**: ⏳ Not Started
**Priority**: Medium
**Effort**: 1 day
**Dependencies**: HP-5 (Exception hierarchy)
**Files**: All modules with error handling

**Description**: Make error messages actionable and user-friendly.

**Tasks**:
- [ ] Audit all error messages for clarity
- [ ] Add actionable guidance to each error
- [ ] Include context (file names, line numbers, etc.)
- [ ] Specify which component failed (Perplexity vs OpenAI)
- [ ] Add suggested fixes to common errors
- [ ] Create error code system (AHEAD-001, etc.)
- [ ] Add troubleshooting guide to docs
- [ ] Test error message readability

**Before/After Examples**:
```python
# Before
raise Exception("Invalid API key")

# After
raise PerplexityAPIError(
    "Perplexity API authentication failed (401). "
    "Please verify your API key is correct in the .env file. "
    "Expected format: PERPLEXITY_API_KEY=pplx-xxxxxxxx "
    "Get your API key at: https://www.perplexity.ai/settings/api",
    status_code=401,
    error_code="AHEAD-API-001"
)
```

**Validation**:
- Manual testing of error scenarios
- User testing of error message clarity

---

### MP-7: UX - Add Progress Indicators
**Status**: ⏳ Not Started
**Priority**: Medium
**Effort**: 4 hours
**Dependencies**: None
**Files**: `foundation_processor.py`, `scoring_processor.py`

**Description**: Add progress bars and ETA for long-running operations.

**Tasks**:
- [ ] Add `tqdm>=4.66.0` to requirements
- [ ] Add progress bar to `FoundationProcessor.process_all()`
- [ ] Add progress bar to `ScoringProcessor.score_all()`
- [ ] Show ETA based on average processing time
- [ ] Show current foundation being processed
- [ ] Make progress bars respect log level (quiet mode)
- [ ] Add `--quiet` flag to disable progress bars
- [ ] Test progress bar rendering

**Example Implementation**:
```python
from tqdm import tqdm

def process_all(self, input_csv: str):
    foundations = self._get_foundations_to_process(input_csv)

    with tqdm(
        total=len(foundations),
        desc="Processing foundations",
        unit="foundation"
    ) as pbar:
        for foundation in foundations:
            pbar.set_description(f"Processing {foundation['name']}")
            result = self.process_foundation(foundation)
            pbar.update(1)
```

**Validation**:
```bash
python main.py --phase research
# Should show: Processing foundations: 45%|████▌     | 9/20 [02:15<02:45, 15.0s/foundation]
```

---

### MP-8: Validation - Expand Dry-Run Checks
**Status**: ⏳ Not Started
**Priority**: Medium
**Effort**: 1 day
**Dependencies**: HP-4 (Pydantic models)
**Files**: `main.py`, processors

**Description**: Make dry-run mode thoroughly validate all inputs.

**Tasks**:
- [ ] Validate CSV structure and content (not just existence)
- [ ] Validate prompt templates render correctly
- [ ] Test API credentials with ping/health endpoints
- [ ] Check output directory write permissions
- [ ] Validate disk space availability
- [ ] Parse and validate all foundations
- [ ] Validate scoring mode compatibility
- [ ] Check for required columns in CSV
- [ ] Print detailed validation report
- [ ] Exit with specific error codes

**Example Dry-Run Output**:
```
--- DRY RUN MODE ---

✓ Configuration valid
✓ API credentials verified
  - Perplexity: Valid (tier: paid)
  - OpenAI: Valid (model: gpt-5.2 available)
✓ Input CSV valid (5 foundations)
  - All required columns present
  - No empty foundation names
  - 3 foundations have websites
✓ Prompt templates valid
  - Research template: OK
  - Scoring template: OK
✓ Output directory writable
  - Free space: 45.2 GB
✓ All validations passed

Ready to process 5 foundations.
Run without --dry-run to start.
```

**Validation**:
```bash
python main.py --phase both --dry-run
```

---

### MP-9: Code Quality - Add Comprehensive Docstrings
**Status**: ⏳ Not Started
**Priority**: Medium
**Effort**: 2 days
**Dependencies**: None
**Files**: All modules

**Description**: Add Google-style docstrings to all classes and functions.

**Tasks**:
- [ ] Add module-level docstrings
- [ ] Add class docstrings with examples
- [ ] Add method docstrings with:
  - [ ] Description
  - [ ] Args with types
  - [ ] Returns with types
  - [ ] Raises with exception types
  - [ ] Side effects
  - [ ] Examples where helpful
- [ ] Document complex algorithms inline
- [ ] Generate API documentation with Sphinx
- [ ] Review docstrings for clarity

**Example Docstring**:
```python
def score_all(
    self,
    dossier_dir: str,
    scoring_mode: str = "dossier_only",
    website_by_name: Optional[Dict[str, str]] = None
) -> None:
    """
    Score all latest dossiers found in the specified directory.

    Processes each dossier through the OpenAI API to evaluate against
    the AHEAD prioritization rubric. Generates individual scorecards
    and updates the master scores CSV and markdown files.

    Args:
        dossier_dir: Path to directory containing markdown dossiers.
            Must be an existing directory with .md files.
        scoring_mode: Evidence gathering mode. Options:
            - 'dossier_only': Use only information from existing dossiers
            - 'web_search': Supplement with OpenAI web search
            - 'lookup': Alias for web_search
        website_by_name: Optional mapping of foundation names to their
            official websites for prioritizing search results.

    Raises:
        FileNotFoundError: If dossier_dir doesn't exist.
        ValueError: If scoring_mode is invalid.
        OpenAIAPIError: If OpenAI API calls fail after retries.

    Side Effects:
        - Writes scorecard markdown files to SCORING_SCORECARDS_DIR
        - Appends rows to scores.csv
        - Updates scores.md with ranked results
        - Updates scoring_checkpoint.json after each dossier

    Example:
        >>> processor = ScoringProcessor(client, prompts, config)
        >>> processor.score_all(
        ...     dossier_dir="output",
        ...     scoring_mode="web_search"
        ... )
        Found 5 dossiers to score
        [1/5] Scoring: wellcome_trust_20231201_143022.md
        ...
    """
```

**Validation**:
```bash
# Generate docs
sphinx-build -b html docs/ docs/_build/
# Check docstring coverage
interrogate src/ --verbose
```

---

### MP-10: Data Model - Make Scoring Criteria Configurable
**Status**: ⏳ Not Started
**Priority**: Medium
**Effort**: 1 day
**Dependencies**: HP-4 (Pydantic models), MP-1 (Config refactor)
**Files**: `config.py`, `scoring_processor.py`, `prompts/foundation_scoring.txt`

**Description**: Move hard-coded scoring criteria to configuration.

**Tasks**:
- [ ] Define `ScoringCriterion` model
- [ ] Create criteria configuration in Config or YAML
- [ ] Update `scoring_processor.py` to use configurable criteria
- [ ] Update CSV generation to be dynamic
- [ ] Update markdown generation to be dynamic
- [ ] Update scorecard generation to be dynamic
- [ ] Allow custom criteria via config file
- [ ] Update tests for configurable criteria
- [ ] Document how to add/modify criteria

**Example Configuration**:
```python
# config.py or scoring_criteria.yaml
SCORING_CRITERIA = [
    ScoringCriterion(
        key="alignment_ahead_themes",
        label="Alignment with AHEAD Themes",
        description="How well foundation priorities align with AHEAD focus areas",
        weight=1.0,
        min_score=1,
        max_score=5
    ),
    ScoringCriterion(
        key="funds_knowledge_products",
        label="Funds Knowledge Products",
        description="Evidence of funding research, reports, or knowledge outputs",
        weight=1.0,
        min_score=1,
        max_score=5
    ),
    # ... more criteria
]
```

**Validation**:
```bash
pytest tests/unit/test_scoring_criteria.py
```

---

## Low Priority Items

### LP-1: Documentation - Create Architecture Documentation
**Status**: ⏳ Not Started
**Priority**: Low
**Effort**: 2 days
**Dependencies**: None
**Files**: New `docs/` directory

**Description**: Create comprehensive architecture and design documentation.

**Tasks**:
- [ ] Create `docs/` directory structure
- [ ] Write `architecture.md`:
  - [ ] System overview diagram
  - [ ] Component interaction diagrams
  - [ ] Data flow diagrams
  - [ ] Technology stack
  - [ ] Design decisions and tradeoffs
- [ ] Write `api_reference.md`:
  - [ ] API client documentation
  - [ ] Endpoint specifications
  - [ ] Request/response formats
- [ ] Write `configuration.md`:
  - [ ] All config options explained
  - [ ] Environment variables reference
  - [ ] Configuration examples
- [ ] Write `development.md`:
  - [ ] Setup instructions
  - [ ] Running tests
  - [ ] Code style guidelines
  - [ ] Contributing guidelines
- [ ] Create diagrams with Mermaid or PlantUML
- [ ] Add to README table of contents

**Directory Structure**:
```
docs/
├── architecture.md
├── api_reference.md
├── configuration.md
├── development.md
├── deployment.md
├── troubleshooting.md
└── diagrams/
    ├── system_overview.mmd
    ├── data_flow.mmd
    └── component_interaction.mmd
```

**Validation**:
- Documentation review
- User testing with new developers

---

### LP-2: Performance - Implement Caching Layer
**Status**: ⏳ Not Started
**Priority**: Low
**Effort**: 2 days
**Dependencies**: HP-4 (Pydantic models)
**Files**: New `src/cache_manager.py`, updates to processors

**Description**: Cache API responses to avoid re-processing on failures.

**Tasks**:
- [ ] Create `src/cache_manager.py`
- [ ] Implement file-based cache with TTL
- [ ] Add cache for Perplexity API responses
- [ ] Add cache for OpenAI API responses
- [ ] Implement cache key generation (hash of inputs)
- [ ] Add cache invalidation logic
- [ ] Add `--no-cache` CLI flag
- [ ] Add `--clear-cache` CLI flag
- [ ] Track cache hit/miss statistics
- [ ] Write cache tests

**Example Implementation**:
```python
import hashlib
import json
from pathlib import Path
from typing import Optional
from datetime import datetime, timedelta

class CacheManager:
    def __init__(self, cache_dir: str, ttl_hours: int = 24):
        self.cache_dir = Path(cache_dir)
        self.ttl = timedelta(hours=ttl_hours)
        self.cache_dir.mkdir(exist_ok=True)

    def get(self, key: str) -> Optional[str]:
        """Get cached value if exists and not expired"""
        cache_file = self._get_cache_path(key)
        if not cache_file.exists():
            return None

        # Check TTL
        file_time = datetime.fromtimestamp(cache_file.stat().st_mtime)
        if datetime.now() - file_time > self.ttl:
            cache_file.unlink()
            return None

        return cache_file.read_text(encoding='utf-8')

    def set(self, key: str, value: str) -> None:
        """Cache a value"""
        cache_file = self._get_cache_path(key)
        cache_file.write_text(value, encoding='utf-8')

    def _get_cache_path(self, key: str) -> Path:
        hash_key = hashlib.sha256(key.encode()).hexdigest()
        return self.cache_dir / f"{hash_key}.cache"
```

**Validation**:
```bash
pytest tests/unit/test_cache_manager.py
python main.py --phase research  # Should use cache on second run
```

---

### LP-3: DevOps - Set Up CI/CD Pipeline
**Status**: ⏳ Not Started
**Priority**: Low
**Effort**: 1 day
**Dependencies**: HP-3 (Unit tests)
**Files**: New `.github/workflows/ci.yml`

**Description**: Automate testing, linting, and quality checks.

**Tasks**:
- [ ] Create `.github/workflows/ci.yml`
- [ ] Set up Python environment (3.11+)
- [ ] Run unit tests with pytest
- [ ] Run type checking with mypy
- [ ] Run linting with ruff
- [ ] Run security scanning with bandit
- [ ] Generate coverage reports
- [ ] Upload coverage to Codecov
- [ ] Add status badge to README
- [ ] Set up branch protection rules

**Example Workflow**:
```yaml
name: CI

on:
  push:
    branches: [ main, develop ]
  pull_request:
    branches: [ main ]

jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python-version: ["3.10", "3.11", "3.12"]

    steps:
      - uses: actions/checkout@v4

      - name: Set up Python ${{ matrix.python-version }}
        uses: actions/setup-python@v5
        with:
          python-version: ${{ matrix.python-version }}

      - name: Install dependencies
        run: |
          pip install -r requirements.txt
          pip install -r requirements-dev.txt

      - name: Run tests
        run: pytest tests/ -v --cov=src --cov-report=xml

      - name: Type checking
        run: mypy src/

      - name: Linting
        run: ruff check src/

      - name: Security scan
        run: bandit -r src/

      - name: Upload coverage
        uses: codecov/codecov-action@v3
        with:
          file: ./coverage.xml
```

**Validation**:
- Push to GitHub and verify workflow runs
- Check all status checks pass

---

### LP-4: DevOps - Add Pre-commit Hooks
**Status**: ⏳ Not Started
**Priority**: Low
**Effort**: 2 hours
**Dependencies**: None
**Files**: New `.pre-commit-config.yaml`

**Description**: Enforce code quality checks before commits.

**Tasks**:
- [ ] Add `pre-commit` to requirements-dev.txt
- [ ] Create `.pre-commit-config.yaml`
- [ ] Add black formatter hook
- [ ] Add ruff linter hook
- [ ] Add mypy type checker hook
- [ ] Add trailing whitespace checker
- [ ] Add end-of-file fixer
- [ ] Add large file checker
- [ ] Document pre-commit setup in README
- [ ] Run `pre-commit install`

**Example Config**:
```yaml
repos:
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v4.5.0
    hooks:
      - id: trailing-whitespace
      - id: end-of-file-fixer
      - id: check-yaml
      - id: check-added-large-files
        args: ['--maxkb=1000']

  - repo: https://github.com/psf/black
    rev: 24.1.1
    hooks:
      - id: black
        language_version: python3.11

  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.2.0
    hooks:
      - id: ruff
        args: [--fix, --exit-non-zero-on-fix]

  - repo: https://github.com/pre-commit/mirrors-mypy
    rev: v1.8.0
    hooks:
      - id: mypy
        additional_dependencies: [types-all]
```

**Validation**:
```bash
pre-commit install
pre-commit run --all-files
```

---

### LP-5: DevOps - Add Semantic Versioning
**Status**: ⏳ Not Started
**Priority**: Low
**Effort**: 2 hours
**Dependencies**: None
**Files**: New `src/__init__.py`, `pyproject.toml`

**Description**: Add version tracking and semantic versioning.

**Tasks**:
- [ ] Create `pyproject.toml` with project metadata
- [ ] Add version to `src/__init__.py`
- [ ] Add `--version` CLI flag
- [ ] Set up semantic versioning (MAJOR.MINOR.PATCH)
- [ ] Document version update process
- [ ] Add changelog generation
- [ ] Tag releases in git

**Example Files**:
```python
# src/__init__.py
__version__ = "1.0.0"
__author__ = "AHEAD Centre, UCL GBSH"
__license__ = "MIT"
```

```toml
# pyproject.toml
[project]
name = "ahead-foundations"
version = "1.0.0"
description = "Foundation research and prioritization tool for AHEAD Centre"
authors = [{name = "AHEAD Centre", email = "ahead@ucl.ac.uk"}]
license = {text = "MIT"}
requires-python = ">=3.10"
dependencies = [
    "requests>=2.32.0",
    "python-dotenv>=1.0.0",
    "pydantic>=2.0.0",
]

[project.scripts]
ahead-foundations = "main:main"
```

**Validation**:
```bash
python main.py --version
# Output: AHEAD Foundation Research v1.0.0
```

---

### LP-6: UX - Improve CLI with Click/Typer
**Status**: ⏳ Not Started
**Priority**: Low
**Effort**: 1 day
**Dependencies**: None
**Files**: Refactor `main.py` to use Click/Typer

**Description**: Replace argparse with modern CLI framework for better UX.

**Tasks**:
- [ ] Add `click>=8.1.0` or `typer>=0.9.0` to requirements
- [ ] Refactor argument parsing to use Click/Typer
- [ ] Add command groups (research, score, etc.)
- [ ] Add rich help text with examples
- [ ] Add input validation decorators
- [ ] Add colored output support
- [ ] Add interactive prompts for missing values
- [ ] Add shell completion generation
- [ ] Update documentation with new CLI

**Example with Typer**:
```python
import typer
from typing import Optional
from enum import Enum

app = typer.Typer(help="AHEAD Foundation Research Application")

class Phase(str, Enum):
    research = "research"
    score = "score"
    both = "both"

class Model(str, Enum):
    sonar = "sonar"
    sonar_pro = "sonar-pro"

@app.command()
def run(
    phase: Phase = typer.Option(
        Phase.research,
        help="Which phase to run"
    ),
    input_file: Path = typer.Option(
        "input/foundations.csv",
        help="Path to input CSV file"
    ),
    model: Optional[Model] = typer.Option(
        None,
        help="Perplexity model to use"
    ),
    dry_run: bool = typer.Option(
        False,
        help="Validate configuration without making API calls"
    ),
):
    """Run the AHEAD foundation research and scoring pipeline."""
    # Implementation

if __name__ == "__main__":
    app()
```

**Validation**:
```bash
python main.py --help  # Should show rich help
python main.py run --phase research
```

---

### LP-7: Performance - Database for Intermediate Storage
**Status**: ⏳ Not Started
**Priority**: Low
**Effort**: 3 days
**Dependencies**: HP-4 (Pydantic models)
**Files**: New `src/database.py`, updates to processors

**Description**: Replace JSON checkpoints with SQLite for better performance.

**Tasks**:
- [ ] Create `src/database.py` with SQLAlchemy models
- [ ] Design database schema
- [ ] Create migrations system (Alembic)
- [ ] Implement database-backed checkpoint storage
- [ ] Implement query interface for results
- [ ] Add database export to CSV/JSON
- [ ] Migrate existing checkpoint logic
- [ ] Add database vacuum/optimize commands
- [ ] Write database tests
- [ ] Document database schema

**Example Schema**:
```python
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Text
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class Foundation(Base):
    __tablename__ = 'foundations'

    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True, nullable=False)
    aliases = Column(String)
    website = Column(String)
    notes = Column(Text)
    created_at = Column(DateTime)

class ResearchResult(Base):
    __tablename__ = 'research_results'

    id = Column(Integer, primary_key=True)
    foundation_id = Column(Integer, ForeignKey('foundations.id'))
    content = Column(Text)
    file_path = Column(String)
    processed_at = Column(DateTime)
    status = Column(String)  # success, failed, pending
```

**Validation**:
```bash
pytest tests/unit/test_database.py
python main.py --phase research --use-database
```

---

### LP-8: Monitoring - Add Structured Logging
**Status**: ⏳ Not Started
**Priority**: Low
**Effort**: 1 day
**Dependencies**: None
**Files**: `src/utils.py`, all modules with logging

**Description**: Replace standard logging with structured logging for better analysis.

**Tasks**:
- [ ] Add `structlog>=23.2.0` to requirements
- [ ] Refactor `setup_logging()` to use structlog
- [ ] Add JSON log format option
- [ ] Add context processors (timestamp, level, etc.)
- [ ] Add request ID tracking
- [ ] Update all logging calls to use structured format
- [ ] Add log aggregation examples (ELK, Splunk)
- [ ] Document logging best practices

**Example**:
```python
import structlog

logger = structlog.get_logger()

# Old style
logger.info(f"Processing {foundation_name}")

# New structured style
logger.info(
    "foundation.processing.started",
    foundation_name=foundation_name,
    foundation_count=total,
    phase="research",
    request_id=request_id
)
```

**Validation**:
```bash
python main.py --phase research --log-format json
# Should output JSON logs suitable for log aggregation
```

---

### LP-9: Testing - Add Integration Tests
**Status**: ⏳ Not Started
**Priority**: Low
**Effort**: 2 days
**Dependencies**: HP-3 (Unit tests)
**Files**: New `tests/integration/`

**Description**: Add end-to-end integration tests with real API calls (test mode).

**Tasks**:
- [ ] Create `tests/integration/` directory
- [ ] Set up test fixtures with sample data
- [ ] Write end-to-end test for research phase
- [ ] Write end-to-end test for scoring phase
- [ ] Write end-to-end test for both phases
- [ ] Test checkpoint resume functionality
- [ ] Test error recovery scenarios
- [ ] Use VCR.py for recording/replaying API calls
- [ ] Add integration test CI workflow (separate from unit tests)
- [ ] Document how to run integration tests

**Example Test**:
```python
import pytest
from pathlib import Path

@pytest.mark.integration
def test_full_research_pipeline(tmp_path):
    """Test complete research pipeline from CSV to dossiers"""
    # Setup
    input_csv = tmp_path / "foundations.csv"
    input_csv.write_text("foundation_name\nTest Foundation\n")

    # Run
    from main import main
    result = main([
        "--input", str(input_csv),
        "--phase", "research",
        "--output-dir", str(tmp_path / "output")
    ])

    # Assert
    assert result == 0
    output_files = list((tmp_path / "output").glob("*.md"))
    assert len(output_files) == 1
    assert "Test Foundation" in output_files[0].read_text()
```

**Validation**:
```bash
pytest tests/integration/ -v --vcr-record=once
```

---

### LP-10: Security - Add Secrets Management
**Status**: ⏳ Not Started
**Priority**: Low
**Effort**: 1 day
**Dependencies**: None
**Files**: New `src/secrets_manager.py`, `config.py`

**Description**: Support loading secrets from cloud secret managers.

**Tasks**:
- [ ] Add support for AWS Secrets Manager
- [ ] Add support for Azure Key Vault
- [ ] Add support for Google Secret Manager
- [ ] Add support for HashiCorp Vault
- [ ] Create `SecretsManager` abstraction
- [ ] Update Config to use secrets manager
- [ ] Add local development mode (still use .env)
- [ ] Document secrets setup for each provider
- [ ] Add secrets rotation documentation

**Example Implementation**:
```python
from abc import ABC, abstractmethod
from typing import Optional

class SecretsManager(ABC):
    @abstractmethod
    def get_secret(self, key: str) -> Optional[str]:
        pass

class AWSSecretsManager(SecretsManager):
    def __init__(self, region: str = "us-east-1"):
        import boto3
        self.client = boto3.client('secretsmanager', region_name=region)

    def get_secret(self, key: str) -> Optional[str]:
        try:
            response = self.client.get_secret_value(SecretId=key)
            return response['SecretString']
        except Exception:
            return None

class EnvSecretsManager(SecretsManager):
    """Fallback to environment variables for local dev"""
    def get_secret(self, key: str) -> Optional[str]:
        return os.getenv(key)
```

**Validation**:
```bash
# Local development
export SECRETS_BACKEND=env
python main.py --phase research

# Production with AWS
export SECRETS_BACKEND=aws
export AWS_REGION=us-east-1
python main.py --phase research
```

---

## Progress Tracking

### Overall Progress

**High Priority**: 3/6 completed (50%)
**Medium Priority**: 0/10 completed (0%)
**Low Priority**: 0/10 completed (0%)
**Total**: 3/26 completed (12%)

### Velocity Tracking

| Week | Items Completed | Total Completed | Notes |
|------|----------------|-----------------|-------|
| 2025-12-14 | HP-1, HP-2 | 2 | Security improvements + test infrastructure |
| 2025-12-15 | HP-5 | 3 | Custom exception hierarchy with actionable error messages |

---

## Notes & Decisions

### 2025-12-14: Initial Review Completed
- Completed comprehensive code review
- Identified 26 refactoring items across 3 priority levels
- Created tracking document
- Ready to begin implementation

### 2025-12-14: HP-1 Completed - Security Dependencies Updated
- **Completed**: HP-1: Security - Update Dependencies
- Updated `requests` library from 2.31.0 to 2.32.5 (fixes CVE-2023-32681)
- Updated `python-dotenv` from 1.0.0 to 1.2.1
- Created `requirements-dev.txt` with development tooling
- Added pip-audit, pytest, ruff, black, mypy, bandit, pre-commit
- Verified: No security vulnerabilities in production dependencies
- Changed dependency pinning strategy from exact (`==`) to range-based (`>=X,<Y`)
- All API clients tested and working correctly

### 2025-12-14: HP-2 Completed - File Path Security Hardening
- **Completed**: HP-2: Security - Input Sanitization for File Paths
- Completely rewrote `sanitize_filename()` with comprehensive security hardening
- Added `os.path.basename()` to prevent directory traversal
- Strips all path separators (`/`, `\`) and traversal sequences (`..`)
- Validates inputs (non-empty, string type)
- Replaces unsafe characters with underscores
- Prevents hidden file creation (leading dots)
- Intelligently preserves file extensions during length truncation
- Created comprehensive test suite: 29 tests, all passing
- Tests cover: Unix/Windows traversal, absolute paths, null bytes, control chars, unicode
- **Application now protected against directory traversal attacks**

### 2025-12-15: HP-5 Completed - Custom Exception Hierarchy
- **Completed**: HP-5: Error Handling - Create Exception Hierarchy
- Created comprehensive exception hierarchy in `src/exceptions.py`
- Base `AHEADException` with error codes and context
- Specialized exceptions for all error categories (API, validation, configuration, files, processing)
- Updated 6 modules to use custom exceptions:
  - `config.py` - Configuration and API key errors
  - `src/api_client.py` - Perplexity API errors with retry guidance
  - `src/openai_client.py` - OpenAI API errors with detailed troubleshooting
  - `src/prompt_manager.py` - Template validation errors
  - `src/foundation_processor.py` - CSV, checkpoint, and file operation errors
  - `src/scoring_processor.py` - Dossier and scoring errors
- All error messages now provide:
  - Clear problem description
  - Actionable next steps
  - Context (file paths, API names, error codes)
  - Links to documentation where helpful
- **Application now provides professional, helpful error messages**

### Decision Log

| Date | Decision | Rationale | Impact |
|------|----------|-----------|--------|
| 2025-12-14 | Use Pydantic for data validation | Strong typing, validation, better error messages | Medium - requires adding dependency |
| 2025-12-14 | Prioritize security fixes first | Security vulnerabilities pose immediate risk | High - must update dependencies |
| - | - | - | - |

---

## How to Use This Document

1. **Starting a new task**:
   - Change status from ⏳ to 🚧
   - Assign owner
   - Create feature branch: `refactor/HP-1-security-dependencies`

2. **Completing a task**:
   - Check all subtasks
   - Run validation commands
   - Change status to ✅
   - Update progress tracking
   - Commit with reference: `Fixes HP-1: Updated dependencies`

3. **Deferring a task**:
   - Change status to ⏸️
   - Add note explaining why in Notes section

4. **Weekly review**:
   - Update velocity tracking
   - Reprioritize if needed
   - Document decisions and blockers

---

## Reference Links

- [Main Code Review Document](./code_review.md) (if created)
- [Architecture Diagrams](../docs/diagrams/) (when created)
- [Testing Strategy](../docs/testing.md) (when created)
- [Contributing Guide](../CONTRIBUTING.md) (when created)

---

**Last Updated**: 2025-12-14
**Next Review**: TBD
