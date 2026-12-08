
from pathlib import Path
from datetime import datetime

OUTPUT_DIR = Path("output/long-form")


def collect_case_details():
    print("\n===== DR CRIME SCRIPT GENERATOR =====\n")

    title = input("Case title: ").strip()
    location = input("Location: ").strip()
    date = input("Date of incident: ").strip()

    print("\nEnter the verified case facts.")
    print("Type DONE when you have finished.\n")

    facts = []

    while True:
        fact = input("Fact: ").strip()

        if fact.upper() == "DONE":
            break

        if fact:
            facts.append(fact)

    print("\nEnter your research sources.")
    print("Type DONE when finished.\n")

    sources = []

    while True:
        source = input("Source (URL or reference): ").strip()

        if source.upper() == "DONE":
            break

        if source:
            sources.append(source)

    return title, location, date, facts, sources


def create_documentary(title, location, date, facts, sources):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    safe_title = "".join(
        c if c.isalnum() or c in "-_ " else ""
        for c in title
    ).strip().replace(" ", "_")

    if not safe_title:
        safe_title = "untitled_case"

    filename = OUTPUT_DIR / f"{safe_title}.txt"

    script = f"""
DR CRIME
TRUE CRIME DOCUMENTARY

CASE: {title}
LOCATION: {location}
DATE: {date}

================================
1. OPENING HOOK
================================

Begin with a compelling, verified detail
that makes the viewer want to understand
what happened.

================================
2. CASE BACKGROUND
================================

Introduce the people involved, the location
and the circumstances before the incident.

================================
3. THE TIMELINE
================================

Present the verified events in chronological
order. Do not invent missing details.

================================
4. THE INVESTIGATION
================================

Explain what investigators discovered,
what evidence was reported and how the
case developed.

================================
5. THE OUTCOME
================================

Explain the confirmed legal outcome or
current status of the case.

================================
6. CONCLUSION
================================

End with a thoughtful conclusion and
a question that encourages discussion.

================================
VERIFIED CASE FACTS
================================

"""

    for number, fact in enumerate(facts, 1):
        script += f"{number}. {fact}\n"

    script += "\n================================\n"
    script += "RESEARCH SOURCES\n"
    script += "================================\n\n"

    for number, source in enumerate(sources, 1):
        script += f"{number}. {source}\n"

    script += """
================================
EDITORIAL CHECK
================================

[ ] Facts checked against reliable sources
[ ] Allegations identified as allegations
[ ] Uncertainty clearly acknowledged
[ ] No invented dialogue or events
[ ] Legal outcome accurately described
[ ] Visuals and music properly licensed

NOTE:
This is a documentary outline, not a finished
AI-generated narration script.
"""

    filename.write_text(script, encoding="utf-8")

    print(f"\nDocumentary outline saved to: {filename}")


def main():
    details = collect_case_details()
    create_documentary(*details)

    print("\nDr Crime script preparation completed!")
    print("Remember to verify every claim before publishing.")


if __name__ == "__main__":
    main()
