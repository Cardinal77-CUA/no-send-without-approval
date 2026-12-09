"""A second, independent version of the rule written with plain flags
(no DFA). Tests compare the DFA against this on every string up to a
fixed length, which is an exhaustive check for those lengths."""


def follows_rule(symbols):
    draft_waiting = False
    approved = False
    for s in symbols:
        if s == "draft":
            draft_waiting, approved = True, False
        elif s == "approve":
            if not draft_waiting:
                return False      # approve with no draft waiting
            approved = True
        elif s == "send":
            if not approved:
                return False      # send without approval of latest draft
            draft_waiting, approved = False, False   # approval used up
    return True
