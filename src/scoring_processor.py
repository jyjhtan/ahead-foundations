"""
Foundation scoring logic for AHEAD Foundation Research Application (Phase 2)
"""
import csv
import json
import logging
import os
import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

from src.openai_client import extract_json_object
from src.utils import ensure_directories_exist, format_iso_timestamp, format_timestamp, sanitize_filename
from src.exceptions import (
    FileOperationError,
    CheckpointError,
    DossierNotFoundError,
    ScoringError
)


TIMESTAMP_RE = re.compile(r"_(\d{8}_\d{6})\.md$", re.IGNORECASE)

CRITERIA_KEYS = [
    "alignment_ahead_themes",
    "funds_knowledge_products",
    "asia_relevance",
    "reachability",
    "deal_practicality",
]


@dataclass
class ScoreSummary:
    foundation_name: str
    dossier_path: str
    scores: Dict[str, Optional[int]]
    total: Optional[int]
    band: str
    unknown_count: int


class ScoringProcessor:
    """Scores completed dossiers against the prioritisation rubric."""

    def __init__(self, openai_client, prompt_manager, config, perplexity_client=None):
        self.openai_client = openai_client
        self.prompt_manager = prompt_manager
        self.config = config
        self.logger = logging.getLogger("ahead_foundations")

        ensure_directories_exist(
            [
                getattr(config, "SCORING_OUTPUT_DIR", os.path.join(config.OUTPUT_DIR, "prioritization")),
                os.path.dirname(getattr(config, "SCORING_CHECKPOINT_FILE", "logs/scoring_checkpoint.json")),
            ]
        )

    def load_checkpoint(self) -> Dict:
        path = self.config.SCORING_CHECKPOINT_FILE
        if not os.path.exists(path):
            return {"processed_dossiers": [], "failed": [], "total_processed": 0}
        try:
            with open(path, "r", encoding="utf-8") as f:
                checkpoint = json.load(f)
            self.logger.info(
                f"Loaded scoring checkpoint: {checkpoint.get('total_processed', 0)} dossiers already scored"
            )
            return checkpoint
        except json.JSONDecodeError as e:
            raise CheckpointError(
                f"Scoring checkpoint file is corrupted or contains invalid JSON: {str(e)}. "
                f"You can delete the checkpoint file to start fresh: {path}",
                checkpoint_path=path,
                operation="load"
            )
        except Exception as e:
            self.logger.warning(f"Failed to load scoring checkpoint: {e}. Starting fresh.")
            return {"processed_dossiers": [], "failed": [], "total_processed": 0}

    def save_checkpoint(self, checkpoint: Dict):
        try:
            checkpoint["last_updated"] = format_iso_timestamp()
            with open(self.config.SCORING_CHECKPOINT_FILE, "w", encoding="utf-8") as f:
                json.dump(checkpoint, f, indent=2)
        except Exception as e:
            raise CheckpointError(
                f"Failed to save scoring checkpoint: {str(e)}. "
                f"Progress may not be saved. Check file permissions for: {self.config.SCORING_CHECKPOINT_FILE}",
                checkpoint_path=self.config.SCORING_CHECKPOINT_FILE,
                operation="save"
            )

    def list_latest_dossiers(self, dossier_dir: str) -> List[str]:
        if not os.path.isdir(dossier_dir):
            raise DossierNotFoundError(
                f"Dossier directory not found. "
                f"Please ensure the directory exists and contains dossier markdown files. "
                f"Expected location: {dossier_dir}",
                dossier_dir=dossier_dir
            )

        candidates: List[Tuple[str, str]] = []
        for name in os.listdir(dossier_dir):
            if not name.lower().endswith(".md"):
                continue
            if name.lower() in ("master_results.md",):
                continue
            if name.lower().startswith("all_foundations_"):
                continue
            path = os.path.join(dossier_dir, name)
            if not os.path.isfile(path):
                continue

            base_key = TIMESTAMP_RE.sub(".md", name)
            candidates.append((base_key, path))

        latest_by_key: Dict[str, str] = {}
        latest_mtime: Dict[str, float] = {}
        for key, path in candidates:
            mtime = os.path.getmtime(path)
            if key not in latest_by_key or mtime > latest_mtime[key]:
                latest_by_key[key] = path
                latest_mtime[key] = mtime

        return sorted(latest_by_key.values())

    def _read_text(self, path: str) -> str:
        # Dossiers may contain mixed encodings; avoid crashing scoring.
        try:
            with open(path, "r", encoding="utf-8") as f:
                return f.read()
        except UnicodeDecodeError:
            with open(path, "r", encoding="cp1252", errors="replace") as f:
                return f.read()

    def _compute_band(self, total: int) -> str:
        if 22 <= total <= 25:
            return "A"
        if 18 <= total <= 21:
            return "B"
        if 14 <= total <= 17:
            return "C"
        return "D"

    def _parse_score(self, score_value: Any) -> Optional[int]:
        if score_value is None:
            return None
        if isinstance(score_value, str):
            normalized = score_value.strip().lower()
            if normalized in ("unknown", "not found", "n/a", "na", ""):
                return None
            if normalized.isdigit():
                return int(normalized)
        if isinstance(score_value, (int, float)):
            return int(score_value)
        return None

    def _summarize_rationale(self, criteria: Dict, key: str, max_chars: int = 600) -> str:
        section = criteria.get(key, {}) if isinstance(criteria, dict) else {}
        bullets = section.get("rationale_bullets") or []
        if not isinstance(bullets, list):
            return ""
        text = " | ".join(str(b).replace("\n", " ").strip() for b in bullets if str(b).strip())
        if len(text) > max_chars:
            return text[: max_chars - 1].rstrip() + "…"
        return text

    def _ensure_scores_csv_schema(self, fieldnames: List[str]):
        out_path = self.config.SCORING_SCORES_CSV
        if not os.path.exists(out_path):
            return

        try:
            with open(out_path, "r", encoding="utf-8") as f:
                first_line = f.readline().strip()
        except Exception:
            return

        existing_fields = [c.strip() for c in first_line.split(",") if c.strip()]
        if existing_fields == fieldnames:
            return

        try:
            rows = []
            with open(out_path, "r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    rows.append(row)

            with open(out_path, "w", encoding="utf-8", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                for row in rows:
                    upgraded = {k: row.get(k, "") for k in fieldnames}
                    writer.writerow(upgraded)
        except Exception:
            # If migration fails, leave file untouched; a fresh run can write to a new path if needed.
            return

    def _total_from_scores(self, scores: Dict[str, Optional[int]]) -> Optional[int]:
        if any(v is None for v in scores.values()):
            return None
        return int(sum(v for v in scores.values() if v is not None))

    def _write_scorecard_markdown(
        self,
        foundation_name: str,
        dossier_path: str,
        scoring_mode: str,
        criteria: Dict,
        scoring_references: Optional[List[Dict]] = None,
    ) -> str:
        out_dir = self.config.SCORING_SCORECARDS_DIR
        ensure_directories_exist([out_dir])
        filename = f"{sanitize_filename(foundation_name)}_{format_timestamp()}.md"
        path = os.path.join(out_dir, filename)

        scores = {
            "alignment_ahead_themes": self._parse_score(criteria.get("alignment_ahead_themes", {}).get("score")),
            "funds_knowledge_products": self._parse_score(criteria.get("funds_knowledge_products", {}).get("score")),
            "asia_relevance": self._parse_score(criteria.get("asia_relevance", {}).get("score")),
            "reachability": self._parse_score(criteria.get("reachability", {}).get("score")),
            "deal_practicality": self._parse_score(criteria.get("deal_practicality", {}).get("score")),
        }
        total = self._total_from_scores(scores)
        band = self._compute_band(total) if total is not None else "Unknown"

        def score_of(key: str) -> str:
            value = scores.get(key)
            return str(value) if value is not None else "Unknown"

        lines: List[str] = []
        lines.append(f"# Foundation Scorecard: {foundation_name}")
        lines.append("")
        lines.append(f"- Dossier: `{dossier_path}`")
        lines.append(f"- Scoring mode: `{scoring_mode}`")
        if total is None:
            lines.append(f"- Total score: **Unknown** (Priority **Unknown**)")
        else:
            lines.append(f"- Total score: **{total} / 25** (Priority **{band}**)")
        lines.append("")
        lines.append("| Criterion | Score (1–5) |")
        lines.append("|---|---:|")
        lines.append(f"| Alignment with AHEAD themes | {score_of('alignment_ahead_themes')} |")
        lines.append(f"| Funds knowledge products | {score_of('funds_knowledge_products')} |")
        lines.append(f"| Asia relevance | {score_of('asia_relevance')} |")
        lines.append(f"| Reachability | {score_of('reachability')} |")
        lines.append(f"| Deal practicality | {score_of('deal_practicality')} |")
        lines.append("")

        for key, title in [
            ("alignment_ahead_themes", "1) Alignment With AHEAD Themes"),
            ("funds_knowledge_products", "2) Evidence They Fund Knowledge Products"),
            ("asia_relevance", "3) Asia Relevance"),
            ("reachability", "4) Reachability (Clear Entry Point)"),
            ("deal_practicality", "5) Deal Practicality (Fellow Sponsorship Feasibility)"),
        ]:
            section = criteria.get(key, {})
            lines.append(f"## {title} — Score: {section.get('score', 'Not Found')}")
            lines.append("")
            for bullet in section.get("rationale_bullets", []) or []:
                lines.append(f"- {bullet}")
            for bullet in section.get("evidence_bullets", []) or []:
                lines.append(f"- {bullet}")
            unknowns = section.get("unknowns", []) or []
            if unknowns:
                lines.append("")
                lines.append("**Unknowns / Gaps**")
                for bullet in unknowns:
                    lines.append(f"- {bullet}")
            lines.append("")

        if scoring_references:
            lines.append("## Scoring References")
            lines.append("")
            for ref in scoring_references:
                tag = (ref.get("tag") or "").strip()
                ieee = (ref.get("ieee") or "").strip()
                url = (ref.get("url") or "").strip()
                if tag and ieee:
                    if url:
                        lines.append(f"- [{tag}] {ieee} ({url})")
                    else:
                        lines.append(f"- [{tag}] {ieee}")
            lines.append("")

        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines).strip() + "\n")

        return path

    def _append_scores_csv(self, summary: ScoreSummary, criteria: Dict):
        out_path = self.config.SCORING_SCORES_CSV
        ensure_directories_exist([os.path.dirname(out_path)])

        fieldnames = [
            "foundation_name",
            "dossier_path",
            "alignment_ahead_themes",
            "alignment_ahead_themes_rationale",
            "funds_knowledge_products",
            "funds_knowledge_products_rationale",
            "asia_relevance",
            "asia_relevance_rationale",
            "reachability",
            "reachability_rationale",
            "deal_practicality",
            "deal_practicality_rationale",
            "total",
            "priority_band",
            "unknown_count",
        ]
        self._ensure_scores_csv_schema(fieldnames)

        exists = os.path.exists(out_path)
        with open(out_path, "a", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(
                f,
                fieldnames=fieldnames,
            )
            if not exists:
                writer.writeheader()
            writer.writerow(
                {
                    "foundation_name": summary.foundation_name,
                    "dossier_path": summary.dossier_path,
                    "alignment_ahead_themes": "" if summary.scores.get("alignment_ahead_themes") is None else summary.scores.get("alignment_ahead_themes"),
                    "alignment_ahead_themes_rationale": self._summarize_rationale(criteria, "alignment_ahead_themes"),
                    "funds_knowledge_products": "" if summary.scores.get("funds_knowledge_products") is None else summary.scores.get("funds_knowledge_products"),
                    "funds_knowledge_products_rationale": self._summarize_rationale(criteria, "funds_knowledge_products"),
                    "asia_relevance": "" if summary.scores.get("asia_relevance") is None else summary.scores.get("asia_relevance"),
                    "asia_relevance_rationale": self._summarize_rationale(criteria, "asia_relevance"),
                    "reachability": "" if summary.scores.get("reachability") is None else summary.scores.get("reachability"),
                    "reachability_rationale": self._summarize_rationale(criteria, "reachability"),
                    "deal_practicality": "" if summary.scores.get("deal_practicality") is None else summary.scores.get("deal_practicality"),
                    "deal_practicality_rationale": self._summarize_rationale(criteria, "deal_practicality"),
                    "total": "" if summary.total is None else summary.total,
                    "priority_band": "" if summary.total is None else summary.band,
                    "unknown_count": summary.unknown_count,
                }
            )

    def _write_ranked_markdown(self):
        csv_path = self.config.SCORING_SCORES_CSV
        if not os.path.exists(csv_path):
            return

        rows = []
        with open(csv_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                rows.append(row)

        def as_int(row, key):
            try:
                return int(row.get(key, 0))
            except Exception:
                return 0

        rows.sort(
            key=lambda r: (
                -as_int(r, "total"),
                -as_int(r, "alignment_ahead_themes"),
                -as_int(r, "deal_practicality"),
                -as_int(r, "asia_relevance"),
                as_int(r, "unknown_count"),
            )
        )

        out_path = self.config.SCORING_SCORES_MD
        lines = []
        lines.append("# Foundation Prioritisation Scores")
        lines.append("")
        lines.append(f"Generated: {format_iso_timestamp()}")
        lines.append("")
        lines.append("| Rank | Foundation | Total | Band | Align | Knowledge | Asia | Reach | Deal | Unknowns |")
        lines.append("|---:|---|---:|:---:|---:|---:|---:|---:|---:|---:|")
        for idx, row in enumerate(rows, start=1):
            lines.append(
                "| "
                + " | ".join(
                    [
                        str(idx),
                        row.get("foundation_name", ""),
                        row.get("total", ""),
                        row.get("priority_band", ""),
                        row.get("alignment_ahead_themes", ""),
                        row.get("funds_knowledge_products", ""),
                        row.get("asia_relevance", ""),
                        row.get("reachability", ""),
                        row.get("deal_practicality", ""),
                        row.get("unknown_count", ""),
                    ]
                )
                + " |"
            )

        with open(out_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines).strip() + "\n")

    def _append_to_master_scorecards_file(
        self,
        foundation_name: str,
        scorecard_path: str,
        scores: Dict[str, Optional[int]],
        total: Optional[int],
        band: str,
        criteria: Dict
    ):
        """
        Append scorecard to master cumulative scorecards file

        Args:
            foundation_name: Name of the foundation
            scorecard_path: Path to individual scorecard file
            scores: Dictionary of criterion scores
            total: Total score
            band: Priority band
            criteria: Full criteria dictionary with rationales
        """
        master_file = os.path.join(self.config.SCORING_OUTPUT_DIR, 'master_scorecards.md')

        try:
            # Check if master file exists
            file_exists = os.path.exists(master_file)

            with open(master_file, 'a', encoding='utf-8') as f:
                # Add header if this is a new file
                if not file_exists:
                    f.write("# AHEAD Foundation Scoring - Master Scorecards\n")
                    f.write(f"Generated: {format_iso_timestamp()}\n")
                    f.write("Auto-updated after each foundation is scored\n\n")
                    f.write("---\n\n")
                    self.logger.debug(f"Created new master scorecards file: {master_file}")

                # Add separator and foundation header
                f.write(f"\n{'=' * 80}\n")
                f.write(f"## {foundation_name}\n")
                f.write(f"Scored: {format_iso_timestamp()}\n")
                f.write(f"Individual scorecard: {os.path.basename(scorecard_path)}\n")

                # Add score summary
                if total is None:
                    f.write(f"**Total Score:** Unknown (Priority **Unknown**)\n")
                else:
                    f.write(f"**Total Score:** {total} / 25 (Priority **{band}**)\n")
                f.write(f"{'=' * 80}\n\n")

                # Add score table
                def score_of(key: str) -> str:
                    value = scores.get(key)
                    return str(value) if value is not None else "Unknown"

                f.write("### Score Summary\n\n")
                f.write("| Criterion | Score (1–5) |\n")
                f.write("|---|---:|\n")
                f.write(f"| Alignment with AHEAD themes | {score_of('alignment_ahead_themes')} |\n")
                f.write(f"| Funds knowledge products | {score_of('funds_knowledge_products')} |\n")
                f.write(f"| Asia relevance | {score_of('asia_relevance')} |\n")
                f.write(f"| Reachability | {score_of('reachability')} |\n")
                f.write(f"| Deal practicality | {score_of('deal_practicality')} |\n")
                f.write("\n")

                # Add detailed rationales
                for key, title in [
                    ("alignment_ahead_themes", "1) Alignment With AHEAD Themes"),
                    ("funds_knowledge_products", "2) Evidence They Fund Knowledge Products"),
                    ("asia_relevance", "3) Asia Relevance"),
                    ("reachability", "4) Reachability (Clear Entry Point)"),
                    ("deal_practicality", "5) Deal Practicality (Fellow Sponsorship Feasibility)"),
                ]:
                    section = criteria.get(key, {})
                    f.write(f"### {title} — Score: {section.get('score', 'Not Found')}\n\n")

                    for bullet in section.get("rationale_bullets", []) or []:
                        f.write(f"- {bullet}\n")
                    for bullet in section.get("evidence_bullets", []) or []:
                        f.write(f"- {bullet}\n")

                    unknowns = section.get("unknowns", []) or []
                    if unknowns:
                        f.write("\n**Unknowns / Gaps**\n")
                        for bullet in unknowns:
                            f.write(f"- {bullet}\n")
                    f.write("\n")

                f.write("---\n\n")

            self.logger.debug(f"Appended {foundation_name} to master scorecards file")

        except Exception as e:
            self.logger.warning(f"Failed to append to master scorecards file: {e}")
            # Don't raise - this is a non-critical feature

    def score_all(self, dossier_dir: str, scoring_mode: str = "dossier_only", website_by_name: Optional[Dict[str, str]] = None):
        checkpoint = self.load_checkpoint()
        processed = set(checkpoint.get("processed_dossiers", []))

        dossiers = self.list_latest_dossiers(dossier_dir)
        self.logger.info(f"Found {len(dossiers)} dossier(s) to consider in: {dossier_dir}")

        for idx, dossier_path in enumerate(dossiers, start=1):
            dossier_name = os.path.basename(dossier_path)
            if dossier_name in processed:
                self.logger.info(f"[{idx}/{len(dossiers)}] ⊘ Skipping (already scored): {dossier_name}")
                continue

            self.logger.info(f"[{idx}/{len(dossiers)}] Scoring dossier: {dossier_name}")
            dossier_text = self._read_text(dossier_path)

            # Best-effort foundation name from file (can be overridden by model output)
            inferred_name = dossier_name.rsplit("_", 2)[0].replace("_", " ").strip()
            foundation_name = inferred_name
            website_hint = ""
            if website_by_name:
                website_hint = website_by_name.get(foundation_name, "") or ""

            scoring_mode_normalized = scoring_mode
            if scoring_mode_normalized == "lookup":
                scoring_mode_normalized = "web_search"

            if scoring_mode_normalized == "dossier_only":
                evidence_rules_block = (
                    "- You MUST base scores ONLY on evidence in the dossier text below.\n"
                    "- You MUST cite evidence using the dossier's existing inline citations like [1], [2], etc.\n"
                    "- If the dossier does not contain clear evidence for a criterion, set the score to \"Unknown\" and say what is missing.\n"
                    "- You MUST NOT use web search or external sources.\n"
                )
            elif scoring_mode_normalized == "web_search":
                site_hint = f" Official website hint: {website_hint}" if website_hint else ""
                evidence_rules_block = (
                    "- You MUST score using evidence from the dossier AND web search.\n"
                    "- Prefer the foundation's official website and publications first." + site_hint + "\n"
                    "- Cite dossier evidence with [1], [2], etc.\n"
                    "- Cite web search evidence with [S1], [S2], etc, and include each [S#] in scoring_references.\n"
                    "- If evidence is still unclear, set the score to \"Unknown\" and say what is missing.\n"
                )
            else:
                raise ValueError(f"Unknown scoring mode: {scoring_mode}")

            prompt = self.prompt_manager.render(
                {
                    "FOUNDATION_NAME": foundation_name,
                    "SCORING_MODE": scoring_mode_normalized,
                    "EVIDENCE_RULES_BLOCK": evidence_rules_block,
                    "DOSSIER_MARKDOWN": dossier_text,
                }
            )

            try:
                tools = None
                if scoring_mode_normalized == "web_search":
                    tools = [{"type": self.config.OPENAI_WEB_SEARCH_TOOL}]
                output_text = self.openai_client.responses(prompt, temperature=0.0, tools=tools)
                parsed = extract_json_object(output_text)

                model_name = parsed.get("foundation_name") or foundation_name
                criteria = parsed.get("criteria") or {}
                scoring_references = parsed.get("scoring_references") or []

                scores = {
                    "alignment_ahead_themes": self._parse_score(criteria.get("alignment_ahead_themes", {}).get("score")),
                    "funds_knowledge_products": self._parse_score(criteria.get("funds_knowledge_products", {}).get("score")),
                    "asia_relevance": self._parse_score(criteria.get("asia_relevance", {}).get("score")),
                    "reachability": self._parse_score(criteria.get("reachability", {}).get("score")),
                    "deal_practicality": self._parse_score(criteria.get("deal_practicality", {}).get("score")),
                }
                unknown_count = sum(1 for v in scores.values() if v is None)
                total = self._total_from_scores(scores)
                band = self._compute_band(total) if total is not None else "Unknown"

                scorecard_path = self._write_scorecard_markdown(
                    model_name, dossier_path, scoring_mode_normalized, criteria, scoring_references
                )
                self.logger.info(f"✓ Scorecard saved: {scorecard_path}")

                self._append_scores_csv(
                    ScoreSummary(
                        foundation_name=model_name,
                        dossier_path=dossier_path,
                        scores=scores,
                        total=total,
                        band=band,
                        unknown_count=unknown_count,
                    ),
                    criteria,
                )
                self._write_ranked_markdown()

                # Append to master scorecards file
                self._append_to_master_scorecards_file(
                    foundation_name=model_name,
                    scorecard_path=scorecard_path,
                    scores=scores,
                    total=total,
                    band=band,
                    criteria=criteria
                )

                checkpoint["processed_dossiers"].append(dossier_name)
                checkpoint["total_processed"] = len(checkpoint["processed_dossiers"])
                self.save_checkpoint(checkpoint)

            except Exception as e:
                self.logger.error(f"✗ Failed scoring for {dossier_name}: {e}")
                checkpoint.setdefault("failed", []).append(
                    {"dossier": dossier_name, "error": str(e), "timestamp": format_iso_timestamp()}
                )
                self.save_checkpoint(checkpoint)
