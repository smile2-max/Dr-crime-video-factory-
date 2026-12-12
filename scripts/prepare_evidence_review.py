import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

LONG_DIR = Path("output/long-form")


def safe_name(value):
    name = re.sub(r"[^A-Za-z0-9_-]+", "_", value)
    return name.strip("_") or "dr_crime_case"


def load_source_data(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise RuntimeError(
            f"Could not read valid source JSON: {error}"
        ) from error

    if not isinstance(data, dict):
        raise RuntimeError("Source JSON must be an object.")

    if not isinstance(data.get("sources"), list):
        raise RuntimeError("Source JSON must contain a sources list.")

    return data


def build_review(data, input_path):
    case = str(data.get("case") or input_path.stem)
    sources = data.get("sources") or []
    generated = datetime.now(timezone.utc).isoformat()

    lines = [
        "# DR CRIME — SOURCE EVIDENCE REVIEW",
        "",
        f"- Case: {case}",
        f"- Location: {data.get('location') or 'Not supplied'}",
        f"- Year: {data.get('year') or 'Not supplied'}",
        f"- Generated: {generated}",
        "",
        "## IMPORTANT INSTRUCTIONS",
        "",
        "This worksheet imports research leads. It does NOT verify facts.",
        "A search excerpt or retrieved webpage is not proof by itself.",
        "Open and inspect the original source before recording a claim.",
        "Do not mark a claim confirmed merely because a source states it.",
        "Record exact passages, attribution and contradictions.",
        "Seek independent corroboration for important claims.",
        "Leave approval set to false until your review is complete.",
        "",
        "## HUMAN REVIEW FIELDS",
        "",
        "For each source, complete the matching fields in the JSON review file.",
        "source_inspected must be true only after opening and reading the original source.",
        "reviewer_decision must be exactly approved or rejected.",
        "approved_for_script must be true only when reviewer_decision is approved.",
        "Use evidence_status: confirmed, allegation, disputed, or unverified.",
        "Allegations and disputed claims require a clear qualification.",
        "Unverified claims cannot enter scripts, even if approval is attempted.",
        "",
        "## SOURCE-BY-SOURCE REVIEW",
        "",
    ]

    review_records = []

    for number, source in enumerate(sources, 1):
        if not isinstance(source, dict):
            continue

        title = str(source.get("title") or "Untitled source")
        url = str(source.get("url") or "URL NOT PROVIDED")
        status = str(source.get("retrieval_status") or "UNKNOWN")
        excerpt = str(
            source.get("search_excerpt") or "No search excerpt supplied."
        )
        content = str(source.get("retrieved_content") or "")

        lines.extend([
            f"### Source {number}: {title}",
            "",
            f"- Original URL: {url}",
            f"- Published date: {source.get('published_date') or 'Not supplied'}",
            f"- Retrieval status: {status}",
            f"- Relevance score (not a credibility rating): {source.get('score')}",
            "",
            "**Search excerpt — research lead only:**",
            "",
            excerpt,
            "",
            "**Retrieved page content:**",
            "",
            content if content else "No page content retrieved. Open the original URL.",
            "",
            "**HUMAN REVIEW — COMPLETE MANUALLY:**",
            "",
            "- Exact claim supported by this source:",
            "- Exact supporting passage:",
            "- Who made the statement / origin:",
            "- Evidence status (confirmed/allegation/disputed/unverified):",
            "- Was the original source inspected? (yes/no):",
            "- Independent corroborating source:",
            "- Contradictory evidence or limitations:",
            "- Qualification required for allegation/disputed claim:",
            "- Reviewer notes:",
            "- Reviewer decision (approved/rejected):",
            "- Approved for script (true/false):",
            "",
            "JSON fields for this source are in the matching source record.",
            "All approval fields start blank/false and require manual completion.",
            "",
            "---",
            "",
        ])

        review_records.append({
            "source_number": number,
            "title": title,
            "url": url,
            "published_date": source.get("published_date"),
            "retrieval_status": status,
            "search_excerpt": excerpt,
            "retrieved_content": content,
            "human_review": {
                "claim": "",
                "exact_passage": "",
                "speaker_or_origin": "",
                "evidence_status": "unreviewed",
                "source_inspected": False,
                "independent_corroboration": "",
                "contradictions_or_limitations": "",
                "qualification": "",
                "reviewer_notes": "",
                "reviewer_decision": "",
                "approved_for_script": False
            }
        })

    if not review_records:
        lines.append("No sources were available for review.")

    lines.extend([
        "## APPROVAL RULE",
        "",
        "No claim is approved automatically.",
        "Only claims matched to exact passages and explicitly approved",
        "by a human reviewer may enter the script-writing stage.",
        "The original source must be inspected.",
        "Allegations must retain attribution and a clear qualification.",
        "Disputed claims must be identified as disputed and qualified.",
        "Unverified claims are excluded from scripts.",
        "A rejected, incomplete or invalid record is not eligible.",
        "",
    ])

    review_json = {
        "schema_version": 2,
        "case": case,
        "location": data.get("location", ""),
        "year": data.get("year", ""),
        "generated_at": generated,
        "warning": (
            "No claim is verified or approved automatically. "
            "Human inspection of original sources is mandatory."
        ),
        "sources": review_records
    }

    return "\n".join(lines) + "\n", review_json


def main():
    parser = argparse.ArgumentParser(
        description="Prepare a Dr Crime human evidence-review package."
    )

    parser.add_argument(
        "--case",
        required=True,
        help="Case title used by the research workflow."
    )

    args = parser.parse_args()

    filename = safe_name(args.case)
    input_path = LONG_DIR / f"{filename}_sources.json"

    if not input_path.is_file():
        print(f"ERROR: Source file not found: {input_path}")
        print("Run the research workflow and download its artifact first.")
        sys.exit(1)

    data = load_source_data(input_path)

    markdown, review_json = build_review(data, input_path)

    markdown_path = LONG_DIR / f"{filename}_evidence_review.md"
    json_path = LONG_DIR / f"{filename}_evidence_review.json"

    markdown_path.write_text(markdown, encoding="utf-8")

    json_path.write_text(
        json.dumps(review_json, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    print("\n===== EVIDENCE REVIEW PACKAGE READY =====")
    print(f"Case: {args.case}")
    print(f"Sources imported: {len(review_json['sources'])}")
    print(f"Markdown worksheet: {markdown_path}")
    print(f"Structured review: {json_path}")
    print("All claims remain unapproved until human review.")
    print("No claims were automatically verified or approved.")


if __name__ == "__main__":
    try:
        main()
    except RuntimeError as error:
        print(f"\nERROR: {error}")
        sys.exit(1)
