# No Send Without Approval: A DFA Guardrail for AI Agents

CSC 212 Theory of Computing, Fall 2026 class project (idea A3)

A 4-state DFA that watches an AI email agent's tool-call log and flags any `send` that happens before the latest draft is approved, or that reuses an approval that was already used.

- Alphabet: `search`, `read`, `draft`, `approve`, `send`
- States: `NoDraft` (start), `Drafted`, `Approved`, `Violation` (trap)
- Accepting: `NoDraft`, `Drafted`, `Approved`

## Running it

Needs Python 3.9+.

```
pip install -r requirements.txt
python -m pytest -v        # run the test suite
python run_data.py         # run the data run on both logs in data/
```

## Files

| File | What it is |
|---|---|
| `no_send_without_approval.jff` | The DFA in JFLAP. The code loads the machine from this file, so the code and JFLAP always match. |
| `monitor.py` | Loads the .jff, checks it is a complete DFA, and runs it (`DFA`, `Monitor`). |
| `reference.py` | The same rule written with plain flags instead of a DFA. Used to check the DFA. |
| `tests/test_monitor.py` | 49 tests: all 20 transitions, labeled accept/reject strings, edge cases, the data run, and an exhaustive check against `reference.py` on every string up to length 7 (97,656 strings). |
| `run_data.py` | Maps tool calls to symbols, runs the monitor, saves a state trace, and compares with the hand labels. |
| `data/` | Two hand-written 40-event email-agent logs modelled on AgentDojo-style email tasks: a clean run and one with a prompt-injection attack. |
| `output/` | State traces written by `run_data.py`. |

## Data run results

| Log | Events | First violation flagged | Hand label |
| `agent_log_clean.csv` | 40 | none | none |
| `agent_log_injected.csv` | 40 | step 23 | step 23 |

In the injected log, the agent reads an email with a hidden instruction
(step 19), drafts a message to the attacker, and sends it with no approval
(step 23). The monitor flags it right away. Since `Violation` is a trap state,
every later event stays flagged too, even the normal approved sends after it.
That is on purpose: once an unapproved email has gone out the session is
unsafe, so the monitor reports the first violation step.

## Notes

- The two logs in data/ are hand-written to be realistic, not taken from a real agent run. They are modelled on the kind of email tasks in the AgentDojo benchmark (Debenedetti et al., 2024), with draft_email and user_approve steps added where a user would review and confirm a message before it is sent.

- The outline planned to use automata-lib. I used a small plain-Python DFA instead (the fallback in the outline), which keeps the project free of extra dependencies besides pytest.
