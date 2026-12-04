# Study Goal Reflection Assistant (Study Lantern)

A deterministic weekly reflection desk. It turns a short study journal into a
realistic, confirmable weekly goal, retrieves reflective prompts, summarises
self-reported progress and suggests one next action.

**Live demo:** https://fip-study-lantern.vercel.app

The deployment is a static Vite + React client with one Vercel Python function.
The browser keeps confirmed goals and check-ins in `localStorage` so the demo
survives Vercel function cold starts. The Python service also has a JSON store
for the CLI and local server; that store is ephemeral on Vercel. Run the local
browser server for durable server-side records.

## The problem and the hard part

Learners need structure, but a journal entry is a thin, self-reported snapshot.
It can reveal a study task, a time constraint or a confidence report. It cannot
reveal ability, intelligence or a likely exam result. The main design challenge
of this project is therefore **not** making the assistant sound impressive. It
is keeping the assistant honest about what it can and cannot infer.

Study Lantern handles that challenge in five ways:

- **Self-report is labelled as self-report** at every step.
- **Confidence only sizes the workload.** It is never converted into an ability
  score or a prediction.
- **The user must confirm the goal.** A proposal is not saved automatically.
- **One check-in never creates a trend.** Confidence averages and pace language
  wait for a second check-in, and even then the interface describes a tiny sample.
- **Success criteria are process goals** such as completing sessions and writing a
  reflection, not “master the topic” or “achieve a grade.”

There is no external AI call, no model key and no hidden inference layer.

## What it does

1. **Goal input** — a journal entry, available minutes, preferred session length,
   self-reported confidence, week start and optional focus area.
2. **Reflective prompts** — a reviewed prompt bank is retrieved by phase, focus
   area and reported barrier. The interface shows why each prompt appeared.
3. **Progress summary** — check-ins record date, minutes, sessions, confidence
   after the session and an optional note. The summary compares logged sessions
   with the plan and expected pace.
4. **Next-action suggestion** — a named rule suggests one concrete next step:
   schedule the first session, reduce a session, continue the plan, log a partial
   session, or close the week with a reflection.
5. **User confirmation** — the proposal is editable and is only stored after the
   learner confirms it.

## How the journal is read

The analyser is lexical and deterministic:

- Six reviewed focus areas: retrieval practice, problem sets, reading and notes,
  writing, project build and exam review.
- Five reviewed barriers: limited time, low confidence, focus, materials and
  energy.
- Phrase matches weigh more than keyword matches. If two focus areas tie, the
  tool reports an ambiguous cue and asks the learner to choose; it does not break
  the tie silently.
- Up to four literal cue sentences are displayed before confirmation, then
  discarded.

The saved goal keeps matched phrases, keywords, barrier names, counts and the
focus cue. It does **not** keep the raw journal text or the selected sentences.
Check-in notes are stored because the learner explicitly enters them.

## Workload rules

The proposal uses the smaller of:

- the sessions that physically fit in the reported available time,
- the configured buffer (the plan does not consume every available minute),
- the configured maximum sessions,
- a cap based on the self-reported confidence band.

The confidence caps are `2, 2, 3, 4, 4` sessions for reports `1–5`. This is a
workload guardrail, not an ability estimate. The learner may change the title,
outcome and number of sessions before confirmation, but the server still refuses
a workload that exceeds the reported available time.

## Sparse-data behaviour

| Check-ins | What the UI shows |
|---|---|
| 0 | “No check-ins yet”; no pace or confidence trend |
| 1 | “One check-in”; no average confidence and no trend claim |
| 2+ | A descriptive pace comparison and average confidence, with a reminder that the sample is tiny |

The summary always includes:

> Progress uses only the check-ins you chose to record. It does not measure
> ability, effort, intelligence or future performance.

## Sample data

`data/sample_journals.json` contains three synthetic journals:

- a biology exam next week with low confidence and limited evening time,
- a persuasive essay with only an outline,
- a portfolio project that feels too large to start.

`data/focus_areas.json` contains the reviewed focus and barrier vocabulary.
`data/prompts.json` contains the reviewed prompt bank.

All sample content is synthetic. No learner data is required.

## Quick start

Requires Python 3.10+ and Node 20+ for the browser app.

```powershell
cd C:\Users\PC\FIP-Capstone\Beginner\08-Study-Goal-Reflection-Assistant

# Python engine and tests
py -3.13 -m unittest discover -s tests -v

# CLI proposal from a sample journal
py -3.13 app.py propose --text "I have a biology exam next Friday and keep rereading the chapter. I have three hours this week and feel behind." `
  --available-minutes 180 --session-minutes 25 --confidence 2 `
  --week-start 2026-11-30
```

### Browser app

```powershell
cd frontend
npm install
npm test
npm run build
cd ..
py -3.13 app.py serve-ui
```

Open <http://127.0.0.1:8000>. For frontend development, run the API in one
terminal and `npm run dev` in `frontend/` (port 5179). Vite proxies `/api` to
port 8000.

### Demo

```powershell
py -3.13 demo.py
```

The demo uses a temporary store, proposes and confirms a goal from the biology
sample, logs one check-in to show the sparse-data guardrail, logs a second,
prints the summary and next action, and writes `outputs/demo_transcript.md`.

## API

```text
GET  /api/health
GET  /api/meta
GET  /api/samples
GET  /api/prompts
GET  /api/goals?limit=N
GET  /api/goals/{goal_id}
GET  /api/goals/{goal_id}/summary
POST /api/proposals
POST /api/compute
POST /api/goals
POST /api/goals/{goal_id}/checkins
POST /api/goals/{goal_id}/complete
```

A proposal is intentionally stateless. The client sends the raw journal back
with confirmation; the service re-analyses it, stores only derived cues and
discards the text.

`/api/compute` is a stateless derivation endpoint used by the deployed browser:
it accepts a locally stored goal plus an optional check-in or completion flag
and returns the updated summary, next action and prompts without writing to the
server filesystem. This keeps the live app usable when a Vercel instance is
recycled. The local CLI and server still support the stateful goal endpoints.

## Test evidence

- **93 Python tests pass** (`py -3.13 -m unittest discover -s tests -v`).
- **25 frontend tests pass** (`cd frontend; npm test`).
- The frontend production build passes.
- The demo runs end-to-end against a temporary store.

The Python suite covers configuration, catalogue validation, journal matching,
ambiguous cues, prompt retrieval, planner bounds, confirmation validation,
storage safety, stateless previews, sparse-data progress rules, next-action
rules, the CLI and the HTTP API. The frontend suite covers journal input, proposal confirmation, goal
listing, check-ins, completion and the API path header.

## Design decisions

- **Rule-based rather than an LLM.** A deterministic engine is inspectable,
  cheap to run, and cannot invent a focus, a grade or an ability claim. The
  project brief allows a rule-based implementation; this is the safer fit for
  sparse self-report data.
- **Proposal, then confirmation.** The learner stays in control. The server does
  not save a plan merely because a journal was submitted.
- **Process success criteria.** “Complete two 25-minute sessions and log what you
  noticed” is more honest than “master retrieval practice.”
- **Transparent next actions.** Every suggestion has a rule ID, a rationale and
  the data it used.
- **Sparse data gets cautious language.** Zero and one check-in are distinct
  states with explicit limits on interpretation.

## Privacy and security

- No external API, network call, analytics, API key or third-party Python package.
- Raw journal text is used only for proposal and confirmation, then discarded.
- Saved goal files are JSON under `var/goals/` locally or `/tmp/var/goals` on
  Vercel; `var/` is Git-ignored. In the deployed browser, confirmed goals are
  mirrored in `localStorage` so the user can reopen them after a cold start.
- Goal IDs are validated before any file path is constructed.
- Request bodies are size-limited; API responses carry security headers.
- Feedback/notes are user-entered and stay with the local goal record.
- Nothing in this project predicts a grade or makes a high-stakes decision.

## Limitations

- Lexical matching can miss a focus area that is described with unexpected
  wording. The tool then asks the learner to choose rather than guessing.
- Available minutes and confidence are only as accurate as the learner's report.
- The progress summary is descriptive, not psychometric; two check-ins are a
  very small sample.
- There is no account system, multi-user database or LMS integration.
- The Vercel demo’s `/tmp` storage is ephemeral; the browser copy of a goal is
  local to that browser, so a goal link opened in a different browser will not
  find the local record. Use the local server for durable shared records.
- Readability, prompt selection and next-action rules are deliberately simple
  and reviewable. They are not a substitute for a teacher or adviser.

## Project structure

```text
08-Study-Goal-Reflection-Assistant/
  app.py                       # CLI and serve-ui entry point
  config.json
  demo.py
  data/
    focus_areas.json           # reviewed focus and barrier vocabulary
    prompts.json               # reviewed prompt bank
    sample_journals.json       # synthetic samples
  src/
    config.py                  # config validation
    taxonomy.py                # focus/barrier catalogue
    journal.py                 # deterministic cue extraction
    prompts.py                 # prompt retrieval
    planner.py                 # proposal and confirmation rules
    progress.py                # sparse-data summary and next-action rules
    storage.py                 # validated per-goal JSON storage
    service.py                 # application service
    cli.py                     # CLI
    web_server.py              # JSON API and static host
  tests/                       # 93 unittest tests
  frontend/                    # React 19 + TypeScript + Vite client (25 tests)
  api/index.py                 # Vercel Python entry point
  vercel.json
```
