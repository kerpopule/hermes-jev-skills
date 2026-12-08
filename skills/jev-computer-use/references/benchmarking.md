# A/B benchmarking the Jev runner against another GUI path

Use this when qualifying the bundled runner against an alternative (the host's native
computer-use tool, Co-Agent, a hand-driven driver loop) or when a driver upgrade changes
behavior. The method matters more than the tool: without it, a run that reached the goal
but self-reported FAIL looks like a broken runner, and a run that missed the goal but
reported PASS looks like a working one.

## Setup

1. **Pick one goal both arms can attempt**, with an end state that is observable two
   ways: an AX-visible change AND pixels (e.g. System Settings → General → About; the
   About pane shows "Mac mini" text and changes the pane's rows).
2. **Reset between arms**: quit the target app, relaunch, let it settle before each run.
   A pane left open from the previous arm makes the second arm verify "before acting".
3. **Scope each arm identically**: same pid/window-id when the runner takes them, same
   goal wording, same expectation.

## Running

- Arm via the runner: record `--json` output — decisions (jev calls), confidence per
  step, action latency, final `verified`.
- Arm via the alternative: record the same quantities by hand (tool round-trips,
  elapsed time).

## Judging — verify independently of both arms

A runner's own `verified: false` is a **claim about its verify()**, not proof the goal
state was not reached. Title-based verify fails by design on untitled windows (System
Settings), and markdown trees on current drivers carry no selection markers. So:

1. Take a fresh screenshot of the end state through the driver.
2. OCR it (macOS Vision via Swift, or any local OCR) and check for the goal's decisive
   text ("Mac mini", "Example Domain").
3. Only then score the arm reached / not-reached, separately from self-reported
   verified / unverified. Report both numbers.

## What to record

- end state reached (independent OCR/pixel proof): yes/no
- self-reported verified: yes/no
- decisions, wall-clock, per-step confidence
- failure mode class: wrong choice, stalled-on-reobserve, verify-blindness (goal
  reached but reported FAIL), submit-missing (typed but never sent)

## Pitfalls

- Read+click must share one driver session/transport — element tokens go stale across
  connections, and a stale-token click reads as "no effect" even when the app was fine.
  A session label is bound to one transport: `session_owned_by_other_transport` means
  pick a new label, not a retry.
- The bundled runner's STANDARD_ACTIONS now includes `submit` (Return to the focused
  field, brightened right after a type step), so type-then-submit goals complete without
  hand-pressing. If you hand-drive an arm without a submit candidate, expect a double-type
  failure — that is the pre-fix runner behavior, not the driver's.
- Run the A/B on a harmless surface (System Settings panes, example.com) — never on a
  page with the person's real data open. Before arming, check the window's current page:
  leftover state from a previous attempt (a doubled address-bar value, a failure page)
  makes the next arm fail for reasons that are not the arm's.
- When the runner self-reports FAIL, check the goal state independently BEFORE changing
  anything — verify-blindness (goal reached, verify() blind to it) is the most common
  false negative on untitled windows and on pages whose title matches the previous page's.
  Choose `--expect` text unique to the target page (example.com and example.org both
  title "Example Domain" — expect on content only the target shows, never a shared title).
