
from pathlib import Path
import re
from datetime import datetime

LONG = Path("output/long-form")
SHORTS = Path("output/shorts")


def ask(question):
    return input(question).strip() or "Not confirmed"


def collect_list(question):
    print(question)
    print("Type DONE when finished.")
    items = []
    while True:
        item = input("> ").strip()
        if item.upper() == "DONE":
            break
        if item:
            items.append(item)
    return items


def generate():
    print("\n===== DR CRIME FACTORY =====")

    title = ask("Case title: ")
    location = ask("Location: ")
    date = ask("Incident date: ")
    hook = ask("Verified opening hook: ")
    background = ask("Case background: ")
    timeline = collect_list("Enter verified timeline events:")
    investigation = ask("Investigation details: ")
    outcome = ask("Legal outcome or current status: ")
    unknown = ask("What remains unknown?")
    sources = collect_list("Enter research sources:")

    safe = re.sub(r"[^A-Za-z0-9_-]+", "_", title)

    LONG.mkdir(parents=True, exist_ok=True)
    SHORTS.mkdir(parents=True, exist_ok=True)

    events = "\n".join(
        f"{i}. {event}"
        for i, event in enumerate(timeline, 1)
    ) or "No verified timeline supplied."

    references = "\n".join(sources) or "No sources supplied."

    long_script = f"""
DR CRIME — LONG-FORM DOCUMENTARY

CASE: {title}
LOCATION: {location}
DATE: {date}

1. OPENING HOOK

{hook}

2. CASE BACKGROUND

{background}

3. CHRONOLOGICAL TIMELINE

{events}

4. THE INVESTIGATION

{investigation}

5. THE OUTCOME

{outcome}

6. UNANSWERED QUESTIONS

{unknown}

7. CONCLUSION

This is what the supplied evidence establishes
about {title}. What do you think remains the
most important unanswered question?

RESEARCH SOURCES

{references}

EDITORIAL CHECK:
- Verify every factual claim.
- Attribute allegations correctly.
- Check dates and names.
- Acknowledge uncertainty.
- Do not invent dialogue or events.

Generated: {datetime.now().date()}

This is a research-based draft, not independently
fact-checked AI narration.
"""

    short_script = f"""
DR CRIME — YOUTUBE SHORT

CASE: {title}

HOOK:
{hook}

BACKGROUND:
{background}

KEY EVENTS:
{events}

INVESTIGATION:
{investigation}

OUTCOME:
{outcome}

UNANSWERED QUESTION:
{unknown}

FOLLOW DR CRIME FOR MORE
TRUE CRIME DOCUMENTARIES.

SOURCES:
{references}

Verify all facts before publishing.
"""

    (LONG / f"{safe}_documentary.txt").write_text(
        long_script, encoding="utf-8"
    )

    (SHORTS / f"{safe}_short.txt").write_text(
        short_script, encoding="utf-8"
    )

    print("\nSUCCESS!")
    print("Long-form documentary draft created.")
    print("YouTube Shorts draft created.")


if __name__ == "__main__":
    generate()
