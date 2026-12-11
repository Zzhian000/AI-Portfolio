---
name: interview-phase-orchestrator
description: Use when a user wants to start, continue, or finish a text-based mock interview tied to a saved target job.
metadata:
  version: "0.1.0"
  status: prototype
  owner: jingwen
  schema-version: "1.0"
---

# Interview Phase Orchestrator

## Purpose

Drive the `mock_interview` MCP tool through `start → reply → finish` without inventing answers or skipping the user's turn.

## Start

- Require `job_id`. Use `resume_polish_id` when it came from `jd_judgment`.
- Use `skill_text` only when the user supplied the text.
- Call `mock_interview(action="start", ...)` once and present the first HR question.

## Continue

- Send the user's actual answer with `mock_interview(action="reply", interview_id=..., message=...)`.
- Present one interview question at a time and wait for the user to answer.
- When the returned phase becomes `project_deep_dive`, explicitly say that project deep dive is starting.
- Do not answer for the user, suggest hidden real-time answers, or invent project facts.

## Finish

- Call `mock_interview(action="finish", interview_id=...)` when the user asks to end or the conversation has reached the closing phase.
- Present strengths, improvement points, evidence gaps, and the disclaimer returned by the backend.

## Boundaries

- Never predict hiring probability, pass rate, or an Offer.
- Do not create a second active interview unless the user asks.
- If `job_id` or `interview_id` is missing, stop and state exactly what is needed.
- If the API reports `local_rule_degraded`, disclose the degradation.
