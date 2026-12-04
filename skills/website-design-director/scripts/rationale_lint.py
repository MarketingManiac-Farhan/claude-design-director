#!/usr/bin/env python3
"""rationale_lint.py: check that a Design Rationale backs every decision with evidence.

Usage:
  python3 rationale_lint.py Brand_Design_Rationale.md [--strict] [--json]

The document follows references/rationale-template.md. Standard library only.
It checks structure and evidence, not taste: every decision must name a source,
answer the brand, niche and vision questions, and say what was rejected; every
page section must say what job it does and why it sits where it sits.

Exit codes: 0 no FAIL (and no WARN with --strict), 2 findings, 1 error.
"""
import argparse
import json
import re
import sys

REQUIRED_SECTIONS = ["brief", "research", "decisions", "page architecture", "qa record"]
DECISION_FIELDS = ["choice", "evidence", "brand", "niche", "vision", "rejected"]
TOPICS = {
    "typography": r"typ|font",
    "colour": r"colou?r|palette",
    "layout": r"layout|grid",
    "messaging": r"messag|voice|copy",
    "motion": r"motion|animat|interaction",
    "imagery": r"imag|photo|illustr",
}
VAGUE = ["modern", "clean", "premium", "sleek", "elegant", "minimal", "minimalist", "bold", "fresh",
         "professional", "timeless", "luxurious", "high-end", "stunning", "beautiful", "trendy", "cutting-edge"]
HEDGES = re.compile(r"\b(assum\w*|i think|i feel|feels like|generally|best practice|everyone knows|obviously|common sense)\b", re.I)
URL = re.compile(r"https?://[^\s)>\]]+")
REF_GROUP = re.compile(r"\[((?:R\d+)(?:\s*[,;]\s*R\d+)*)\]", re.I)
FIELD_NAMES = "|".join(DECISION_FIELDS)


def refs_in(text):
    out = []
    for m in REF_GROUP.finditer(text):
        out.extend(x.strip().upper() for x in re.split(r"[,;]", m.group(1)))
    return out


def norm(h):
    return re.sub(r"[^a-z ]", "", h.lower()).strip()


def split_sections(text):
    """Return list of (level, title, body, line). Heading-like lines inside code fences are body."""
    out = []
    lines = text.split("\n")
    cur = None
    fence = None
    for i, ln in enumerate(lines, 1):
        f = re.match(r"^\s*(```+|~~~+)", ln)
        if f:
            fence = None if fence and f.group(1)[0] == fence[0] else (fence or f.group(1))
        m = None if fence or f else re.match(r"^(#{1,4})\s+(.*?)\s*#*\s*$", ln)
        if m:
            if cur:
                out.append(cur)
            cur = [len(m.group(1)), m.group(2), [], i]
        elif cur:
            cur[2].append(ln)
    if cur:
        out.append(cur)
    return [(lv, t, "\n".join(b), ln) for lv, t, b, ln in out]


def fields(body):
    """**Field:** value pairs for the six decision fields; a value runs until the next of those fields."""
    out = {}
    pat = r"^\s*[-*]?\s*\*\*\s*(%s)\s*:?\s*\*\*\s*:?" % FIELD_NAMES
    marks = [(m.start(), m.end(), m.group(1).lower()) for m in re.finditer(pat, body, re.M | re.I)]
    for i, (st, en, name) in enumerate(marks):
        stop = marks[i + 1][0] if i + 1 < len(marks) else len(body)
        out[name] = body[en:stop].strip()
    return out


def unquote(text):
    return re.sub(r"\"[^\"]*\"|\u201c[^\u201d]*\u201d", " ", text)


class Report(object):
    def __init__(self):
        self.items = []

    def add(self, level, rule, where, detail):
        self.items.append({"level": level, "rule": rule, "where": where, "detail": detail})


def lint(text):
    rep = Report()
    secs = split_sections(text)
    tops = {}
    for lv, title, body, line in secs:
        if lv == 2:
            tops.setdefault(norm(title), (body, line))
    for req in REQUIRED_SECTIONS:
        if not any(t == req or t.startswith(req) for t in tops):
            rep.add("FAIL", "missing-section", "document", "no '## %s' section" % req.title())

    # research sources
    research_body = next((b for t, (b, _) in tops.items() if t.startswith("research")), "")
    research_full = research_body
    in_research = False
    for lv, title, body, line in secs:
        if lv == 2:
            in_research = norm(title).startswith("research")
        elif in_research:
            research_full += "\n" + body
    sources = {}
    for line in research_full.split("\n"):
        if URL.search(line):
            for r in refs_in(line):
                sources[r] = URL.search(line).group(0)
    urls = set(URL.findall(research_full))
    if research_body or research_full.strip():
        if len(urls) < 6:
            rep.add("WARN", "thin-research", "Research", "%d source URLs; the playbook asks for 6 to 10 sites in Lane A alone" % len(urls))

    # decisions
    decisions = [(t, b, ln) for lv, t, b, ln in secs if lv == 3 and re.match(r"decision\b", t, re.I)]
    if "decisions" in tops and not decisions:
        rep.add("FAIL", "no-decisions", "Decisions", "no '### Decision: ...' blocks")
    covered = set()
    for title, body, line in decisions:
        where = "line %d %s" % (line, title[:50])
        f = fields(body)
        for topic, pat in TOPICS.items():
            if re.search(pat, title, re.I):
                covered.add(topic)
        for k in DECISION_FIELDS:
            if not f.get(k):
                rep.add("FAIL", "missing-field", where, "no **%s:**" % k.title())
        ev = f.get("evidence", "")
        if ev:
            refs = refs_in(ev)
            if not URL.search(ev) and not refs:
                rep.add("FAIL", "no-source", where, "Evidence names no URL and no [R#] source")
            for r in refs:
                if r not in sources:
                    rep.add("FAIL", "unknown-source", where, "[%s] is not listed with a URL under Research" % r)
            hedge = HEDGES.search(unquote(ev))
            if hedge:
                rep.add("FAIL", "assumption", where, "Evidence leans on '%s'" % hedge.group(0))
        for k in ("choice", "brand", "niche", "vision"):
            v = f.get(k, "")
            if not v or URL.search(v) or refs_in(v):
                continue
            hits = [w for w in VAGUE if re.search(r"(?<![\w-])" + re.escape(w) + r"(?![\w-])", v, re.I)]
            if hits:
                rep.add("WARN", "vague-word", where, "%s: '%s' with no source on that line" % (k.title(), "', '".join(hits)))
        rej = f.get("rejected", "")
        if rej and len(rej.split()) < 6:
            rep.add("WARN", "thin-rejection", where, "Rejected says too little to show a real alternative was weighed")
    if decisions:
        for topic in TOPICS:
            if topic not in covered:
                rep.add("WARN", "missing-topic", "Decisions", "no decision covers %s" % topic)

    # page architecture
    arch_items = 0
    in_arch = False
    for lv, title, body, line in secs:
        if lv == 2:
            in_arch = norm(title).startswith("page architecture")
            if not in_arch:
                continue
        if not in_arch:
            continue
        for m in re.finditer(r"^\s*\d+\.\s+(.*(?:\n(?!\s*\d+\.\s|\s*#).*)*)", body, re.M):
            item = m.group(1)
            arch_items += 1
            name = re.sub(r"\*", "", item.split(":")[0])[:40]
            for need, label in ((r"\bjob\**\s*:", "Job:"), (r"\bwhy here\**\s*:", "Why here:")):
                if not re.search(need, item, re.I):
                    rep.add("FAIL", "section-unjustified", "Page architecture, %s" % name.strip(), "no %s" % label)
    if any(t.startswith("page architecture") for t in tops) and arch_items == 0:
        rep.add("FAIL", "no-sections", "Page architecture", "no numbered sections")

    if "decisions" in tops and not any(t.startswith("concept") for t in tops):
        rep.add("WARN", "no-concept", "document", "no '## Concept' line for the decisions to trace back to")
    if "decisions" in tops and not any(re.match(r"direction b\b", t, re.I) for lv, t, b, ln in secs if lv in (2, 3)):
        rep.add("WARN", "one-direction", "document", "no 'Direction B' section: show the direction you did not choose and why")
    qa = None
    in_qa = False
    for lv, title, body, line in secs:
        if lv <= 2:
            in_qa = lv == 2 and norm(title).startswith("qa record")
            if in_qa:
                qa = body
            continue
        if in_qa:
            qa += "\n" + title + "\n" + body
    if qa is not None and not re.search(r"contrast", qa + next((b for t, (b, _) in tops.items() if t.startswith("decisions")), ""), re.I):
        rep.add("WARN", "no-contrast-check", "QA record", "no contrast ratios recorded for the text and background pairs")
    if qa is not None and "slop_check" not in qa:
        rep.add("WARN", "qa-missing-scan", "QA record", "no slop_check result pasted")
    if qa is not None:
        slop = re.findall(r"\b(\d+) FAIL, \d+ WARN, \d+ INFO\b", qa)
        lint_runs = re.findall(r"\b(\d+) FAIL, \d+ WARN\b(?!, \d+ INFO)", qa)
        last = [x[-1] for x in (slop, lint_runs) if x]
        if not last:
            generic = re.findall(r"\b(\d+) FAIL\b", qa)
            last = generic[-1:]
        bad = [x for x in last if int(x) > 0]
        if bad:
            rep.add("FAIL", "qa-not-clean", "QA record", "the last pasted run still shows %s FAIL" % bad[0])
    return rep


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(description="Check that a Design Rationale backs every decision with evidence.")
    ap.add_argument("file")
    ap.add_argument("--strict", action="store_true", help="WARN findings also fail")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        with open(a.file, encoding="utf-8-sig") as fh:
            text = fh.read().replace("\r\n", "\n")
    except (OSError, UnicodeDecodeError) as e:
        print("ERROR: %s" % e, file=sys.stderr)
        return 1
    rep = lint(text)
    fails = [i for i in rep.items if i["level"] == "FAIL"]
    warns = [i for i in rep.items if i["level"] == "WARN"]
    if a.json:
        print(json.dumps({"findings": rep.items, "fail": len(fails), "warn": len(warns)}, indent=2))
    else:
        for i in sorted(rep.items, key=lambda x: (x["level"] != "FAIL", x["rule"])):
            print("%-4s %-20s %s: %s" % (i["level"], i["rule"], i["where"], i["detail"]))
        print("\n%d FAIL, %d WARN" % (len(fails), len(warns)))
    return 2 if fails or (a.strict and warns) else 0


if __name__ == "__main__":
    sys.exit(main())
