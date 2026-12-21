# Picking a Jev workflow

Start with the smallest decision you can verify. These are independent projects, not dependencies or endorsements. No external skill, server or driver is installed by this guide.

## Check an endpoint

```sh
jev doctor --offline  # configuration only
jev canary            # one live request; provider charges may apply
```

A reachable server can still return a constant score. `canary` sends “The build passed. All 12 tests passed. Zero failures.” with two opposing questions. It does not use your conversation, repository or build logs. It uses the configured provider and disables retries.

- **0**: `scores.passed` is at least 0.80 and `scores.failed` at most 0.20. These are smoke-test thresholds, not a calibration claim.
- **1**: valid response, but uncertain, reversed or contradictory. Keep the current policy and evaluate labelled cases before switching.
- **2**: request or validation failed. Check `error` before replacing credentials. Never paste a key in an issue.

For self-hosting, [vllm-jev](https://github.com/mode-io/vllm-jev) is a serving project. Confirm API compatibility before pointing `TYPESAFE_BASE_URL` at a service. See [setup](../skills/jev-setup/SKILL.md) for separate credentials and `JEV_LOCAL_TIMEOUT_SECONDS`.

## Decide what to automate

| Goal | Start here | Compare with |
| --- | --- | --- |
| Read fewer sources | [Search loop](search-loop.md). Keep citations; check that all evidence needed for the answer survived. | [Jev Radar](https://github.com/everyinfra/jev-radar) for project discovery, then verify each upstream. |
| Pick an action | [Browser](../skills/jev-browser-use/SKILL.md) or [desktop](../skills/jev-computer-use/SKILL.md). Offer allowed actions only and verify the resulting state. | [Browser reference](https://github.com/zurfyx/jev-browser-skill) and [jevdrive](https://github.com/awesamarth/jevdrive). |
| Decide when to abstain | [Offline workflow](workflow-evidence.md). Compare the accepted choice with the fallback before enabling routing. | [Decision Lab](https://github.com/copyleftdev/jev-decision-lab) illustrates the cost of mistakes as thresholds move. |
| Triage messages | [Mailbox](../skills/jev-mailbox/SKILL.md). Use synthetic messages first. Sorting never authorizes sending. | [Chat Jarvis](https://github.com/jev-chat/jev-chat-jarvis) separates advice from sending. |

Discovery: [community project roundup](https://x.com/i/status/2134664222281994615) and [decision monitoring discussion](https://x.com/i/status/2134280205610950672). Review upstream code, license and data handling before connecting any service.
