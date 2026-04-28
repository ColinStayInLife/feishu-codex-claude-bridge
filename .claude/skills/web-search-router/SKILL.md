---
name: web-search-router
description: "Route Feishu or Claude Code requests that ask to search the web, research news, verify current facts, compare products, find papers, or investigate a topic. Use for Chinese or English triggers like 搜一下, 查一下最新, 帮我调研, web search, latest, news, paper search; choose the safest available search source and return concise cited results."
---

# Web Search Router

## Purpose

Route search-like requests to the best available public search path. This skill is for public web, news, academic, product, policy, and general research. Use `project-search` for local code/files and `feishu-search` for Feishu/Lark workspace content.

## Route

1. Preserve the user's exact query terms, product names, versions, dates, and constraints.
2. Classify the request:
   - Current facts, news, prices, schedules, regulations: use current web/news search and verify dates.
   - Deep research, comparisons, market scans: use multiple sources and synthesize.
   - Academic or papers: prefer official publisher, arXiv, DOI, institution, or conference pages.
   - User-provided URL: inspect that URL directly before broader search.
   - Local repository, logs, configuration: switch to `project-search`.
   - Feishu docs, chats, bitables, wiki, minutes: switch to `feishu-search`.
3. Use the least risky available provider:
   - Native web/search tools if available.
   - Configured provider APIs only if already present in the environment, such as `SEARXNG_URL`, `TAVILY_API_KEY`, `SERPER_API_KEY`, `EXA_API_KEY`, or `PERPLEXITY_API_KEY`.
   - Browser inspection only when needed for a specific URL or when search tools cannot answer.

## Guardrails

- Do not install ClawHub or npm search skills during a user request unless the user explicitly asks.
- Do not reveal API keys, tokens, cookies, browser session data, or raw environment values.
- Do not claim "latest" from memory. Verify unstable facts with current sources.
- Stop after two failed attempts on the same source and try another path.
- Prefer primary sources for technical, legal, financial, medical, or product-specific claims.

## Feishu Output

Return a short Chinese answer by default unless the user asks otherwise:

- Lead with the direct answer.
- Include 3-5 key findings.
- Add source links or source names for material claims.
- Include exact dates for current or time-sensitive information.
- If the result is long, structured, or source-heavy, use `search-report` to produce a concise card summary plus a local Markdown report under `.bridge-reports/search/`.
