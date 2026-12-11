# Agile 2-Week Implementation Plan — Multi-Agent Paper Trading System

Dec 11, 2026 · @Kamlesh Tayade

## Summary

The v2 system can be built in 10 working days, Mon 14 Dec to Mon 28 Dec 2026, as 2 five-day sprints with 7 releases. Every release runs end to end and passes its own tests. From Day 5 the system paper-trades every market day, so later releases go out into a live, running system. Days 0–7 run entirely on your local Mac; from Day 8 (Wed 23 Dec) the same containers move to a sandbox environment and the Dhan Sandbox mirror comes on.

This is a steep cut from the earlier 26-day estimate, and it holds only with three conditions:

- **One strategy shape drives the build.** UC-01 (EMA 5/21 + RSI 50, ATM call, 4% target) is the first spec. The DSL, rules engine and paper broker are built for what it needs, then widened.
- **Claude Code writes most of the code.** You review, test and decide. Each day has a small, testable target, not a component to finish.
- **Three items are cut or moved out of the two weeks** (Section "Scope cuts"): the web UI is FastAPI docs only, the A1 eval set is 20 prompts instead of 50, and the 4–6 week paper soak runs after Day 10.

By the end of Day 10 you will have all 5 agents, the 4 MCP servers, the onboarding flow from prompt to locked spec, the backtest harness, NAT tracing and evals, and about 5 sessions of paper trading on record, the last 3 on the sandbox server with every order mirrored to the Dhan Sandbox.

## Assumptions, calendar and done rules

The plan assumes one engineer (you) working full time with Claude Code, about 9 focused hours a day. Two people would add slack, not cut days.

| Item | Assumption |
| --- | --- |
| Team | 1 engineer + Claude Code; you act as product owner and reviewer |
| Days 0–7: local | All coding and testing on your Mac: docker compose (Docker Desktop or OrbStack) with Postgres, LiteLLM, Phoenix, the 4 MCP servers and the agent runtime |
| Day 8 on: sandbox | The same images on a cloud VM with a static IP, plus the Dhan Sandbox credentials; the Mac stays the dev box |
| Day 0 | Fri 11 Dec (today): Dhan accounts and keys, Mac toolchain, repo only |
| Sprint 1 | Days 1–5, Mon 14 Dec – Fri 18 Dec |
| Sprint 2 | Days 6–10, Mon 21 Dec – Mon 28 Dec (Fri 25 Dec is skipped) |
| Weekends | 12–13 Dec, 19–20 Dec and the Christmas break 25–27 Dec are buffer, plus unattended data downloads |
| Market days | All 10 working days are NSE trading days; Christmas (Fri 25 Dec) is an NSE holiday and falls between Day 9 and Day 10 ([NSE holidays 2026](https://cleartax.in/s/nse-holidays-2026)) |
| Live tests | Anything that needs live quotes is scheduled 09:15–15:30 IST |
| Mac uptime (Days 5–7) | Scheduled sessions run on the Mac, so it stays awake and online 08:30–16:30 (`caffeinate` or Energy settings, power connected) |
| First strategy | UC-01 on NIFTY options, Rs 5,00,000 virtual capital |

### Release rules

- A release is a git tag that deploys with one `docker compose up`: on your Mac for R0–R3, on the sandbox server from R4.
- It ends with a 15-minute demo that you run yourself, written as a script in `docs/demos/Rn.md`.
- It is tested at three levels: unit, contract (MCP tools against recorded fixtures) and one end-to-end scenario.
- Each release has one feature flag. If it fails its gate, the flag stays off and the previous release keeps running.
- No release may weaken a safety rule: A4 must always gate A5, fail-closed is the default, and there is no live order tool anywhere.

### Definition of done (every story)

- [ ] Code merged to main with CI green (ruff, pytest, contract tests)
- [ ] New behaviour covered by at least one test that fails without it
- [ ] Every decision path writes a reason code to the decision log
- [ ] Demo script updated and run once in the release's environment (Mac or sandbox)
- [ ] No secret in git; new credentials stored in sops

## Release roadmap

Seven releases build on each other: each adds one capability to a system that already runs. R2 is the first turning point: from Day 5 a hand-written UC-01 spec paper-trades on its own every market day, on your Mac. R4 is the second: on Day 8 the system moves to the sandbox server and every paper order is mirrored to the Dhan Sandbox.

&#91;embedded content: release timeline · 7 releases over 2 sprints\]

Weekends (12–13 Dec, 19–20 Dec) and the Christmas break (25–27 Dec) carry no planned work; they absorb slips and run long downloads and backtests.

| Release | Day (date) | Where it runs | What works after it | Demo you run | Test gate to tag it |
| --- | --- | --- | --- | --- | --- |
| R0 Walking skeleton | Day 1 (Mon 14 Dec) | Mac | The graph runs end to end through NAT: 5 stub agents, a live NIFTY quote from dhan-data MCP, a NO\_TRADE in Postgres, a trace in local Phoenix | `nat run` prints a snapshot and a reason code; the row and its trace are visible | CI green; smoke test passes on the Mac |
| R1 Paper broker | Day 3 (Wed 16 Dec) | Mac | A5 places, fills, exits and settles paper orders on live quotes, with fees and capital sleeves | During market hours: buy and sell 1 lot of a NIFTY ATM CE from the CLI; the ledger reconciles | Ledger property tests; fill-rule tests AT5–AT7; duplicate-order test |
| R2 Deterministic trader | Day 5 (Fri 18 Dec) | Mac | A2, A3 rules engine and A4 run from a hand-written UC-01 spec; the scheduler fires the scan, W1, W2, W3 and EOD | A full scheduled session runs unattended on the Mac; EOD report arrives | AT1–AT4, AT8–AT11; kill switch flattens in under 5 s |
| R3 Prompt to spec | Day 7 (Tue 22 Dec) | Mac | A1 compiles a prompt, asks clarifying questions, explains back, waits for approval, then locks and enrols the spec | Paste the UC-01 prompt, answer the questions, approve; the new spec hash replaces the hand-written one | A1 eval set (20 prompts): ≥ 90% field match on clear prompts, 100% of impossible ones refused |
| R4 Sandbox deployment | Day 8 (Wed 23 Dec) | Sandbox server | Same images on the static-IP VM; secrets from sops; dhan-sandbox MCP mirrors every paper order; the Mac drops to dev only | The Wednesday session runs on the server; each paper order shows a matching Dhan Sandbox response | Contract tests pass against the live Dhan Sandbox; server and Mac give identical decisions on a replay of 21–22 Dec |
| R5 Backtest & evals | Day 9 (Thu 24 Dec) | Sandbox server | The same graph replays history; BT1 and BT2 run on schedule; onboarding includes a smoke backtest; `nat eval` runs in CI | 1-year UC-01 backtest report, plus V1 and V2 side by side | AT12: backtest and paper give the same signals on the same days; an eval regression fails CI |
| R6 Paper-ready | Day 10 (Mon 28 Dec) | Sandbox server | Profiler baseline, Telegram alerts, chaos-tested resume, token refresh, backups, runbook | Kill the agent container mid-W1; it resumes with no duplicate order; a forced alert lands | Chaos test passes; the Thu 24 and Mon 28 Dec sessions ran on the server with no manual help |

## Sprint 1 — from skeleton to a trader that runs itself

Sprint goal: by Fri 18 Dec, a hand-written UC-01 spec paper-trades a full session unattended, with risk limits and a kill switch. Releases R0, R1 and R2, all built and tested on your Mac.

| Day | Date | Morning (before 09:15 + market hours) | Afternoon / evening | Target at day end | Check before you stop |
| --- | --- | --- | --- | --- | --- |
| 0 | Fri 11 Dec (today) | Dhan data plan and access token; Sandbox client id (needed on Day 8); Anthropic key in LiteLLM | Mac toolchain: Docker Desktop or OrbStack, uv, ruff, pytest, pre-commit; sops/age; GitHub Actions CI; docker compose with Postgres, LiteLLM, Phoenix | Everything needed for Day 1 runs on the Mac | `docker compose up` is healthy on the Mac; LiteLLM answers one Claude call |
| — | Sat–Sun 12–13 Dec | Buffer for any Day 0 setup slip | — | — | Mac stack still healthy |
| 1 | Mon 14 Dec | **dhan-data MCP**: get\_ltp, get\_quote, get\_daily\_bars, resolve\_instrument; record fixtures live | **RunState + 5 stub agents + supervisor**; wrap with NAT `langgraph_wrapper`; decision-log table; OTel to local Phoenix | **R0 tagged** | `nat run` writes a NO\_TRADE row with a live quote attached, and its trace shows in Phoenix |
| 2 | Tue 15 Dec | **paper-broker MCP**: order state machine, idempotent client\_order\_id, Postgres event tables | Fill rules (marketable limit, trade-through, pessimistic SL), option fee table, capital sleeves | Paper broker works on fixtures | Property tests: cash never negative, fills ≤ order qty, replay gives the same balances |
| 3 | Wed 16 Dec | Live test in market hours: CLI buys and sells 1 lot of a NIFTY ATM CE through A5 | **A5** for real: place, resting target, stop, mark-to-market, EOD flatten, daily report | **R1 tagged** | Ledger matches the fills to the rupee; same order sent twice gives one fill |
| 4 | Thu 17 Dec | **A2**: daily-bar loader (T−1 aware), EMA, RSI (Wilder), option-chain snapshot, ATM and expiry pick; **events MCP** (holidays, expiries, RBI dates) | **Rules engine (A3)** over the spec DSL; hand-write the UC-01 spec JSON; golden tests vs a pandas reference notebook | Signals compute correctly | AT1–AT4 pass; indicators match the notebook to 4 decimals |
| 5 | Fri 18 Dec | **A4**: premium-at-risk sizing, caps, daily loss, kill switch; wire A2→A3→A4→A5 with conditional edges and the checkpointer | **Scheduler** (scan 08:45, W1 09:30, W2 12:30, W3 15:05, EOD 16:00) as a launchd job on the Mac; sprint review + retro | **R2 tagged**; paper trading on the Mac starts Mon 21 Dec | AT8–AT11 pass; kill switch flattens a position in under 5 s; Mac set to stay awake 08:30–16:30 |
| — | Sat–Sun 19–20 Dec | Buffer for any Sprint 1 slip | Start the expired-options download for R5 on the Mac (runs unattended) | — | Download job is running |

If Day 2 slips, keep the trade-through rule and the pessimistic stop. Those two make the paper results honest; partial fills can wait.

## Sprint 2 — from a fixed spec to the full system

Sprint goal: by Mon 28 Dec, any strategy prompt becomes a backtested, approved spec, and every trade can be traced and evaluated. Releases R3 to R6. Days 6–7 stay on the Mac; Days 8–10 run on the sandbox server, with the Mac as the dev box only. The R2 trader keeps paper-trading every morning throughout, so check its EOD report first each day.

| Day | Date | Morning (before 09:15 + market hours) | Afternoon / evening | Target at day end | Check before you stop |
| --- | --- | --- | --- | --- | --- |
| 6 | Mon 21 Dec (Mac) | Read Friday's EOD report; publish the StrategySpec JSON schema; **A1 compile** with Claude structured output | **A1 validate** (Pydantic + lint: instrument resolves, SL present, lot affordable) and **explain-back** with break-even win rate | A1 drafts and checks a spec | UC-01 prompt compiles with 4 blocking findings, exactly as in the use case |
| 7 | Tue 22 Dec (Mac) | Clarification loop with `interrupt()`; **control API** (FastAPI): submit, answer, approve or reject, start/stop, kill | Spec hashing, versioning and enrolment; 20-prompt A1 eval set; write the deploy script and server compose override, dry-run it locally | **R3 tagged** | Approved UC-01 v2 replaces the hand-written spec with no restart; eval targets met; deploy dry-run passes |
| 8 | Wed 23 Dec (sandbox) | Before 09:15: provision the VM, register its static IP with Dhan, load sops secrets, `docker compose up`; move the scheduler from the Mac to the server | **dhan-sandbox MCP** mirror for place, status and cancel; contract tests against the live Dhan Sandbox; replay 21–22 Dec on server and Mac | **R4 tagged**; the Wednesday session runs on the server | Server and Mac decisions match on the replay; every paper order has a Dhan Sandbox response stored beside it |
| 9 | Thu 24 Dec (sandbox) | Copy the expired-options data to the server (overnight after Day 8); **Backtest clock** and simulated fill source; expired-options loader with fixed-strike rebuild | BT1 (07:40) and BT2 (20:00) jobs; smoke backtest inside onboarding; `nat eval` suites for A1 and A3 in CI | **R5 tagged** | AT12 passes on 21–24 Dec; a forced eval regression fails CI |
| — | Fri–Sun 25–27 Dec (Christmas, NSE closed) | Buffer for any Day 8–9 slip | Long backtests (2 years, V0–V6) run on the server unattended | — | Reports saved on the server |
| 10 | Mon 28 Dec (sandbox) | Chaos test: kill containers during W1 and W2; NAT profiler baseline; daily token-refresh job; nightly Postgres backup | Telegram alerts (no snapshot, token expiry, breaker, kill); runbook; sprint review, retro and soak plan | **R6 tagged**; 4–6 week soak begins on the server | No duplicate order after the crash; the Thu 24 and Mon 28 Dec sessions ran on the server with no manual help |

Day 8 carries the most risk in Sprint 2 because it combines a first deployment with a live session. Do the server setup before 09:15, and keep the Mac scheduler armed until the server's 09:30 W1 completes. If the server is not healthy by 09:25, let the Mac run Wednesday's session and deploy after 15:30.

On Day 7, if the clarification loop is not stable by mid-afternoon, tag R3 with approval-only (no questions) and finish the loop over the 25–27 Dec break.

## Daily rhythm, Claude Code and testing

Each day runs on one fixed loop, set around market hours so live tests happen while quotes are live.

| Time (IST) | Activity |
| --- | --- |
| 08:00–08:15 | Plan: read yesterday's EOD report and CI; pick the day's 2–3 stories; write their acceptance tests first |
| 08:15–09:15 | Claude Code builds story 1 against those tests |
| 09:15–12:30 | Market hours: live checks (quotes, paper fills, scheduled windows), then story 1 finish |
| 13:30–17:30 | Stories 2–3; refactor; contract fixtures |
| 17:30–18:00 | Run the demo script on the VPS; tag a release if one is due; write tomorrow's top story |

### Working with Claude Code

- Keep a `CLAUDE.md` in the repo with the safety rules, the module map and the test commands, so every session starts with the same constraints.
- Install the DhanHQ skill; Claude Code reads its helpers instead of guessing SDK constants.
- One story per session: give Claude Code the failing test and the interface, and ask for the smallest change that turns it green.
- Review every diff that touches A4, A5 or the paper broker yourself. Those three hold money logic, even when the money is virtual.

### Test pyramid and CI

| Level | What | When it runs | Count by Day 10 |
| --- | --- | --- | --- |
| Unit | Indicators, rules engine, sizing, fill rules, fees | Every push | \~150 |
| Property | Ledger invariants, idempotency, replay | Every push | \~10 |
| Contract | Each MCP tool against recorded Dhan fixtures; from Day 8 also against the live Dhan Sandbox | Every push | \~25 |
| Scenario | AT1–AT12 from UC-01 on a simulated clock | Every push | 12 |
| Eval | `nat eval` on A1 prompts and A3 snapshots | Every merge to main | 2 suites |
| Live smoke | One quote + one paper order in market hours | 09:20 daily, from Day 3 | 1 |

The counts are targets to aim for, not acceptance criteria. The gates in the roadmap table decide whether a release ships.

## Scope cuts, risks and what comes after

The two weeks fit because three things are cut and one is moved past Day 10. Nothing that makes paper results trustworthy is cut.

| Cut or moved | Instead, in the two weeks | When it comes back |
| --- | --- | --- |
| Web UI (Streamlit) | FastAPI's built-in docs page as the control panel | Week 3–4, if wanted |
| A1 eval set of 50 prompts | 20 prompts: clear, ambiguous, impossible, adversarial | Grows by 5 a week |
| LangSmith and Phoenix both | Phoenix only (self-hosted, local first, then on the server) | Only if needed |
| 4–6 week paper soak | Starts Day 10 on the server; about 5 sessions already on record (2 on the Mac, 3 on the server) | Weeks 3–8 |

### Risks to the date

| Risk | Early sign | Fallback |
| --- | --- | --- |
| Dhan token or data-plan setup slips | Day 0 not done by evening | Build Day 1 against recorded fixtures; switch to live on Day 2 |
| Mac sleeps, updates or loses network during a session (Days 5–7) | A missed window in the EOD report | `caffeinate` + power connected; turn off auto-updates for the fortnight; missed windows log STALE\_DATA, never a late trade |
| Mac-only differences (Apple Silicon images, local paths, timezone) | Server replay differs from Mac on Day 8 | Build multi-arch images from Day 1; pin TZ=Asia/Kolkata in every container; keep paths in config, not code |
| VM, static-IP registration or Dhan Sandbox access slips on Day 8 | Server not healthy by 09:25 | The Mac runs Wednesday's session; deploy after 15:30; R4 tags Thursday (Day 9) morning |
| Expired-options data is thinner than expected | Weekend download shows gaps | R5 backtests on the signal only, with modelled premiums; flag it in the report |
| NAT `langgraph_wrapper` does not suit the graph | R0 cannot run through `nat run` | Run plain LangGraph, keep NAT for eval and profiling only; retry the wrapper in week 3 |
| A1 clarification loop is unstable | Day 7 midday | Tag R3 with approval-only; finish the loop over the 25–27 Dec break |
| Fatigue: ten 9-hour days | Two missed day targets in a row | Use the weekend buffer; drop R6 alerts to email; never drop tests |

### Backlog after Day 10

- [ ] Dhan Sandbox contract tests for every order type, beyond the ones UC-01 uses
- [ ] Strategy variants V3–V6 from UC-01 as their own specs
- [ ] Partial fills and depth-walk in the paper broker
- [ ] Second strategy type (MCX crude, intraday) to widen the DSL
- [ ] Go / no-go review at the end of the soak
