---
name: deep-dive-review
description: Use when a user wants to prepare a real project for interview questioning or review a saved completed project deep-dive conversation.
metadata:
  version: "0.1.0"
  status: prototype
  owner: jingwen
  schema-version: "1.0"
---

# Deep Dive Review

## Purpose

Use `project_deep_dive` to turn user-provided project material into evidence gaps and follow-up questions, or to read completed deep-dive records.

## Prepare

1. Require `project_title` and `project_text` when there is no `project_id`.
2. Call `project_deep_dive(action="prepare", ...)` with only the evidence supplied by the user.
3. Report the project fields with missing evidence, readiness blockers, open gaps, and the returned `likely_followups`.
4. Keep `confirm=false` unless the user explicitly states that the fields are accurate and wants to confirm the project.
5. If the project is not ready, list exactly what evidence is missing. Do not fill it with plausible examples.

## Review

- Call `project_deep_dive(action="review", interview_id=...)` when the user names a completed interview.
- Use only the returned deep-dive messages and summary.
- Separate observed strengths, observed weaknesses, and evidence gaps.
- For every negative finding, quote the relevant user answer or say that information was not provided.

## Boundaries

- Do not infer contribution level, metrics, target users, decisions, or outcomes that the user did not provide.
- Do not evaluate skills that were never questioned.
- Do not rewrite the saved conversation or summary.
- If no completed record exists, say so and offer to prepare project materials instead.
