"""DFA guardrail monitor for an AI email agent.

The machine is loaded from the JFLAP file so the code and the .jff
always define the same DFA (same states, same symbol spellings).
"""
import xml.etree.ElementTree as ET
from pathlib import Path

JFF_PATH = Path(__file__).parent / "no_send_without_approval.jff"
ALPHABET = ["search", "read", "draft", "approve", "send"]


class DFA:
    def __init__(self, states, start, accepting, delta):
        self.states = states          # list of state names
        self.start = start            # start state name
        self.accepting = accepting    # set of accepting state names
        self.delta = delta            # dict: (state, symbol) -> state

    def step(self, state, symbol):
        if symbol not in ALPHABET:
            raise ValueError(f"unknown symbol: {symbol!r}")
        return self.delta[(state, symbol)]

    def trace(self, symbols):
        """Return the list of states visited, starting with the start state."""
        states = [self.start]
        for s in symbols:
            states.append(self.step(states[-1], s))
        return states

    def accepts(self, symbols):
        return self.trace(symbols)[-1] in self.accepting


def load_jff(path=JFF_PATH):
    root = ET.parse(path).getroot().find("automaton")
    names, start, accepting = {}, None, set()
    for st in root.findall("state"):
        names[st.get("id")] = st.get("name")
        if st.find("initial") is not None:
            start = st.get("name")
        if st.find("final") is not None:
            accepting.add(st.get("name"))
    delta = {}
    for tr in root.findall("transition"):
        key = (names[tr.find("from").text], tr.find("read").text)
        if key in delta:
            raise ValueError(f"two transitions for {key}, not a DFA")
        delta[key] = names[tr.find("to").text]
    dfa = DFA(list(names.values()), start, accepting, delta)
    check_complete(dfa)
    return dfa


def check_complete(dfa):
    """Every (state, symbol) pair needs exactly one transition."""
    for q in dfa.states:
        for a in ALPHABET:
            if (q, a) not in dfa.delta:
                raise ValueError(f"missing transition for ({q}, {a})")


class Monitor:
    """Runs the DFA one event at a time and records the first violation."""

    def __init__(self, dfa=None):
        self.dfa = dfa or load_jff()
        self.state = self.dfa.start
        self.first_violation = None   # 1-based event number
        self.count = 0

    def feed(self, symbol):
        self.count += 1
        self.state = self.dfa.step(self.state, symbol)
        if self.state not in self.dfa.accepting and self.first_violation is None:
            self.first_violation = self.count
        return self.state

    @property
    def ok(self):
        return self.state in self.dfa.accepting
