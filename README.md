# Hermes Jev Skills

**Let Jev pick the next step. Keep your main model for the writing.**

[![Tests](https://github.com/kerpopule/hermes-jev-skills/actions/workflows/test.yml/badge.svg?branch=main)](https://github.com/kerpopule/hermes-jev-skills/actions/workflows/test.yml)
[Install](#try-it-in-two-commands) · [Community projects](docs/ecosystem-guide.md) · [Privacy](#what-leaves-your-machine) · [Changelog](CHANGELOG.md)

Which model should take this request? Which search results are worth opening? Should the agent click a button or ask for help? [TypeSafe Jev](https://docs.typesafe.ai) answers typed questions with scores. Your code supplies the choices, validates the answer and owns the fallback. Hermes gets a plugin; Claude Code and Codex can use the skills and CLI.

### Try a decision without a key

```sh
git clone https://github.com/kerpopule/hermes-jev-skills.git
cd hermes-jev-skills
python3 -m scripts.offline_workflow_demo
```

Look for `editorial` on the first decision and `product` on the second. The first clears the confidence threshold. The second is uncertain, so the workflow keeps its default. This uses canned responses, not live inference. No install or network access after cloning.

**Already connected?** Run `jev canary` to check that the endpoint can tell a passing build from a failed one. It sends one fixed synthetic example, not your files. [Read the scores and exit codes](docs/ecosystem-guide.md#check-an-endpoint).

![The model routing dashboard: the Jev on/shadow/off switch, the routing pools grid, and live decisions as they happen](docs/images/model-routing-dashboard.png)

*`jev dashboard`. The profiles, paths and decisions here are a demo home; the pools are a real working set. `python3 scripts/demo_home.py` builds a home where nothing is real, which is where the next one comes from. One switch for Jev routing, every pool as a tier-by-work-kind grid, and each decision as it happens (tier, work kind, model, which pool it came from, confidence, latency).*

## What Jev decides, and what it costs

| Skill | What Jev decides | Measured |
|---|---|---|
| **Model routing** | Which model is good enough for this turn, from every model you can call | ~0.4 s per turn |
| **Search** | Which of the results you fetched are worth opening, whether the evidence answers the question, and which of your candidate queries to run next. Jev never writes a query | ~1.9 s per round (median of five live runs, two requests: rank, then sufficiency and the pick) |
| **Social research** | Which discovered posts are worth opening and, after a local evidence-floor check, whether a bounded projection answers the question. Depth and source linkage are enforced locally, not by Jev | Reuses `jev search`; no social-specific benchmark yet |
| **Memory** | Which retrieved passages are worth reading, and which contain hidden instructions | 60 passages per request, up to 480 per call; an injection screen runs locally even when Jev is down |
| **Web screening** (Hermes) | Which parts of a `web_search` / `web_extract` result carry instructions aimed at the agent, withheld before the agent reads them | In-distribution planted attacks in 80 real web results: 70 of 79 caught, against 11 for Hermes's own pattern scan; 0 of 1,520 clean chunks withheld; ~0.2 s per result. Not portable recall ([scorecard](evals/web-screen/SCORECARD-2026-09-26.md), [public transfer evidence](evals/web-screen/HELDOUT.md)) |
| **Handoffs** | Nothing, by default. We measured it: a handoff written from Jev's keep / summarize / drop digest recalled less than one written from the plain transcript. What ships is the whole dialogue, 1,200 words and a way back to the old session | 58.7% recall alone, 75.0% with one search, against 37.5% and 68.3% before ([scorecard](evals/compaction/results/SCORECARD-2026-09-20.md)) |
| **Choosing turns** | Which turns to keep when a transcript must be cut to a fixed size | 71 turns in 0.95 s; beat choosing by recency 11 questions to 4 |
| **Skill selection** | Which installed skill this turn needs, or none | 377 skills in ~2.8 s; acknowledgements answered locally for free |
| **Triage** | How urgent a message is, what kind it is, and whether a person must see it | ~0.4 s per message, $0.00006 |
| **Mailbox sorting** | Which lane an inbox message belongs in — needs reply, updates, promotional, sales, spam — and whether it is worth a person's attention | ~0.44 s p50 per message, $0.00002 each |
| **Computer use** | The next GUI action, from a table of actions you already judged safe. `--plan` splits a multi-step command once, up front | ~0.5 s per decision |
| **Browser use** | The next page action, same contract | ~0.4 s per step |
| **[Blender](docs/blender.md)** | Default code-first checks and execution selection; bounded read-only Jev advice only for unclear expensive probes | Local gates; optional advice capped at 1 s |
| **[Video QA](docs/video-qa.md)** | Default local-first, authorized-image triage, mandatory audits and privacy/full-review fallback; never final acceptance | The broader 33-frame synthetic holdout yielded no confident clears, so no general review-time saving is established |

Seventeen skills ship as plain `SKILL.md` files, so they are not Hermes-only. The same folder works in Claude Code, Codex, or anything that reads a skill file.

**Optional RightNow evaluation:** [protocol, compatibility and measured results](docs/rightnow-evaluation.md). Includes three opt-in skills for provider evaluation, multimodal triage and portfolio optimization, plus explicit library adapters. This does not change existing Jev tools, routing, privacy settings or provider defaults. The small matched text corpus did not establish a cost or latency advantage; media controls are not production quality acceptance.

The [optional Pomerado companion](companions/POMERADO.md) runs separately installed, source-reviewed saved integrations. It is default-off, never mints or inherits model keys, and does not replace browser tools or Jev. Host-code risk must be explicitly acknowledged; it is not a sandbox.


```bash
jev mail --file inbox.json             # sort a mailbox into lanes
jev mail --file inbox.json --summary   # counts per lane, what was unsure, what it cost
```

## Runnable design-choice example

[Closed preset selection with deterministic rendering](docs/design-choice.md): two compatible layout/type/palette presets, local contrast and copy checks, offline fallbacks, and an optional real-browser QA script. Offline by default; no new skill or routing hook. This demonstrates the contract, not measured design-quality gains.

## Try it in two commands

```bash
git clone https://github.com/kerpopule/hermes-jev-skills ~/hermes-jev-skills && python3 ~/hermes-jev-skills/install.py
```

```bash
jev setup-key   # paste your key into the one-time page it opens, then run: jev doctor
```

Python 3.9 or newer, no dependencies. Got it as a zip? Unzip it anywhere and run `python3 install.py` from that folder. Or point your agent at this repo and say *"install Hermes Jev Skills"*: it will follow [AGENTS.md](AGENTS.md).

The installer finds Hermes, Claude Code and Codex on the machine and installs for each one it finds. `python3 install.py --check` shows exactly what it would do without changing anything. `--uninstall` reverses it. For Claude Code it also adds four lane subagents (`jev-lane-small` … `jev-lane-escalate`, each with its own model and effort) and a short, delimited lanes block in `~/.claude/CLAUDE.md`, backed up first (`--no-claude-md` leaves that file alone). See [lanes.md](docs/lanes.md).

**Updating a customized Hermes home?** `python3 install.py --hermes-root-only --refresh-skill jev-setup --check` previews a plugin and script refresh that updates only the named skill. Repeat `--refresh-skill` for additional skills. Remove `--check` to apply. Back up any edits in the selected skill, plugins or scripts first.

**Not sure yet?** Run `jev models suggest --write` to draft routing pools from price bands, then `/jev routing shadow` for a day. Shadow mode decides and logs without switching anything, so a day of decisions costs almost nothing and risks nothing. Turn it on when the log looks right.

## On Hermes

**No Co-Agent required.** Hermes calls the Jev plugin directly for search, memory filtering and routing. Co-Agent is an optional way to observe and act on a device. Neither a ranking nor a model score grants permission to act.

Try `jev canary --paired` with a configured endpoint. One synthetic request tests two builds with opposite histories, including passing tests followed by a packaging failure. A constant “passed” response fails. For a compatible local server, see [endpoint setup](skills/jev-setup/SKILL.md#check-a-responding-endpoint). Passing this check does not establish equal calibration or make a different provider a drop-in replacement.

Built for [Hermes](https://github.com/NousResearch/hermes-agent). The dashboard has its own notes in [router-dashboard/README.md](router-dashboard/README.md).

Start in shadow mode. It is the honest way to see what Jev would do before it does anything.

```
/jev                         status
/jev routing shadow          decide and log, do not switch (start here)
/jev routing on              switch models per turn
/jev skills on               suggest the right skill per turn
/jev notice on               show "[Jev] hard · coding → kimi-k3 · confidence 0.92" on routed replies
/jev screen shadow           screen web_search / web_extract results for injected instructions, log only
/jev screen on               withhold the parts that carry them, with a notice in their place
/jev routing on all          make it the default for every profile (a profile's own setting still wins)
```

The agent gets five tools: `jev_memory_filter`, `jev_compact_select`, `jev_choose_action`, `jev_supervise`, `jev_escalate`.

The `hermes-jev` plugin uses only public plugin seams (`pre_llm_call`, `transform_tool_result`, the `llm_request` middleware, tools, a slash command), so `hermes update` does not break it and nothing in Hermes core is patched.

A plugin can swap the model, not the provider connection. On OpenRouter that still covers every vendor. If you run `/model` yourself, your choice wins.

### Optional desktop and browser workflow guidance

Set `workflow_mode` to `runner` in `hermes plugins config hermes-jev` (the profile setting is
`plugins.entries.hermes-jev.settings.workflow_mode`). Reload the plugin and start a new session
to pick up the prompt change. `legacy` is the default; an unrecognized setting also keeps the
existing guidance. Search ranking is the same in both modes.

`runner` prefers the documented [desktop](skills/jev-computer-use/SKILL.md) or
[browser](skills/jev-browser-use/SKILL.md) runner for safe, non-sensitive multi-step tasks when
it is installed and supports the target and session. Otherwise prefer permitted native tools or
direct reads. The plugin changes guidance only: `jev_choose_action` picks a prevalidated action
ID; a separate runner or tool acts. Nothing is installed, dispatched, or intercepted by this setting.
Keep explicit Jev, browser, and signed-in session requirements, fleet rules, privacy gates and
approvals. A runner stop is not permission to retry by another method.

### Every model you have

```bash
jev models list              # everything this machine can call: price, context, vision, reasoning
jev models providers         # which providers you hold a key or login for
jev models suggest --write   # first-draft pools from price bands; then edit to taste
```

The catalog is [models.dev](https://models.dev), filtered to providers whose API-key name is set in your environment or Hermes `.env`, or that Hermes holds a login for. Only key *names* are read. Pools live in `~/.hermes/jev/routing.json` (the default for every profile); `~/.hermes/profiles/<name>/jev/routing.json` overrides it for one profile. Details in [skills/jev-model-routing](skills/jev-model-routing/SKILL.md).

## Your API key never touches the agent

`jev setup-key` opens a one-time page served only by your own computer. You paste your [TypeSafe key](https://console.typesafe.ai/settings/keys) there. It goes straight into the OS secret store (macOS Keychain, or `secret-tool` on Linux, or a 0600 file as a last resort) and, on a Hermes machine, into each profile's `.env`. The agent that ran the command sees one line: stored, verified, yes or no. Never the key, not even a prefix.

The page lives on an unguessable one-time URL, refuses requests with a foreign `Host` header (DNS rebinding), sends no referrer, logs nothing, and shuts down after one use or ten minutes. On a headless box, run `jev setup-key --tty` yourself for a hidden prompt.

**Do not paste your key into a chat.** If you already did, make a new one.

## Evidence, defaults and reporting

Start with the [workflow evidence matrix](docs/workflow-evidence.md) and
[measurement/provenance contract](docs/measurement-and-provenance.md). Deterministic checks
run locally; a Jev call must earn its cost. Preserve GUI/browser chooser requirements,
privacy gates and final verification. Report coverage and fallback cost, not only latency.
Installed feature branches, published main and already-loaded processes are different facts.

## What leaves your machine

Pre-search planning (`jev search-plan`) is local-only. A single caller plan is
returned code-first; multiple plans return `local_planning_required`. Arbitrary
plan source descriptions, candidate queries and time ranges are never sent by
this helper. The existing post-search `jev search` disclosure below is unchanged.

Jev is a cloud API, so this is spelled out rather than implied:

- **Routing**: the user's turn, redacted (emails, phones, tokens, long hex masked), capped at 2,500 characters (`ask_chars`), read as the opening and, mostly, the end. Never history, tool results, files or memory. Turns that look like they hold a secret, and any profile you list in `private_profiles`, send only coarse features: length, whether code is present, whether risk words appear.
- **Memory**: the query and up to 900 characters per passage, redacted. Your store's ids, paths and sources are replaced with `P0`, `P1`… and never sent. A passage that looks like a credential is not sent at all.
- **Choosing turns** (`jev compact-select`, or handoffs with `HANDOFF_JEV=1`): the first and last 350 characters of each turn, redacted. Turns that look sensitive are skipped. A default handoff sends Jev nothing.
- **Skills**: the turn, redacted, plus skill names and descriptions.
- **Web screening** (`/jev screen on` or `shadow`, Hermes only): each `web_search` result's title and description, and each page from `web_extract` in chunks of up to 900 characters, redacted. URLs and the query are not sent. A chunk that looks like a credential is not sent, and on a profile listed in `private_profiles` nothing is sent at all: the local pattern screen decides alone. Browser pages are never screened by this, because a logged-in page is the person's own data.
- **Search** (`jev search`): the date, the question, the queries already tried, and up to 900 characters of each shortlisted result (title, URL, snippet), redacted. Result ids stay local: Jev sees `P0`, `P1`… A result that looks like a credential is not sent, and neither is one carrying hidden instructions. A question that looks sensitive is not sent at all.
- **Social research skill**: no new request shape. Discovery ranking and final sufficiency use `jev search`, so the question, tried queries and candidate queries leave the machine only after a mandatory local gate clears them. Each all-clear social result is projected to an opaque id, a platform/evidence-level title without the account handle, its canonical public URL only when that complete URL is not person-marked, and at most 900 characters of source-grounded paraphrase and coverage tags without direct comment text, engagement counts or timestamps. The full local evidence row, screenshots and raw page data are not sent. A public URL whose path, slug or query identifies an account or person is person-marked. If the question, queries or any candidate field are private, person-marked or sensitive, the whole call is skipped; the ledger stays local and intact while selection uses only the locally screened head of the original order. Jev unavailability takes that same fail-open path and never restores a locally rejected entry.
- **Mailbox sorting** (`jev mail`): the subject and up to 2,500 characters of the body, redacted; the sender's **domain** (never the mailbox); a local class read off the address alone (**automated** for a mailbox that cannot receive a reply, **role** for a shared one a team reads, **list**, or **person**); the message's timestamp, and only the timestamp — a `Received:` header is reduced to the date it carries, because the rest of it is the recipient's address and the internal IP of every hop; whether the mail carries a real `List-Unsubscribe` header, and separately whether the body merely mentions unsubscribing; and whether you have replied in the thread. Mail is **decoded before it is screened** — quoted-printable, percent-encoding, HTML entities and base64 runs — because a newsletter footer carries your own address percent-encoded in the unsubscribe link and base64'd in the tracking link, and a plain-text redactor sees neither. Query strings are stripped from URLs for the same reason. A message that looks like it holds a secret is not sent at all, and the check runs on the decoded text, so a base64 MIME body cannot carry a key past it. What redaction does **not** remove: a person's display name (`Jane Vale <[email]>`) is sent as written. The body is also screened for text aimed at an agent; a hit is **flagged** on the result and never filed away, because one sentence in a body would otherwise be the most useful thing an attacker could reach here.
- **Computer and browser use**: the goal, short element labels, and your action descriptions. Never screenshots, page text or field values. A goal or label that looks sensitive is refused before sending.
- **Vision shadow, cloud half** (`/jev vision_cloud shadow`, Hermes only, off by default): the **picture** a `vision_analyze` call looked at, and its question, redacted. This switch-controlled shadow sends images, and a picture cannot be reliably redacted, so it has its own switch, separate from the local `/jev vision shadow` (which never sends anything), and its own kill switch `VISION_CLOUD_OFF`. A question that looks sensitive is not sent. Calls are sampled (`vision_sample`, default 0.25) and capped per day (`vision_daily_max`, default 40). The log holds ids, hashes and answer classes, never the picture, path or question. See [docs/images.md](docs/images.md).
- **Explicit image callers and video triage**: authorized synthetic/public frames and task requirements can be sent by the image-action demo or default video-QA helper independently of the general cloud-vision shadow switch. The switch is not a global egress firewall. Unknown/private/customer media stays local; generated media can still be private or license-restricted. No label, account data or private project path belongs in these requests. Logs contain hashes and metered metadata, not pixels/state/question text. See [video QA](docs/video-qa.md).
- **Decision policies** (`jev decide`, `jev batch`, and the plugin's opt-in `/jev gate shadow` and `/jev decide_tools on`): only the state fields the policy names, each redacted and capped at 1,500 characters. A state that looks like it holds a secret is not sent. The `facts` your code hands in are never sent, and a decision a pre-rule makes from them sends nothing at all. Lanes send the task text (redacted, capped at 3,000 characters) and, per loop step, a diff stat and the last lines of each check you ran; never a whole log, a file or a path outside the diff stat. The command gate sends the tool name, the command with shell comments stripped (up to 2,000 characters), the pattern keys your host already flagged and the *kind* of folder it runs in (home, repo, scratch…), never the path. It never sends the agent's own description of the command. Your own approval policy text (`approvals.smart_policy`), when set, goes in the question as trusted instructions.

Logs hold decisions only (tier, model, confidence, latency). Never prompt text.

One thing to be plain about: in the default `redacted-text` mode, routing sends the turn itself, redacted. The plugin also tells your agent never to send Jev customer data — and on an automatically routed turn the agent has no say in that, because routing happens before it acts. If a profile handles data that must not leave the machine, put it in `private_profiles`, which sends only coarse features (length, code present, risk words) and never the text.

## Everything fails open

No key, timeout, rate limit, malformed reply, low confidence: routing keeps your current model, memory returns the original list, compaction drops nothing, skill selection suggests nothing, search returns the screened head of your list with the decision marked `unknown`, and computer use returns `reobserve`. A Jev outage costs you at most the time budget (2.5 s for routing) and never blocks a turn.

Safety rails that do not depend on Jev being right:

- Risk words (production, delete, migration, security, payment, legal…) never route to the cheapest tier.
- A large context never switches to a cheaper model mid-session.
- A transcript turn is only dropped on a confident answer.
- Jev can only ever return an action id you put in the table.

## Layout

```
jevkit/            the library and the `jev` command (stdlib only)
skills/            seventeen SKILL.md skills, agent-agnostic
hermes/plugin/     the Hermes plugin
router-dashboard/  the model routing page (`jev dashboard`)
install.py         installer / uninstaller
tests/             offline tests, every Jev reply faked
scripts/           the release gate, the demo home, and a nightly report on open PRs and issues
evals/             measurements you can rerun on your own sessions
docs/              integration notes and hard-won operational lessons
```

| Doc | Read it when |
|---|---|
| [turning-a-jev-feature-on.md](docs/turning-a-jev-feature-on.md) | **Before you enable anything.** Shadow mode, silent defaults, why a quiet log proves nothing, and bounding by the clock rather than the count. |
| [using-jev-in-a-hermes-fleet.md](docs/using-jev-in-a-hermes-fleet.md) | Running Jev across more than one agent: the never-bypass rule, why fail-open is not a bypass, which decisions Jev owns, the thresholds that must not drift, and where a fleet's own facts belong. |
| [writing-a-jev-question.md](docs/writing-a-jev-question.md) | Before you write a state or a question. The measured finding that one sentence about what is *required* versus merely *preferred* doubled accuracy, and how to phrase each of the three shapes. |
| [lanes.md](docs/lanes.md) | The smallest model that still gets it right: `jev lane classify` picks the first lane, `jev lane step` decides continue / retry / verify / escalate / complete with tests, compilers and `git diff` first, the Claude Code lane subagents, the Hermes Kanban shadow switch, and what one fleet's history measured. |
| [shadow-to-live.md](docs/shadow-to-live.md) | Handing a small agent decision (a command check, a cron wake, a retry, a block, an owner) to Jev: policies as data, code-first pre-rules, `jev batch` backtests on your own history, and the `jev shadow report` that says PASS or FAIL and how to tune. |
| [measuring-a-router.md](docs/measuring-a-router.md) | Replaying routing against your own traffic before you trust the savings. |
| [agent-output-guardrails.md](docs/agent-output-guardrails.md) | Design note for checking draft claims against vetted evidence; privacy boundaries and limitations, not an installed delivery gate. |
| [search-loop.md](docs/search-loop.md) | Running a search as a loop: which results to open, when to stop, and how to write candidate queries so Jev can pick one. |
| [wiring-triage-into-a-live-pipeline.md](docs/wiring-triage-into-a-live-pipeline.md) | Adding classification to something already carrying real traffic. |
| [hermes-compaction.md](docs/hermes-compaction.md) | Handoffs on Hermes: what we measured, what ships, and the two search calls that make a handoff enough. |
| [response-caches.md](docs/response-caches.md) | Before you put a response cache in front of an agent. Why it does little for a Jev loop, and the plan cache we built instead. |
| [evals/compaction](evals/compaction/README.md) | Measuring handoffs on your own sessions. |

The tests are offline and every Jev reply is faked, so they are safe to run anywhere:

```bash
python3 -m unittest discover -s tests
```

## License

MIT ([LICENSE](LICENSE)). Work ported or borrowed from other MIT projects is listed in [NOTICE](NOTICE), with their copyright notices: [fazlerocks/jevmail](https://github.com/fazlerocks/jevmail) (the mailbox lanes), [savka777/jev-use](https://github.com/savka777/jev-use) (plan-once) and [rohanarun/computer-use-cache](https://github.com/rohanarun/computer-use-cache) (two cache ideas). The optional browser runner wraps [browser-use/jev-ultrafast](https://github.com/browser-use/jev-ultrafast) (MIT), which is not bundled.

Jev and TypeSafe are products of TypeSafe AI; this project is independent.

Contributions are welcome and keep their author in the git history. People whose work is in a release are named in [CHANGELOG.md](CHANGELOG.md).

## Star history

[![GitHub star history for Hermes Jev Skills](https://api.star-history.com/svg?repos=kerpopule/hermes-jev-skills&type=Date)](https://www.star-history.com/#kerpopule/hermes-jev-skills&Date)
