"""
Foundation processing logic for AHEAD Foundation Research Application
"""
import csv
import json
import logging
import os
import time
from typing import Dict, Set

from src.utils import sanitize_filename, format_timestamp, format_iso_timestamp, ensure_directories_exist
from src.exceptions import (
    FileOperationError,
    CSVValidationError,
    CheckpointError,
    ProcessingError
)


class FoundationProcessor:
    """Processes foundations and generates research reports"""

    def __init__(self, api_client, prompt_manager, config):
        """
        Initialize foundation processor

        Args:
            api_client: PerplexityClient instance
            prompt_manager: PromptManager instance
            config: Configuration object
        """
        self.api_client = api_client
        self.prompt_manager = prompt_manager
        self.config = config
        self.logger = logging.getLogger('ahead_foundations')

        # Ensure output directories exist
        ensure_directories_exist([
            config.RESEARCH_OUTPUT_DIR,
            os.path.dirname(config.RESEARCH_CHECKPOINT_FILE)
        ])

    def load_checkpoint(self) -> Dict:
        """
        Load checkpoint data from file

        Returns:
            dict: Checkpoint data with processed foundations
        """
        checkpoint_path = self.config.RESEARCH_CHECKPOINT_FILE
        legacy_path = getattr(self.config, 'LEGACY_RESEARCH_CHECKPOINT_FILE', '')
        if not os.path.exists(checkpoint_path) and legacy_path and os.path.exists(legacy_path):
            checkpoint_path = legacy_path

        if not os.path.exists(checkpoint_path):
            self.logger.debug("No research checkpoint file found, starting fresh")
            return {
                'processed_foundations': [],
                'failed': [],
                'total_processed': 0
            }

        try:
            with open(checkpoint_path, 'r', encoding='utf-8') as f:
                checkpoint = json.load(f)
                self.logger.info(
                    f"Loaded checkpoint: {checkpoint.get('total_processed', 0)} "
                    f"foundations already processed"
                )
                if checkpoint_path != self.config.RESEARCH_CHECKPOINT_FILE:
                    self.logger.info(
                        f"Migrating legacy checkpoint to {self.config.RESEARCH_CHECKPOINT_FILE}"
                    )
                    self.save_checkpoint(checkpoint)
                return checkpoint
        except json.JSONDecodeError as e:
            raise CheckpointError(
                f"Checkpoint file is corrupted or contains invalid JSON: {str(e)}. "
                f"You can delete the checkpoint file to start fresh: {checkpoint_path}",
                checkpoint_path=checkpoint_path,
                operation="load"
            )
        except Exception as e:
            self.logger.warning(f"Failed to load checkpoint: {e}. Starting fresh.")
            return {
                'processed_foundations': [],
                'failed': [],
                'total_processed': 0
            }

    def save_checkpoint(self, checkpoint: Dict):
        """
        Save checkpoint data to file

        Args:
            checkpoint: Checkpoint data dictionary

        Raises:
            CheckpointError: If checkpoint cannot be saved
        """
        try:
            checkpoint['last_updated'] = format_iso_timestamp()
            with open(self.config.RESEARCH_CHECKPOINT_FILE, 'w', encoding='utf-8') as f:
                json.dump(checkpoint, f, indent=2)
            self.logger.debug("Checkpoint saved")
        except Exception as e:
            raise CheckpointError(
                f"Failed to save checkpoint: {str(e)}. "
                f"Progress may not be saved. Check file permissions for: {self.config.RESEARCH_CHECKPOINT_FILE}",
                checkpoint_path=self.config.RESEARCH_CHECKPOINT_FILE,
                operation="save"
            )

    def read_input_csv(self, csv_path: str) -> list:
        """
        Read foundations from CSV file

        Args:
            csv_path: Path to input CSV file

        Returns:
            list: List of foundation dictionaries

        Raises:
            FileOperationError: If CSV file doesn't exist or can't be read
            CSVValidationError: If CSV is missing required columns or has invalid structure
        """
        if not os.path.exists(csv_path):
            raise FileOperationError(
                f"Input CSV file not found. "
                f"Please ensure the file exists at the specified path. "
                f"Expected location: {csv_path}",
                file_path=csv_path,
                operation="read"
            )

        def read_with_encoding(encoding: str) -> list:
            foundations_local = []
            with open(csv_path, 'r', encoding=encoding, newline='') as f:
                reader = csv.DictReader(f)

                # Validate CSV has required column
                if 'foundation_name' not in reader.fieldnames:
                    raise CSVValidationError(
                        f"CSV file is missing the required 'foundation_name' column. "
                        f"Found columns: {', '.join(reader.fieldnames or [])}. "
                        f"Please add a 'foundation_name' column to your CSV file.",
                        missing_columns=['foundation_name'],
                        found_columns=list(reader.fieldnames or []),
                        csv_path=csv_path
                    )

                for row_num, row in enumerate(reader, start=2):  # Start at 2 (header is row 1)
                    foundation_name = row.get('foundation_name', '').strip()

                    if not foundation_name:
                        self.logger.warning(f"Skipping row {row_num}: empty foundation name")
                        continue

                    foundations_local.append({
                        'name': foundation_name,
                        'aliases': row.get('aliases', '').strip(),
                        'website': row.get('website', '').strip(),
                        'notes': row.get('notes', '').strip()
                    })

            return foundations_local

        try:
            try:
                foundations = read_with_encoding('utf-8-sig')
                encoding_used = 'utf-8-sig'
            except UnicodeDecodeError:
                foundations = read_with_encoding('cp1252')
                encoding_used = 'cp1252'

            self.logger.debug(f"Read CSV using encoding: {encoding_used}")
            self.logger.info(f"Loaded {len(foundations)} foundations from {csv_path}")
            return foundations

        except (FileOperationError, CSVValidationError):
            raise
        except UnicodeDecodeError as e:
            raise FileOperationError(
                f"Failed to read CSV file due to encoding issues: {str(e)}. "
                f"Please ensure the file is saved with UTF-8 or Windows-1252 encoding.",
                file_path=csv_path,
                operation="read"
            )
        except Exception as e:
            raise FileOperationError(
                f"Failed to read CSV file: {str(e)}. "
                f"Please check the file format and permissions.",
                file_path=csv_path,
                operation="read"
            )

    def save_result(self, foundation_name: str, content: str) -> str:
        """
        Save research result to markdown file

        Args:
            foundation_name: Name of the foundation
            content: Research content to save

        Returns:
            str: Path to saved file
        """
        # Create sanitized filename with timestamp
        sanitized_name = sanitize_filename(foundation_name)
        timestamp = format_timestamp()
        filename = f"{sanitized_name}_{timestamp}.md"
        filepath = os.path.join(self.config.RESEARCH_OUTPUT_DIR, filename)

        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(content)

            self.logger.info(f"Saved results to: {filename}")
            return filepath

        except Exception as e:
            raise FileOperationError(
                f"Failed to save research result for '{foundation_name}': {str(e)}. "
                f"Check disk space and write permissions for: {self.config.RESEARCH_OUTPUT_DIR}",
                file_path=filepath,
                operation="write"
            )

    def append_to_master_file(self, foundation_name: str, content: str, filepath: str):
        """
        Append research result to master cumulative output file

        Args:
            foundation_name: Name of the foundation
            content: Research content
            filepath: Path to individual result file
        """
        master_file = os.path.join(self.config.RESEARCH_OUTPUT_DIR, 'master_results.md')

        try:
            # Check if master file exists
            file_exists = os.path.exists(master_file)

            with open(master_file, 'a', encoding='utf-8') as f:
                # Add header if this is a new file
                if not file_exists:
                    f.write("# AHEAD Foundation Research - Master Results\n")
                    f.write(f"Generated: {format_iso_timestamp()}\n")
                    f.write(f"Auto-updated after each foundation is processed\n\n")
                    f.write("---\n\n")
                    self.logger.debug(f"Created new master results file: {master_file}")

                # Add separator and foundation header
                f.write(f"\n{'=' * 80}\n")
                f.write(f"## {foundation_name}\n")
                f.write(f"Processed: {format_iso_timestamp()}\n")
                f.write(f"Individual file: {os.path.basename(filepath)}\n")
                f.write(f"{'=' * 80}\n\n")

                # Add the research content
                f.write(content)
                f.write(f"\n\n---\n\n")

            self.logger.debug(f"Appended {foundation_name} to master results file")

        except Exception as e:
            self.logger.warning(f"Failed to append to master file: {e}")
            # Don't raise - this is a non-critical feature

    def process_foundation(self, foundation: Dict) -> Dict:
        """
        Process a single foundation

        Args:
            foundation: Foundation data dictionary

        Returns:
            dict: Result with 'success', 'content', and optional 'error'
        """
        foundation_name = foundation['name']
        aliases = foundation.get('aliases', '')
        website = foundation.get('website', '')

        self.logger.info(f"Starting research for: {foundation_name}")
        if aliases:
            self.logger.debug(f"  Aliases: {aliases}")
        if website:
            self.logger.debug(f"  Website: {website}")

        try:
            # Prepare prompt
            self.logger.debug(f"Preparing research prompt for {foundation_name}")
            prompt = self.prompt_manager.prepare_prompt(foundation_name, aliases, website)
            self.logger.debug(f"  Prompt length: {len(prompt)} characters")

            # Call API
            self.logger.info(f"Calling Perplexity API for {foundation_name}...")
            messages = [
                {
                    'role': 'user',
                    'content': prompt
                }
            ]

            start_time = time.time()
            content = self.api_client.chat_completion(messages)
            elapsed = time.time() - start_time

            self.logger.info(f"✓ API call completed in {elapsed:.1f}s")
            self.logger.debug(f"  Response length: {len(content)} characters")

            # Save result
            self.logger.debug(f"Saving results for {foundation_name}")
            filepath = self.save_result(foundation_name, content)
            self.logger.debug(f"  Saved to: {filepath}")

            # Append to master cumulative file
            self.logger.debug(f"Appending to master results file...")
            self.append_to_master_file(foundation_name, content, filepath)

            return {
                'success': True,
                'content': content,
                'filepath': filepath,
                'elapsed': elapsed
            }

        except Exception as e:
            error_msg = str(e)
            self.logger.error(f"✗ Failed to process {foundation_name}")
            self.logger.error(f"  Error: {error_msg}")
            self.logger.debug(f"  Exception type: {type(e).__name__}", exc_info=True)

            return {
                'success': False,
                'error': error_msg
            }

    def process_all(self, input_csv: str):
        """
        Process all foundations from input CSV

        Args:
            input_csv: Path to input CSV file
        """
        self.logger.info("=" * 60)
        self.logger.info("AHEAD Foundation Research - Processing Started")
        self.logger.info("=" * 60)

        # Load checkpoint
        self.logger.debug("Loading checkpoint file...")
        checkpoint = self.load_checkpoint()
        processed_set = set(checkpoint.get('processed_foundations', []))
        self.logger.debug(f"  Found {len(processed_set)} previously processed foundations")

        # Read input CSV
        self.logger.info(f"Reading input file: {input_csv}")
        foundations = self.read_input_csv(input_csv)
        total_count = len(foundations)

        remaining_count = total_count - len(processed_set)
        self.logger.info(f"Total foundations in CSV: {total_count}")
        if len(processed_set) > 0:
            self.logger.info(f"Already processed: {len(processed_set)}")
            self.logger.info(f"Remaining to process: {remaining_count}")

        # Process each foundation
        successful_count = 0
        failed_count = 0
        skipped_count = 0

        for idx, foundation in enumerate(foundations, start=1):
            foundation_name = foundation['name']

            # Skip if already processed
            if foundation_name in processed_set:
                self.logger.info(f"[{idx}/{total_count}] ⊘ Skipping (already processed): {foundation_name}")
                skipped_count += 1
                continue

            self.logger.info("")
            self.logger.info(f"{'=' * 60}")
            self.logger.info(f"[{idx}/{total_count}] Processing: {foundation_name}")
            self.logger.info(f"{'=' * 60}")

            # Process foundation
            result = self.process_foundation(foundation)

            if result['success']:
                successful_count += 1

                # Update checkpoint
                self.logger.debug("Updating checkpoint...")
                checkpoint['processed_foundations'].append(foundation_name)
                checkpoint['total_processed'] = len(checkpoint['processed_foundations'])
                self.save_checkpoint(checkpoint)

                self.logger.info("")
                self.logger.info(f"✓ SUCCESS: {foundation_name}")
                self.logger.info(f"  Time taken: {result['elapsed']:.1f}s")
                self.logger.info(f"  Output file: {os.path.basename(result['filepath'])}")
                self.logger.info(f"  Progress: {successful_count + failed_count}/{remaining_count} foundations processed")
            else:
                failed_count += 1

                # Record failure in checkpoint
                self.logger.debug("Recording failure in checkpoint...")
                checkpoint['failed'].append({
                    'name': foundation_name,
                    'error': result['error'],
                    'timestamp': format_iso_timestamp()
                })
                self.save_checkpoint(checkpoint)

                self.logger.error("")
                self.logger.error(f"✗ FAILED: {foundation_name}")
                self.logger.error(f"  Error: {result['error']}")

            # Rate limiting delay (except for last foundation)
            remaining_to_process = total_count - idx
            if remaining_to_process > skipped_count:
                self.logger.debug(f"Rate limit delay: {self.config.RATE_LIMIT_DELAY}s")
                time.sleep(self.config.RATE_LIMIT_DELAY)

        # Summary
        self.logger.info("")
        self.logger.info("=" * 60)
        self.logger.info("PROCESSING COMPLETE")
        self.logger.info("=" * 60)
        self.logger.info("")
        self.logger.info("Summary:")
        self.logger.info(f"  Total foundations in CSV: {total_count}")
        self.logger.info(f"  Successfully processed: {successful_count}")
        self.logger.info(f"  Failed: {failed_count}")
        self.logger.info(f"  Skipped (already done): {skipped_count}")
        self.logger.info("")
        self.logger.info("Output:")
        self.logger.info(f"  Individual results: {self.config.RESEARCH_OUTPUT_DIR}")
        master_file = os.path.join(self.config.RESEARCH_OUTPUT_DIR, 'master_results.md')
        if os.path.exists(master_file):
            self.logger.info(f"  Master results file: {master_file}")
        self.logger.info(f"  Checkpoint file: {self.config.RESEARCH_CHECKPOINT_FILE}")
        self.logger.info(f"  Log file: {self.config.LOG_FILE}")

        if failed_count > 0:
            self.logger.warning("")
            self.logger.warning(f"⚠ Warning: {failed_count} foundation(s) failed")
            self.logger.warning(f"  Check {self.config.RESEARCH_CHECKPOINT_FILE} for details on failures")

        if successful_count > 0:
            self.logger.info("")
            self.logger.info(f"✓ Successfully researched {successful_count} foundation(s)")
