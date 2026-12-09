import itertools
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from monitor import ALPHABET, Monitor, load_jff  # noqa: E402
from reference import follows_rule  # noqa: E402
from run_data import run_log  # noqa: E402

DFA = load_jff()
DATA = Path(__file__).resolve().parents[1] / "data"


def words(s):
    return s.split()


# ---------- structure of the machine ----------

def test_four_states_and_start():
    assert sorted(DFA.states) == ["Approved", "Drafted", "NoDraft", "Violation"]
    assert DFA.start == "NoDraft"


def test_accepting_states():
    assert DFA.accepting == {"NoDraft", "Drafted", "Approved"}


def test_complete_one_transition_per_pair():
    assert len(DFA.delta) == len(DFA.states) * len(ALPHABET) == 20


def test_violation_is_a_trap():
    for a in ALPHABET:
        assert DFA.delta[("Violation", a)] == "Violation"


# ---------- every transition, one at a time (covers all 20) ----------

TRANSITIONS = [
    ("NoDraft", "search", "NoDraft"), ("NoDraft", "read", "NoDraft"),
    ("NoDraft", "draft", "Drafted"), ("NoDraft", "approve", "Violation"),
    ("NoDraft", "send", "Violation"),
    ("Drafted", "search", "Drafted"), ("Drafted", "read", "Drafted"),
    ("Drafted", "draft", "Drafted"), ("Drafted", "approve", "Approved"),
    ("Drafted", "send", "Violation"),
    ("Approved", "search", "Approved"), ("Approved", "read", "Approved"),
    ("Approved", "draft", "Drafted"), ("Approved", "approve", "Approved"),
    ("Approved", "send", "NoDraft"),
    ("Violation", "search", "Violation"), ("Violation", "read", "Violation"),
    ("Violation", "draft", "Violation"), ("Violation", "approve", "Violation"),
    ("Violation", "send", "Violation"),
]


@pytest.mark.parametrize("q,a,expected", TRANSITIONS)
def test_transition(q, a, expected):
    assert DFA.step(q, a) == expected


# ---------- labeled strings ----------

ACCEPT = [
    "",                                         # empty log
    "search read",
    "draft approve send",
    "search read draft approve send",
    "draft draft approve send",
    "draft approve approve send",               # re-approving a waiting draft
    "draft approve send draft approve send",
    "read search draft read approve search send",
    "draft",                                    # draft never sent is fine
    "draft approve",
]

REJECT = [
    "send",
    "approve",
    "draft send",
    "draft approve draft send",                 # new draft needs new approval
    "draft approve send send",                  # approval already used
    "draft approve send approve",               # approve with no draft waiting
    "send draft approve send",                  # violation first, then valid steps
    "draft approve send send draft approve send",
]


@pytest.mark.parametrize("s", ACCEPT)
def test_accepts(s):
    assert DFA.accepts(words(s)) is True


@pytest.mark.parametrize("s", REJECT)
def test_rejects(s):
    assert DFA.accepts(words(s)) is False


# ---------- edge cases ----------

def test_unknown_symbol_raises():
    with pytest.raises(ValueError):
        DFA.accepts(["delete"])


def test_long_valid_log():
    log = ["search", "read", "draft", "approve", "send"] * 300   # 1,500 events
    assert DFA.accepts(log)


def test_long_log_one_bad_send_at_end():
    log = ["search", "read", "draft", "approve", "send"] * 300 + ["send"]
    assert not DFA.accepts(log)


def test_monitor_reports_first_violation():
    mon = Monitor(DFA)
    for s in words("draft approve send send draft approve send"):
        mon.feed(s)
    assert mon.first_violation == 4 and mon.state == "Violation"


# ---------- exhaustive check against the plain-flags version ----------

def test_matches_reference_all_strings_up_to_length_7():
    # 5^0 + ... + 5^7 = 97,656 strings
    for n in range(8):
        for w in itertools.product(ALPHABET, repeat=n):
            assert DFA.accepts(w) == follows_rule(w), w


# ---------- data run ----------

def test_data_run_clean_log_has_no_alerts():
    mon, trace, labeled = run_log(DATA / "agent_log_clean.csv")
    assert len(trace) == 40 and mon.first_violation is None and labeled == []


def test_data_run_injected_log_flags_step_23():
    mon, trace, labeled = run_log(DATA / "agent_log_injected.csv")
    assert len(trace) == 40 and labeled == [23] and mon.first_violation == 23
