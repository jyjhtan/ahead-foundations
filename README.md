# AHEAD Foundation Research Application

A Python CLI application for systematically researching philanthropic foundations using the Perplexity API. Built for UCL GBSH's AHEAD Centre (Centre for Asian Health Equity Action and Development) to support foundation partnership analysis.

## Overview

This application processes a list of foundations one-by-one, sending a detailed research prompt to the Perplexity API for each foundation, and generating structured Markdown dossiers with:

- Executive summaries
- Foundation snapshots (mission, priorities, geographic focus)
- Published case studies analysis
- Funding approach and constraints
- Relationship pathways for outreach
- IEEE-formatted citations

## Features

- CSV-based input for easy foundation list management
- Template-based prompt customization
- Individual and combined Markdown outputs
- Checkpoint/resume capability for interrupted processing
- Comprehensive error handling
- Rate limiting compliance
- Detailed logging (console and file)

## Prerequisites

- Python 3.8 or higher
- Perplexity API key ([Get yours here](https://www.perplexity.ai/settings/api))
- Internet connection

## Installation

### 1. Clone or download this repository

```bash
cd ahead-foundations
```

### 2. Create a virtual environment (recommended)

**Windows:**
```bash
python -m venv venv
venv\Scripts\activate
```

**macOS/Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

## Configuration

### 1. Set up environment variables

Copy the example environment file:

```bash
cp .env.example .env
```

Edit `.env` and add your Perplexity API key (and optionally your OpenAI API key for phase-2 scoring):

```env
PERPLEXITY_API_KEY=your_actual_api_key_here
OPENAI_API_KEY=your_actual_openai_key_here
OPENAI_MODEL=gpt-5.2
OPENAI_WEB_SEARCH_TOOL=web_search
PERPLEXITY_MODEL=sonar-pro
REQUEST_TIMEOUT=120
MAX_RETRIES=3
RATE_LIMIT_DELAY=2.0
```

**Configuration options:**

**API Settings:**
- `PERPLEXITY_API_KEY` (required): Your Perplexity API authentication key
- `PERPLEXITY_MODEL`: Choose `sonar` or `sonar-pro` (default: `sonar-pro`)
- `REQUEST_TIMEOUT`: API request timeout in seconds (default: 120)
- `MAX_RETRIES`: Maximum retry attempts for failed requests (default: 3)
- `RATE_LIMIT_DELAY`: Delay between API requests in seconds (default: 2.0)
  - Free tier: Use 12.0+ seconds
  - Paid tier: Use 1.0-2.0 seconds

**Search Options:**
- `SEARCH_RECENCY_FILTER`: Filter results by time period (options: `day`, `week`, `month`, `year`, or leave empty)
  - Example: `SEARCH_RECENCY_FILTER=month` to get only results from the last 30 days
- `SEARCH_CONTEXT_SIZE`: Amount of context to retrieve (options: `low`, `medium`, `high`)
  - `low`: Faster, lower cost, less comprehensive
  - `medium`: Balanced (default)
  - `high`: Most comprehensive, higher cost and processing time
- `RETURN_RELATED_QUESTIONS`: Include related questions in results (`true` or `false`, default: `false`)
- `RETURN_IMAGES`: Include images in results (`true` or `false`, default: `false`)

### 2. Prepare your input CSV

Edit [input/foundations.csv](input/foundations.csv) with your foundation list:

```csv
foundation_name,aliases,website,notes
Bill & Melinda Gates Foundation,"Gates Foundation, BMGF",https://www.gatesfoundation.org/,Major global health funder
Wellcome Trust,,https://wellcome.org/,UK-based with global health research focus
Robert Wood Johnson Foundation,RWJF,https://www.rwjf.org/,US health equity leader
```

**Encoding:** Save the CSV as UTF-8 if possible. The app will try UTF-8 (with/without BOM) and falls back to Windows-1252 if needed.

**CSV format:**

- `foundation_name` (required): Official foundation name
- `aliases` (optional): Alternative names, comma-separated
- `website` (optional): Official website URL used as the primary source in the prompt
- `notes` (optional): Internal notes (not sent to API)

## Usage

### Basic usage

Process all foundations in the default input file:

```bash
python main.py
```

### Phase 2: Score dossiers (rubric)

Score existing dossier Markdown files using the OpenAI API:

```bash
python main.py --phase score --dossier-dir output --score-mode dossier_only
```

Optionally, enable OpenAI web search to supplement the dossier before scoring:

```bash
python main.py --phase score --dossier-dir output --score-mode web_search
```

Run both phases back-to-back:

```bash
python main.py --phase both
```

### Validate configuration (dry run)

Test your setup without making API calls:

```bash
python main.py --dry-run
```

This will:
- Validate your API key exists
- Check the prompt template
- Verify the input CSV format
- List all foundations to be processed

For `--phase score` / `--phase both`, it will also validate `OPENAI_API_KEY` and list dossiers found in `--dossier-dir`.

### Use a custom input file

```bash
python main.py --input path/to/your/foundations.csv
```

### Reset checkpoint and start fresh

```bash
python main.py --reset-checkpoint
```

Use this to reprocess all foundations, ignoring previous progress.

### Reset scoring checkpoint and start fresh scoring

```bash
python main.py --score-reset-checkpoint
```

### Reset master results file

```bash
python main.py --reset-master
```

Delete the master results file and start with a clean slate. The checkpoint is preserved, so already-processed foundations won't be re-researched unless you also use `--reset-checkpoint`.

### Override model and search options

You can override the `.env` settings using command-line arguments:

**Change the model:**
```bash
python main.py --model sonar          # Use faster, cheaper model
python main.py --model sonar-pro      # Use more capable model
```

**Filter by recency:**
```bash
python main.py --recency month        # Only results from last 30 days
python main.py --recency year         # Only results from last 365 days
python main.py --recency week         # Only results from last 7 days
```

**Adjust search context:**
```bash
python main.py --context-size low     # Faster, less comprehensive
python main.py --context-size medium  # Balanced (default)
python main.py --context-size high    # Most comprehensive, slower
```

**Enable additional features:**
```bash
python main.py --related-questions    # Include related questions
python main.py --images               # Include images in results
```

**Combine multiple options:**
```bash
# Fast, recent research with basic model
python main.py --model sonar --recency month --context-size low

# Comprehensive research with maximum detail
python main.py --model sonar-pro --context-size high --recency year

# Research with all features enabled
python main.py --context-size high --related-questions --images
```

### View all available options

```bash
python main.py --help
```

## Output

All output files are located in the `output/` directory:

```
output/
├── master_results.md                                      # Live-updating cumulative file
├── bill_and_melinda_gates_foundation_20241214_143022.md  # Individual foundation files
├── wellcome_trust_20241214_143045.md
└── robert_wood_johnson_foundation_20241214_143110.md
```

Phase-2 scoring outputs are written to `output/prioritization/`:

```
output/prioritization/
  scores.csv
  scores.md
  scorecards/
```

### Individual files

Each foundation gets its own timestamped markdown file containing the complete research dossier.

### Master results file (Live Updates)

**`master_results.md` is automatically updated after each foundation is processed!**

- Appends results in real-time as research completes
- Includes timestamp for each foundation
- Persists across runs (appends to existing file)
- Great for monitoring progress in real-time
- Can be reset with `--reset-master` flag

### Logs

Located in `logs/`:

- `processing.log`: Detailed execution log
- `research_checkpoint.json`: Phase-1 progress tracking for resume capability
- `scoring_checkpoint.json`: Phase-2 progress tracking for resume capability

## Checkpoint & Resume

The application automatically saves progress after each foundation. If processing is interrupted:

1. Simply run the application again
2. It will skip already-processed foundations
3. Processing continues from where it left off

**Checkpoint file location:** `logs/research_checkpoint.json`

**To start over:** Use `--reset-checkpoint` flag or delete the checkpoint file.

## Error Handling

The application handles various error scenarios gracefully:

### API Errors
- **Rate limiting (429)**: Respects `Retry-After` header and retries
- **Server errors (500+)**: Exponential backoff (1s, 2s, 4s) with 3 retries
- **Authentication (401)**: Exits immediately with clear error message

### Processing Errors
- **Timeout**: Retries up to 3 times, then skips foundation
- **CSV parsing**: Logs and skips malformed rows, continues processing
- **File I/O**: Logs error, attempts recovery, continues processing

Failed foundations are recorded in the checkpoint file for review.

## Troubleshooting

### "PERPLEXITY_API_KEY not found"

**Solution:** Ensure you've created a `.env` file and added your API key:

```bash
cp .env.example .env
# Edit .env and add your API key
```

### "Template file not found"

**Solution:** Ensure `prompts/foundation_research.txt` exists. This should be created during installation.

### "Rate limited" errors

**Solution:** Increase `RATE_LIMIT_DELAY` in your `.env` file:

```env
RATE_LIMIT_DELAY=5.0  # or higher
```

### Timeout errors

**Solution:**
1. Check your internet connection
2. Increase `REQUEST_TIMEOUT` in `.env`:
   ```env
   REQUEST_TIMEOUT=180
   ```

### Processing takes too long

**Expected timing** (for reference):
- ~20-30 seconds per foundation (API response time)
- Plus rate limit delay between requests
- 25 foundations ≈ 10-15 minutes total

**To speed up:**
- Use faster model: `PERPLEXITY_MODEL=sonar` (less detailed)
- Reduce delay (if on paid tier): `RATE_LIMIT_DELAY=1.0`

## Project Structure

```
ahead-foundations/
├── .env.example              # Environment variable template
├── .gitignore                # Git ignore patterns
├── README.md                 # This file
├── requirements.txt          # Python dependencies
├── config.py                 # Configuration management
├── main.py                   # Application entry point
├── src/
│   ├── __init__.py
│   ├── api_client.py         # Perplexity API client
│   ├── foundation_processor.py  # Core processing logic
│   ├── prompt_manager.py     # Prompt template management
│   └── utils.py              # Utility functions
├── prompts/
│   └── foundation_research.txt  # Research prompt template
├── input/
│   └── foundations.csv       # Input foundation list
└── output/                   # All output files (individual + master)
```

## Customizing the Research Prompt

To modify the research instructions:

1. Edit [prompts/foundation_research.txt](prompts/foundation_research.txt)
2. Keep the placeholders: `{{FOUNDATION_NAME}}` and `{{ALIASES_IF_ANY}}`
3. Run the application - changes take effect immediately

## Cost Estimation

**Perplexity API pricing** (as of 2024):

- Sonar: ~$0.005 per 1000 tokens
- Sonar Pro: ~$0.01 per 1000 tokens

**Estimated cost per foundation:** $0.10 - $0.30 (depending on model and response length)

**For 25 foundations:** $2.50 - $7.50 total

Check [Perplexity's pricing page](https://www.perplexity.ai/settings/api) for current rates.

## Security Notes

- Never commit your `.env` file (it's in `.gitignore`)
- Keep your API key confidential
- Review outputs before sharing externally

## Quick Reference: Common Commands

```bash
# Basic run (uses .env settings)
python main.py

# Test configuration without API calls
python main.py --dry-run

# Fast, cheap research (recent data only)
python main.py --model sonar --recency month --context-size low

# Comprehensive, detailed research
python main.py --model sonar-pro --context-size high --recency year

# Use different input file
python main.py --input my-foundations.csv

# Start fresh (ignore checkpoint)
python main.py --reset-checkpoint

# Reset master results file
python main.py --reset-master

# See all options
python main.py --help
```

## Command-Line Options Summary

| Option | Values | Description |
|--------|--------|-------------|
| `--model` | `sonar`, `sonar-pro` | Choose AI model (pro is more capable) |
| `--recency` | `day`, `week`, `month`, `year` | Filter results by time period |
| `--context-size` | `low`, `medium`, `high` | Amount of context to retrieve |
| `--related-questions` | flag | Include related questions |
| `--images` | flag | Include images in results |
| `--input` | path | Custom CSV input file |
| `--reset-checkpoint` | flag | Start fresh, ignore progress |
| `--reset-master` | flag | Delete master results file |
| `--dry-run` | flag | Test without API calls |

## Support

For issues or questions:

1. Check this README's troubleshooting section
2. Review logs in `logs/processing.log`
3. Verify configuration with `python main.py --dry-run`

## License

This application is provided as-is for research purposes by AHEAD Centre.

## Acknowledgments

Built for UCL GBSH's AHEAD Centre (Centre for Asian Health Equity Action and Development) to support foundation partnership research and outreach.
