
from pathlib import Path
import re
from datetime import datetime

LONG = Path("output/long-form")
SHORTS = Path("output/shorts")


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

        note = input("Attribution/qualification (optional): ").strip()

        items.append({
            "claim": claim,
            "source": source,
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
            f"   Qualification: {item['note'] or 'None supplied'}\n"
            f"   Source: {item['source']}"
        )

    return "\n\n".join(result)


def narration(items):
    if not items:
        return "No sourced information supplied."

    return "\n".join(
        f"- {item['claim']}"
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
    hook = ask("Sourced opening statement: ")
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
This draft uses supplied research. It is not
independently fact-checked.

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

5. THE OUTCOME

{narration(outcome)}

6. ALLEGATIONS AND DISPUTED CLAIMS

{format_items(allegations)}

Never present allegations as established facts.

7. UNANSWERED QUESTIONS

{format_items(unknowns)}

8. CONCLUSION

The available evidence establishes only what
the cited sources support. Important unanswered
questions should remain clearly identified.

RESEARCH SOURCES

{format_items(all_items)}

EDITORIAL CHECK:
- Verify every factual claim.
- Check names, dates and locations.
- Attribute allegations correctly.
- Acknowledge conflicting evidence.
- Do not invent dialogue, motives or events.
- Avoid unnecessary graphic details.
- Preserve uncertainty.

Generated: {datetime.now().date()}

This is a research-organizing draft, not
independently fact-checked narration.
"""

    short_items = (
        background[:1] + timeline[:3]
        + investigation[:1] + outcome[:1]
    )

    short_script = f"""
DR CRIME — YOUTUBE SHORT

CASE: {title}

HOOK:
{hook}

BACKGROUND AND KEY EVENTS:

{narration(short_items)}

WHAT REMAINS UNKNOWN?

{narration(unknowns[:1])}

FOLLOW DR CRIME FOR MORE
TRUE CRIME DOCUMENTARIES.

SOURCES:

{format_items(short_items)}

Verify every claim before publishing.
Preserve attribution and important context.
"""

    (LONG / f"{filename}_documentary.txt").write_text(
        long_script, encoding="utf-8"
    )

    (SHORTS / f"{filename}_short.txt").write_text(
        short_script, encoding="utf-8"
    )

    print("\nSUCCESS!")
    print("Long-form documentary created.")
    print("YouTube Shorts draft created.")
    print("Remember: the program does not independently verify facts.")


if __name__ == "__main__":
    generate()
