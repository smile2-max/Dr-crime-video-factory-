
import argparse
import json
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

API_BASE = "https://api.tavily.com"
LONG_DIR = Path("output/long-form")
MAX_RESULTS_PER_QUERY = 5
MAX_SOURCES = 12
MAX_CONTENT_LENGTH = 20000


def safe_name(value):
    name = re.sub(r"[^A-Za-z0-9_-]+", "_", value)
    return name.strip("_") or "dr_crime_case"


def tavily_request(endpoint, payload, api_key):
    request = Request(
        API_BASE + endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with urlopen(request, timeout=90) as response:
            body = response.read().decode("utf-8")
            return json.loads(body)
    except HTTPError as error:
        details = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"Tavily HTTP {error.code}: {details[:1000]}"
        ) from error
    except URLError as error:
        raise RuntimeError(f"Network error: {error}") from error
    except TimeoutError as error:
        raise RuntimeError("Tavily request timed out.") from error
    except json.JSONDecodeError as error:
        raise RuntimeError(
            "Tavily returned an invalid JSON response."
        ) from error


def build_queries(case, location, year):
    identity = " ".join(
        part for part in [case, location, year] if part
    )

    return [
        f'"{identity}" court judgment court records',
        f'"{identity}" official police government statement',
        f'"{identity}" coroner inquest official findings',
        f'"{identity}" investigation timeline established news reporting',
    ]


def search_case(case, location, year, api_key):
    collected = {}
    search_log = []

    for query in build_queries(case, location, year):
        print(f"\nSearching: {query}")

        response = tavily_request(
            "/search",
            {
                "query": query,
                "search_depth": "basic",
                "topic": "general",
                "max_results": MAX_RESULTS_PER_QUERY,
                "include_answer": False,
                "include_raw_content": False,
                "include_usage": True,
            },
            api_key,
        )

        search_log.append({
            "query": query,
            "usage": response.get("usage"),
            "request_id": response.get("request_id"),
        })

        for result in response.get("results") or []:
            url = (result.get("url") or "").strip()

            if not url.startswith(("https://", "http://")):
                continue

            if url not in collected:
                collected[url] = {
                    "title": result.get("title") or "Untitled source",
                    "url": url,
                    "search_excerpt": result.get("content") or "",
                    "score": result.get("score"),
                    "published_date": result.get("published_date"),
                    "retrieved_content": "",
                    "retrieval_status": "NOT_ATTEMPTED",
                    "retrieval_error": "",
                }

        time.sleep(0.3)

    sources = list(collected.values())
    sources.sort(
        key=lambda item: item.get("score") or 0,
        reverse=True,
    )

    return sources[:MAX_SOURCES], search_log


def extract_sources(sources, api_key):
    if not sources:
        return sources, [], None

    urls = [item["url"] for item in sources]

    print(f"\nAttempting to retrieve {len(urls)} source pages...")

    response = tavily_request(
        "/extract",
        {
            "urls": urls,
            "extract_depth": "basic",
            "format": "markdown",
            "include_images": False,
            "include_usage": True,
        },
        api_key,
    )

    extracted = {
        item.get("url"): item
        for item in (response.get("results") or [])
        if item.get("url")
    }

    failed_items = response.get("failed_results") or []

    failed = {
        item.get("url"): item.get(
            "error", "Unknown extraction error"
        )
        for item in failed_items
        if item.get("url")
    }

    for source in sources:
        result = extracted.get(source["url"])

        if result:
            content = result.get("raw_content") or ""

            if content.strip():
                source["retrieved_content"] = (
                    content[:MAX_CONTENT_LENGTH]
                )
                source["retrieval_status"] = "CONTENT_RETRIEVED"
            else:
                source["retrieval_status"] = "EMPTY_CONTENT"

        elif source["url"] in failed:
            source["retrieval_status"] = "EXTRACTION_FAILED"
            source["retrieval_error"] = str(
                failed[source["url"]]
            )

        else:
            source["retrieval_status"] = (
                "NOT_RETURNED_BY_EXTRACTION"
            )
            source["retrieval_error"] = (
                "No result or failure detail returned by extraction."
            )

    return sources, failed_items, response.get("usage")


def create_source_register(sources):
    if not sources:
        return (
            "No search results were returned. "
            "Review the search terms and retry."
        )

    sections = []

    for number, source in enumerate(sources, 1):
        content = source.get("retrieved_content") or ""

        page_content = (
            content if content
            else (
                "Page content was not retrieved. "
                "Treat this as a research lead only."
            )
        )

        sections.append(
            f"## Source {number}: "
            f"{source.get('title', 'Untitled source')}\n\n"
            f"- Direct source URL: {source['url']}\n"
            f"- Published date: "
            f"{source.get('published_date') or 'Not supplied'}\n"
            f"- Search relevance score: {source.get('score')}\n"
            f"- Retrieval status: "
            f"{source.get('retrieval_status', 'UNKNOWN')}\n"
            f"- Retrieval error: "
            f"{source.get('retrieval_error') or 'None reported'}\n\n"
            f"### Search excerpt\n\n"
            f"{source.get('search_excerpt') or 'No excerpt returned.'}\n\n"
            f"### Retrieved page content\n\n"
            f"{page_content}"
        )

    return "\n\n---\n\n".join(sections)


def create_dossier(
    case, location, year, sources, search_log,
    failed_results, extraction_usage
):
    retrieved = sum(
        item.get("retrieval_status") == "CONTENT_RETRIEVED"
        for item in sources
    )

    generated = datetime.now(timezone.utc).isoformat()

    queries = "\n".join(
        f"- {item['query']}" for item in search_log
    )

    return f"""# DR CRIME — AUTOMATED CASE RESEARCH

## Case identification

- Case: {case}
- Location: {location or 'Not supplied'}
- Year: {year or 'Not supplied'}
- Generated: {generated}

## Research statistics

- Search results collected: {len(sources)}
- Pages successfully retrieved: {retrieved}
- Pages not successfully retrieved: {len(sources) - retrieved}
- Extraction failures reported: {len(failed_results)}

## Important evidence warning

This is an automated research collection, NOT a verified finding of fact.

Search ranking does not establish credibility.
A search excerpt does not prove a claim.
Retrieved page content does not automatically prove that a statement is true.

Official records, court documents and independent reporting must be inspected
before publication. Allegations must remain allegations unless reliable
evidence establishes the relevant finding.

## Search queries used

{queries or '- No search queries were completed.'}

## Direct source register and retrieved content

{create_source_register(sources)}

## Evidence review ledger

Complete this ledger after opening and inspecting the original sources.

| Claim | Source number | Exact supporting passage | Status | Independent corroboration |
|---|---|---|---|---|
| To be reviewed | | | Unverified | |

Suggested evidence statuses:

- Confirmed by inspected primary record
- Supported by independent reporting
- Allegation
- Disputed
- Unverified
- Unknown

## Primary evidence to locate

- Court judgment or official court record, where available.
- Official police or government statements.
- Coroner or inquest findings, where applicable.
- Original documents relevant to the case.

## Editorial review checklist

- [ ] Open every direct source URL.
- [ ] Confirm every source concerns the correct case.
- [ ] Inspect the original document or article.
- [ ] Match each claim to an exact supporting passage.
- [ ] Check names, dates and locations.
- [ ] Seek independent corroboration.
- [ ] Separate allegations from established findings.
- [ ] Record conflicting accounts.
- [ ] Do not invent dialogue, motives or events.
- [ ] Avoid unnecessary graphic details.
- [ ] Obtain human editorial approval before publication.

## Limitations

Some websites block automated extraction. Some records may be removed,
incomplete or paywalled. A failed extraction does not mean a source is false.

Retrieved content may be truncated to 20,000 characters per source.
Human verification is mandatory before scripting or publishing.
"""


def main():
    parser = argparse.ArgumentParser(
        description="Dr Crime automated case research"
    )

    parser.add_argument("--case", required=True)
    parser.add_argument("--location", default="")
    parser.add_argument("--year", default="")

    args = parser.parse_args()

    case = args.case.strip()
    location = args.location.strip()
    year = args.year.strip()

    if not case:
        print("ERROR: Case name is required.")
        sys.exit(1)

    api_key = os.environ.get("TAVILY_API_KEY", "").strip()

    if not api_key:
        print("ERROR: TAVILY_API_KEY is missing.")
        print("Check GitHub repository Actions secrets.")
        sys.exit(1)

    print("\n===== DR CRIME RESEARCH ENGINE =====")
    print(f"Case: {case}")
    print(f"Location: {location or 'Not supplied'}")
    print(f"Year: {year or 'Not supplied'}")

    sources, search_log = search_case(
        case, location, year, api_key
    )

    sources, failed_results, extraction_usage = extract_sources(
        sources, api_key
    )

    LONG_DIR.mkdir(parents=True, exist_ok=True)

    filename = safe_name(case)

    dossier = create_dossier(
        case,
        location,
        year,
        sources,
        search_log,
        failed_results,
        extraction_usage,
    )

    dossier_path = (
        LONG_DIR / f"{filename}_research_dossier.md"
    )
    json_path = LONG_DIR / f"{filename}_sources.json"

    dossier_path.write_text(dossier, encoding="utf-8")

    json_path.write_text(
        json.dumps(
            {
                "case": case,
                "location": location,
                "year": year,
                "search_log": search_log,
                "extraction_usage": extraction_usage,
                "failed_results": failed_results,
                "sources": sources,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    retrieved = sum(
        item.get("retrieval_status") == "CONTENT_RETRIEVED"
        for item in sources
    )

    print("\n===== RESEARCH COMPLETE =====")
    print(f"Sources found: {len(sources)}")
    print(f"Pages retrieved: {retrieved}")
    print(f"Pages not retrieved: {len(sources) - retrieved}")
    print(f"Dossier: {dossier_path}")
    print(f"Source data: {json_path}")
    print("\nHuman evidence review is required before publication.")


if __name__ == "__main__":
    try:
        main()
    except RuntimeError as error:
        print(f"\nRESEARCH FAILED: {error}")
        sys.exit(1)
