
from pathlib import Path
import re
from datetime import datetime

LONG = Path("output/long-form")
SHORTS = Path("output/shorts")

ALLOWED_STATUSES = {
    "confirmed",
    "allegation",
    "disputed",
    "unverified"
}


def ask(question, default="Not supplied"):
    value = input(question).strip()
    return value or default


def collect_evidence(section):
    print(f"\n{section}")
    print("Enter one item at a time. Leave claim blank to finish.")

    items = []

    while True:
        claim = input("Claim/detail: ").strip()

        if not claim:
            break

        source = input("Source URL or publication: ").strip()

        if not source:
            print("Skipped: a source is required.")
            continue

        publisher = ask("Publisher/author: ")
        publication_date = ask("Publication date: ")

        status = input(
            "Evidence status "
            "(confirmed/allegation/disputed/unverified): "
        ).strip().lower()

        if status not in ALLOWED_STATUSES:
            print("Skipped: invalid evidence status.")
            continue

        corroborating_source = ask(
            "Independent second source (optional): "
        )

        note = ask("Attribution/qualification: ")

        items.append({
            "claim": claim,
            "source": source,
            "publisher": publisher,
            "publication_date": publication_date,
            "status": status,
            "corroborating_source": corroborating_source,
            "note": note
        })

    return items


def format_items(items):
    if not items:
        return "No sourced information supplied."

    result = []

    for i, item in enumerate(items, 1):
        result.append(
            f"{i}. {item['claim']}\n"
            f"   Evidence status: {item['status'].upper()}\n"
            f"   Publisher/author: {item['publisher']}\n"
            f"   Publication date: {item['publication_date']}\n"
            f"   Qualification: {item['note']}\n"
            f"   Primary source: {item['source']}\n"
            f"   Second source: {item['corroborating_source']}"
        )

    return "\n\n".join(result)


def narration(items):
    if not items:
        return "No sourced information supplied."

    return "\n".join(
        f"- {item['claim']} "
        f"[Evidence status: {item['status'].upper()}]"
        for item in items
    )


def safe_filename(title):
    name = re.sub(r"[^A-Za-z0-9_-]+", "_", title)
    return name.strip("_") or "dr_crime_case"


def generate():
    print("\n===== DR CRIME VIDEO FACTORY =====")

    title = ask("Case title: ", "Untitled case")
    location = ask("Location: ")
    date = ask("Incident date: ")

    print("\nOPENING HOOK")

    hook = ask("Opening statement: ")
    hook_source = ask("Hook source: ")

    if hook == "Not supplied" or hook_source == "Not supplied":
        print("A sourced opening hook is required.")
        return

    background = collect_evidence("CASE BACKGROUND")
    timeline = collect_evidence("CHRONOLOGICAL EVENTS")
    investigation = collect_evidence("INVESTIGATION")
    outcome = collect_evidence("LEGAL OUTCOME / CURRENT STATUS")
    allegations = collect_evidence("ALLEGATIONS AND DISPUTED CLAIMS")
    unknowns = collect_evidence("UNANSWERED QUESTIONS")

    LONG.mkdir(parents=True, exist_ok=True)
    SHORTS.mkdir(parents=True, exist_ok=True)

    filename = safe_filename(title)

    all_items = (
        background + timeline + investigation
        + outcome + allegations + unknowns
    )

    long_script = f"""
DR CRIME — LONG-FORM DOCUMENTARY

CASE: {title}
LOCATION: {location}
DATE: {date}

EDITORIAL NOTE:
This draft uses research supplied by the user.
Sources and claims have not been independently
verified by this program.

1. OPENING HOOK

{hook}

HOOK SOURCE:
{hook_source}

2. CASE BACKGROUND

{narration(background)}

3. CHRONOLOGICAL TIMELINE

{narration(timeline)}

4. THE INVESTIGATION

{narration(investigation)}

5. THE LEGAL OUTCOME / CURRENT STATUS

{narration(outcome)}

6. ALLEGATIONS AND DISPUTED CLAIMS

{format_items(allegations)}

Allegations must never be presented as established facts.
Disputed claims must remain clearly identified.

7. UNANSWERED QUESTIONS

{format_items(unknowns)}

8. CONCLUSION

The available evidence establishes only what
the cited sources support. Unanswered questions
and conflicting accounts must remain identified.

RESEARCH SOURCE REGISTER

{format_items(all_items)}

EDITORIAL FACT-CHECK CHECKLIST:

[ ] Open and read every cited source.
[ ] Confirm that each source supports its claim.
[ ] Check names, dates and locations.
[ ] Check publication dates and source credibility.
[ ] Seek independent corroboration for important claims.
[ ] Attribute allegations correctly.
[ ] Check court records for legal outcomes where available.
[ ] Acknowledge conflicting evidence.
[ ] Do not invent dialogue, motives or events.
[ ] Avoid unnecessary graphic details.
[ ] Preserve uncertainty.
[ ] Confirm that no test data remains.

Generated: {datetime.now().date()}

This is a research-organizing draft.
It is not independently fact-checked narration.
"""

    short_items = (
        background[:1]
        + timeline[:3]
        + investigation[:1]
        + outcome[:1]
    )

    short_script = f"""
DR CRIME — YOUTUBE SHORT DRAFT

CASE: {title}

OPENING HOOK:

{hook}

KEY BACKGROUND AND EVENTS:

{narration(short_items)}

WHAT REMAINS UNKNOWN?

{narration(unknowns[:1])}

FOLLOW DR CRIME FOR MORE
TRUE CRIME DOCUMENTARIES.

SOURCE REGISTER:

{format_items(short_items)}

BEFORE PUBLISHING:

- Verify every factual claim.
- Check that sources support the narration.
- Preserve allegations and uncertainty.
- Do not present disputed claims as facts.
- Remove test information.

This is a draft, not verified narration.
"""

    long_path = LONG / f"{filename}_documentary.txt"
    short_path = SHORTS / f"{filename}_short.txt"

    long_path.write_text(long_script, encoding="utf-8")
    short_path.write_text(short_script, encoding="utf-8")

    print("\nSUCCESS!")
    print(f"Long-form draft: {long_path}")
    print(f"Shorts draft: {short_path}")
    print("Research details and evidence statuses recorded.")
    print("Human fact-checking is still required.")


if __name__ == "__main__":
    generate()
