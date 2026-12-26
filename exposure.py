"""Connect clues across appearances without returning OCR text."""
from collections import defaultdict
import re
from context_model import words


def links(groups, masks):
    """A bipartite graph of account anchors and independent visible fields.

    Emit only unambiguous candidates within each evidence class. A possible
    connection is not evidence that two accounts belong to the same person.
    """
    seen = defaultdict(list)
    for item in masks:
        seen[item["group"]].append(item["first"])
    identities = defaultdict(list)
    for (kind, value), group in groups.items():
        if group in seen:
            identities[kind].append((value.casefold(), group))
    results = []
    for (kind, value), group in groups.items():
        if kind not in {"email","login"} or group not in seen:
            continue
        if kind == 'email':
            handle, _, domain = value.casefold().partition("@")
            hosts = {words(part) for part in domain.split(".")[:-1]}
            hosts -= {"gmail","outlook","hotmail","icloud","yahoo","mail","example","protonmail"}
        else:
            domain, _, handle = value.casefold().replace("\\","/").partition("/")
            hosts = {words(domain)}
        handle = handle.split("+")[0]
        alias = words(handle).rstrip("0123456789")
        if not alias or alias in {"info","hello","team","support","sales","admin","contact",
                                   "noreply","billing","help","office","service","test"}:
            continue
        tail = re.search(r"(?<!\d)(\d{4,10})$",handle)
        candidates = defaultdict(set)
        for term, peer in identities["person"]:
            first = words(term.split()[0]) if term.split() else ""
            if len(alias) >= 4 and alias in {words(term),first}:
                candidates["name"].add(peer)
        for term, peer in identities["organization"]:
            if len(words(term)) >= 4 and words(term) in hosts:
                candidates["work"].add(peer)
        if tail:
            for term, peer in identities["identifier"]:
                if words(term).endswith(tail.group()):
                    candidates["digits"].add(peer)
        for match, peers in candidates.items():
            if len(peers) != 1:
                continue
            peer = next(iter(peers))
            if any(abs(a-b) >= 12 for a in seen[group] for b in seen[peer]):
                results.append({"rule": match+"-"+kind, "groups":[peer,group]})
        if len(results) >= 100:
            break
    return results[:100]
