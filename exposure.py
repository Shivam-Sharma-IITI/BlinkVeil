"""Connect clues across appearances without returning OCR text."""
from collections import defaultdict
from context_model import words


def links(groups, masks):
    """Use matches across different timestamps. Never infer a real identity."""
    seen = defaultdict(list)
    for item in masks:
        seen[item["group"]].append(item["first"])
    identities = defaultdict(list)
    for (kind, value), group in groups.items():
        if group in seen:
            identities[kind].append((words(value), group))
    results = []
    for (kind, value), group in groups.items():
        if kind != "email" or group not in seen:
            continue
        handle, _, domain = value.casefold().partition("@")
        alias = words(handle.split("+")[0])
        hosts = [words(part) for part in domain.split(".")[:-1]]
        # With short, shared names and common inboxes the match is too weak.
        if alias in {"info", "hello", "team", "support", "sales", "admin", "contact"}:
            continue
        for term, peer in identities["person"]:
            if len(alias) >= 4 and term.startswith(alias) and any(
                    abs(a-b) >= 12 for a in seen[group] for b in seen[peer]):
                results.append({"rule": "name-email", "groups": [peer, group]})
        for term, peer in identities["organization"]:
            if len(term) >= 4 and term in hosts and any(
                    abs(a-b) >= 12 for a in seen[group] for b in seen[peer]):
                results.append({"rule": "work-email", "groups": [peer, group]})
        if len(results) >= 100:
            break
    return results[:100]
