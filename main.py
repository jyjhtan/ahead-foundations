"""
AHEAD Foundation Research Application
Main entry point for researching foundations (Phase 1) and scoring dossiers (Phase 2).
"""
import sys
import argparse
import csv
import os

from config import Config
from src.utils import setup_logging
from src.api_client import PerplexityClient
from src.prompt_manager import PromptManager
from src.foundation_processor import FoundationProcessor
from src.openai_client import OpenAIClient
from src.scoring_processor import ScoringProcessor


def parse_arguments():
    """Parse command line arguments"""
    parser = argparse.ArgumentParser(
        description="AHEAD Foundation Research Application - research and score foundations"
    )

    parser.add_argument(
        "--input",
        default=Config.INPUT_CSV_PATH,
        help=f"Path to input CSV file (default: {Config.INPUT_CSV_PATH})",
    )

    parser.add_argument(
        "--phase",
        choices=["research", "score", "both"],
        default="research",
        help="Which phase to run (default: research)",
    )

    parser.add_argument(
        "--reset-checkpoint",
        action="store_true",
        help="Delete research checkpoint file and start fresh",
    )

    parser.add_argument(
        "--reset-master",
        action="store_true",
        help="Delete master results file and start fresh",
    )

    parser.add_argument(
        "--score-reset-checkpoint",
        action="store_true",
        help="Delete scoring checkpoint file and start fresh scoring",
    )

    parser.add_argument(
        "--dossier-dir",
        default=Config.OUTPUT_DIR,
        help=f"Directory containing dossier markdown files to score (default: {Config.OUTPUT_DIR})",
    )

    parser.add_argument(
        "--score-mode",
        choices=["dossier_only", "web_search", "lookup"],
        default="dossier_only",
        help="Scoring mode (default: dossier_only)",
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate configuration and inputs without making API calls",
    )

    # Model and search options (Phase 1 + lookup mode)
    parser.add_argument(
        "--model",
        choices=["sonar", "sonar-pro"],
        help=f"Perplexity model to use for research phase (default: {Config.PERPLEXITY_MODEL})",
    )

    parser.add_argument(
        "--recency",
        choices=["day", "week", "month", "year"],
        help="Search recency filter (default: no filter)",
    )

    parser.add_argument(
        "--context-size",
        choices=["low", "medium", "high"],
        help=f"Search context size (default: {Config.SEARCH_CONTEXT_SIZE})",
    )

    parser.add_argument(
        "--related-questions",
        action="store_true",
        help="Include related questions in results",
    )

    parser.add_argument(
        "--images",
        action="store_true",
        help="Include images in results",
    )

    # Phase 2 scoring options
    parser.add_argument(
        "--openai-model",
        help=f"OpenAI model to use for scoring phase (default: {Config.OPENAI_MODEL})",
    )

    return parser.parse_args()


def read_website_map(csv_path: str) -> dict:
    if not os.path.exists(csv_path):
        return {}

    def load_with_encoding(encoding: str) -> dict:
        mapping = {}
        with open(csv_path, "r", encoding=encoding, newline="", errors="replace") as f:
            reader = csv.DictReader(f)
            for row in reader:
                name = (row.get("foundation_name") or "").strip()
                website = (row.get("website") or "").strip()
                if name and website:
                    mapping[name] = website
        return mapping

    try:
        return load_with_encoding("utf-8-sig")
    except UnicodeDecodeError:
        return load_with_encoding("cp1252")


def main():
    """Main application entry point"""
    args = parse_arguments()
    logger = setup_logging(Config.LOG_FILE)

    try:
        logger.info("AHEAD Foundation Research Application")
        logger.info("=" * 60)

        logger.info("Validating configuration...")
        Config.validate()
        if args.phase in ("score", "both"):
            Config.validate_openai()
        logger.info("OK Configuration valid")

        if args.phase in ("research", "both") and not os.path.exists(args.input):
            logger.error(f"Input file not found: {args.input}")
            logger.info("Please create the input CSV file or specify a different path with --input")
            sys.exit(1)

        if args.reset_checkpoint:
            deleted_any = False
            if os.path.exists(Config.RESEARCH_CHECKPOINT_FILE):
                os.remove(Config.RESEARCH_CHECKPOINT_FILE)
                deleted_any = True
            if os.path.exists(Config.LEGACY_RESEARCH_CHECKPOINT_FILE):
                os.remove(Config.LEGACY_RESEARCH_CHECKPOINT_FILE)
                deleted_any = True
                logger.info("OK Research checkpoint file deleted")
            if not deleted_any:
                logger.info("No research checkpoint file to delete")

        if args.score_reset_checkpoint:
            if os.path.exists(Config.SCORING_CHECKPOINT_FILE):
                os.remove(Config.SCORING_CHECKPOINT_FILE)
                logger.info("OK Scoring checkpoint file deleted")
            else:
                logger.info("No scoring checkpoint file to delete")

        if args.reset_master:
            master_file = os.path.join(Config.OUTPUT_DIR, "master_results.md")
            if os.path.exists(master_file):
                os.remove(master_file)
                logger.info("OK Master results file deleted")
            else:
                logger.info("No master results file to delete")

        logger.info("Initializing components...")

        model = args.model if args.model else Config.PERPLEXITY_MODEL
        recency = args.recency if args.recency else Config.SEARCH_RECENCY_FILTER
        context_size = args.context_size if args.context_size else Config.SEARCH_CONTEXT_SIZE
        related_questions = (
            args.related_questions if args.related_questions else Config.RETURN_RELATED_QUESTIONS
        )
        images = args.images if args.images else Config.RETURN_IMAGES

        perplexity_client = None
        if args.phase in ("research", "both"):
            perplexity_client = PerplexityClient(
                api_key=Config.PERPLEXITY_API_KEY,
                model=model,
                timeout=Config.REQUEST_TIMEOUT,
                max_retries=Config.MAX_RETRIES,
                search_recency_filter=recency,
                search_context_size=context_size,
                return_related_questions=related_questions,
                return_images=images,
            )
            logger.debug(f"Perplexity client initialized (model: {model})")

        research_processor = None
        if args.phase in ("research", "both"):
            research_prompt_manager = PromptManager(Config.PROMPT_TEMPLATE_PATH)
            research_prompt_manager.load_template()
            research_processor = FoundationProcessor(perplexity_client, research_prompt_manager, Config)

        scoring_processor = None
        if args.phase in ("score", "both"):
            scoring_prompt_manager = PromptManager(
                Config.SCORING_PROMPT_TEMPLATE_PATH,
                required_placeholders=[
                    "FOUNDATION_NAME",
                    "SCORING_MODE",
                    "EVIDENCE_RULES_BLOCK",
                    "DOSSIER_MARKDOWN",
                ],
            )
            scoring_prompt_manager.load_template()

            openai_model = args.openai_model if args.openai_model else Config.OPENAI_MODEL
            openai_client = OpenAIClient(
                api_key=Config.OPENAI_API_KEY,
                model=openai_model,
                base_url=Config.OPENAI_BASE_URL,
                timeout=Config.REQUEST_TIMEOUT,
                max_retries=Config.MAX_RETRIES,
            )
            logger.debug(f"OpenAI client initialized (model: {openai_model})")
            scoring_processor = ScoringProcessor(
                openai_client=openai_client,
                prompt_manager=scoring_prompt_manager,
                config=Config,
                perplexity_client=perplexity_client,
            )

        if args.dry_run:
            logger.info("\n--- DRY RUN MODE ---")
            logger.info("No API calls will be made in dry run mode")

            if args.phase in ("research", "both"):
                foundations = research_processor.read_input_csv(args.input)
                logger.info(f"CSV valid: {len(foundations)} foundations found")

            if args.phase in ("score", "both"):
                if not os.path.isdir(args.dossier_dir):
                    raise FileNotFoundError(f"Dossier directory not found: {args.dossier_dir}")
                dossiers = scoring_processor.list_latest_dossiers(args.dossier_dir)
                logger.info(f"Found {len(dossiers)} dossier(s) to score in {args.dossier_dir}")
                logger.info(f"Scoring mode: {args.score_mode}")

            logger.info("\nReady to run. Execute without --dry-run to start.")
            sys.exit(0)

        if args.phase in ("research", "both"):
            logger.info("")
            logger.info("=" * 60)
            logger.info("STARTING FOUNDATION RESEARCH")
            logger.info("=" * 60)
            logger.info(f"Input file: {args.input}")
            logger.info(f"Model: {model}")
            logger.info(f"Context size: {context_size}")
            if recency:
                logger.info(f"Recency filter: {recency}")
            logger.info(f"Output directory: {Config.RESEARCH_OUTPUT_DIR}")
            logger.info("")
            research_processor.process_all(args.input)

        if args.phase in ("score", "both"):
            logger.info("")
            logger.info("=" * 60)
            logger.info("STARTING FOUNDATION SCORING")
            logger.info("=" * 60)
            logger.info(f"Dossier directory: {args.dossier_dir}")
            logger.info(f"Scoring mode: {args.score_mode}")
            logger.info(f"OpenAI model: {openai_model}")
            logger.info(f"Output directory: {Config.SCORING_OUTPUT_DIR}")
            logger.info("")

            website_by_name = read_website_map(args.input)
            scoring_processor.score_all(
                dossier_dir=args.dossier_dir,
                scoring_mode=args.score_mode,
                website_by_name=website_by_name,
            )

        logger.info("\nOK All processing complete!")
        if args.phase in ("research", "both"):
            logger.info(f"Research results: {Config.RESEARCH_OUTPUT_DIR}")
            logger.info(f"Master results: {os.path.join(Config.RESEARCH_OUTPUT_DIR, 'master_results.md')}")
        if args.phase in ("score", "both"):
            logger.info(f"Scoring results: {Config.SCORING_OUTPUT_DIR}")
            logger.info(f"Master scorecards: {os.path.join(Config.SCORING_OUTPUT_DIR, 'master_scorecards.md')}")
            logger.info(f"Scores CSV: {Config.SCORING_SCORES_CSV}")
            logger.info(f"Scores Markdown: {Config.SCORING_SCORES_MD}")
        logger.info(f"Logs: {Config.LOG_FILE}")

        sys.exit(0)

    except KeyboardInterrupt:
        logger.warning("\n\nProcessing interrupted by user")
        logger.info("Progress has been saved. Run again to resume from checkpoint.")
        sys.exit(130)

    except Exception as e:
        logger.error(f"\n\nFatal error: {str(e)}")
        logger.debug("Exception details:", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
