"""Compare two HTML documents structurally (whitespace-insensitive).

Usage: python tools/htmlcompare.py a.html b.html [max_diffs]
Exit code 0 when equivalent. Tags, attributes (order-insensitive, whitespace collapsed)
and text (whitespace collapsed) must match; <script>/<style> bodies compared with
whitespace collapsed.
"""
import re
import sys
from html.parser import HTMLParser

WS = re.compile(r"\s+")


class Tok(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.toks = []

    def handle_starttag(self, tag, attrs):
        a = sorted((k, WS.sub(" ", (v or "")).strip()) for k, v in attrs)
        self.toks.append(("<" + tag, tuple(a)))

    handle_startendtag = handle_starttag

    def handle_endtag(self, tag):
        self.toks.append(("</" + tag,))

    def handle_data(self, data):
        d = WS.sub(" ", data).strip()
        if d:
            if self.toks and self.toks[-1][0] == "#text":
                self.toks[-1] = ("#text", self.toks[-1][1] + " " + d)
            else:
                self.toks.append(("#text", d))

    def handle_comment(self, data):
        pass


def tokens(html):
    p = Tok()
    p.feed(html)
    p.close()
    return p.toks


def compare(a, b, max_diffs=5):
    ta, tb = tokens(a), tokens(b)
    import difflib
    sm = difflib.SequenceMatcher(None, ta, tb, autojunk=False)
    diffs = [op for op in sm.get_opcodes() if op[0] != "equal"]
    out = []
    for tag, i1, i2, j1, j2 in diffs[:max_diffs]:
        out.append(f"{tag} php[{i1}:{i2}] py[{j1}:{j2}]")
        for t in ta[i1:min(i2, i1 + 4)]:
            out.append("  - " + repr(t)[:300])
        for t in tb[j1:min(j2, j1 + 4)]:
            out.append("  + " + repr(t)[:300])
    return len(diffs), len(ta), "\n".join(out)


if __name__ == "__main__":
    a = open(sys.argv[1], encoding="utf-8").read()
    b = open(sys.argv[2], encoding="utf-8").read()
    n, total, report = compare(a, b, int(sys.argv[3]) if len(sys.argv) > 3 else 5)
    print(f"diff blocks: {n} (php tokens {total})")
    if report:
        print(report)
    sys.exit(1 if n else 0)
