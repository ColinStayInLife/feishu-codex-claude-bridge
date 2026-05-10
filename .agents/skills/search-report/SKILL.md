---
name: search-report
description: "Summarize long search or research results for Feishu cards and create optional local report artifacts when results are too long, tabular, cited, or file-like. Use after web-search-router, feishu-search, or project-search when the response needs a concise card plus detailed Markdown, CSV, or HTML output."
---

# Search Report

## Purpose

Turn search results into a Feishu-friendly response. Use this when findings are long, source-heavy, tabular, or better delivered as a short card plus a local report file.

## Card Format

Keep the Feishu card concise:

1. Direct answer or status.
2. 3-6 key findings.
3. Source list with links, IDs, or file paths.
4. Report path if a detailed file was created.

Use Chinese by default. Avoid giant tables in the card; prefer bullets or a small fenced code block. The bridge formats Markdown tables into code blocks, but bullets are easier to read on mobile.

## Report Artifacts

When the answer is too long for a card, create a local report under:

`.bridge-reports/search/YYYYMMDD-HHMMSS-topic.md`

Use a short ASCII slug for `topic`. Create parent directories if needed. Recommended Markdown structure:

```markdown
# Title

Generated: YYYY-MM-DD HH:MM
Scope: query, source set, time range

## Executive Summary

## Findings

## Evidence

## Sources

## Open Questions
```

For tabular data, use Markdown tables in the report. For data that the user will process later, create a CSV next to the Markdown report and mention both paths in the card.

## Sources

- Public web: include URL and checked date for important claims.
- Feishu: include title/name, object type, token or link when available, and time range searched.
- Local project: include absolute file path and line number.
- Do not include secrets, bearer tokens, cookies, or raw private credentials in reports.

## Handoff

If Feishu file upload tooling is available, offer to send the report file. If not, return the local path; the user has access to the same workspace.
