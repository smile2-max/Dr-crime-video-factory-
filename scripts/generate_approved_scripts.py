import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

LONG_DIR = Path("output/long-form")
SHORTS_DIR = Path("output/shorts")

STATUSES = {
    "confirmed",
    "allegation",
    "disputed",
    "unverified"
}


def safe_name(value):
    name = re.sub(r"[^A-Za-z0-9_-]+", "_", str(value))
    return name.strip("_") or "dr_crime_case"


def load_review(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(
            f"Cannot read review JSON: {error}"
        ) from error

    if not isinstance(data, dict):
        raise ValueError("Review data must be an object.")

    if not isinstance(data.get("sources"), list):
        raise ValueError("Review data must contain a sources list.")

    return data


def get_approved_claims(data):
    approved = []
    rejected = 0
    errors = []

    for number, source in enumerate(data["sources"], 1):
        if not isinstance(source, dict):
            errors.append(f"Source {number}: invalid record.")
            continue

        review = source.get("human_review")

        if not isinstance(review, dict):
            rejected += 1
            continue

        if review.get("approved_for_script") is not True:
            rejected += 1
            continue

        required = [
            "claim",
            "exact_passage",
            "speaker_or_origin",
            "evidence_status",
            "reviewer_decision"
        ]

        missing = [
            field for field in required
            if not isinstance(review.get(field), str)
            or not review[field].strip()
        ]

        if missing:
            errors.append(
                f"Source {number}: missing {', '.join(missing)}."
            )
            continue

        status = review["evidence_status"].strip().lower()

        if status not in STATUSES:
            errors.append(
                f"Source {number}: invalid evidence status."
            )
            continue

        if review["reviewer_decision"].strip().lower() != "approved":
            errors.append(
                f"Source {number}: reviewer decision must be approved."
            )
            continue

        if review.get("source_inspected") is not True:
            errors.append(
                f"Source {number}: original source must be inspected."
            )
            continue

        if status == "unverified":
            errors.append(
                f"Source {number}: unverified claims cannot be used."
            )
            continue

        qualification = review.get("qualification", "")

        if status in {"allegation", "disputed"}:
            if not isinstance(qualification, str) or not qualification.strip():
                errors.append(
                    f"Source {number}: allegation/disputed claim "
                    "requires a qualification."
                )
                continue

        url = source.get("url", "")

        if not isinstance(url, str) or not url.startswith(
            ("https://", "http://")
        ):
            errors.append(
                f"Source {number}: valid source URL required."
            )
            continue

        approved.append({
            "claim": review["claim"].strip(),
            "passage": review["exact_passage"].strip(),
            "origin": review["speaker_or_origin"].strip(),
            "status": status,
            "qualification": qualification.strip(),
            "corroboration": str(
                review.get("independent_corroboration") or "Not supplied"
            ),
            "limitations": str(
                review.get("contradictions_or_limitations") or "None recorded"
            ),
            "title": str(source.get("title") or "Untitled source"),
            "url": url
        })

    if errors:
        raise ValueError(
            "Approval validation failed:\n- " + "\n- ".join(errors)
        )

    if not approved:
        raise ValueError(
            "No eligible human-approved claims found. Nothing generated."
        )

    return approved, rejected


def format_claim(item, number):
    result = [
        f"{number}. {item['claim']}",
        f"   EVIDENCE STATUS: {item['status'].upper()}"
    ]

    if item["qualification"]:
        result.append(
            f"   REQUIRED QUALIFICATION: {item['qualification']}"
        )

    result.extend([
        f"   Statement origin: {item['origin']}",
        f"   Source: {item['title']} — {item['url']}",
        f"   Supporting passage: {item['passage']}",
        f"   Corroboration: {item['corroboration']}",
        f"   Limitations: {item['limitations']}"
    ])

    return "\n".join(result)


def main():
    parser = argparse.ArgumentParser(
        description="Generate drafts from approved evidence only."
    )

    parser.add_argument("--case", required=True)
    args = parser.parse_args()

    filename = safe_name(args.case)

    review_path = (
        LONG_DIR / f"{filename}_evidence_review.json"
    )

    if not review_path.is_file():
        print(f"ERROR: Review file not found: {review_path}")
        sys.exit(1)

    try:
        data = load_review(review_path)
        claims, rejected = get_approved_claims(data)
    except ValueError as error:
        print(f"ERROR: {error}")
        sys.exit(1)

    case = str(data.get("case") or args.case)

    long_claims = "\n\n".join(
        format_claim(item, i)
        for i, item in enumerate(claims, 1)
    )

    short_claims = "\n\n".join(
        format_claim(item, i)
        for i, item in enumerate(claims[:5], 1)
    )

    generated = datetime.now(timezone.utc).isoformat()

    warning = (
        "EDITORIAL WARNING: This is an evidence-led draft, "
        "not a finished documentary. Human editorial review "
        "is mandatory before recording or publishing. "
        "Allegations and disputed claims must retain their "
        "attribution and qualifications."
    )

    long_text = f"""
DR CRIME — APPROVED EVIDENCE DOCUMENTARY DRAFT

CASE: {case}
GENERATED: {generated}

{warning}

APPROVED CLAIMS

{long_claims}

EXCLUDED RECORDS: {rejected}

FINAL EDITORIAL CHECK:
- Preserve every evidence status.
- Never present allegations as proven facts.
- Keep disputed claims clearly identified.
- Recheck the original sources.
- Do not invent dialogue, motives or events.
- Review legal and editorial risks before publishing.
"""

    short_text = f"""
DR CRIME — APPROVED EVIDENCE SHORT DRAFT

CASE: {case}
GENERATED: {generated}

{warning}

SELECTED APPROVED CLAIMS

{short_claims}

FINAL CHECK:
Preserve all attributions and qualifications.
Never imply that allegations or disputed claims
are proven facts.
"""

    LONG_DIR.mkdir(parents=True, exist_ok=True)
    SHORTS_DIR.mkdir(parents=True, exist_ok=True)

    long_path = (
        LONG_DIR / f"{filename}_approved_documentary_draft.txt"
    )

    short_path = (
        SHORTS_DIR / f"{filename}_approved_short_draft.txt"
    )

    long_path.write_text(long_text, encoding="utf-8")
    short_path.write_text(short_text, encoding="utf-8")

    print("APPROVED-EVIDENCE DRAFTS GENERATED")
    print(f"Approved claims: {len(claims)}")
    print(f"Excluded records: {rejected}")
    print(f"Long-form: {long_path}")
    print(f"Short-form: {short_path}")
    print("Human editorial review remains mandatory.")


if __name__ == "__main__":
    main()
