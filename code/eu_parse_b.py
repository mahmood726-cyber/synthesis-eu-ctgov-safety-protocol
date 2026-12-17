"""Parser B: written separately from parser A (plain-text stream, no HTML parser). Used only to cross-check A."""
import re, html


def lines(fragment):
    x = re.sub(r"(?s)<(script|style)\b.*?</\1>", "", fragment)
    x = re.sub(r"<[^>]+>", "\n", x)
    x = html.unescape(x).replace("\xa0", " ")
    return [l for l in (re.sub(r"\s+", " ", s).strip() for s in x.split("\n")) if l]


def parse_ae(ae_html):
    L = lines(ae_html)
    try:
        start = L.index("Serious adverse events")
        tot = L.index("Total subjects affected by serious adverse events", start)
    except ValueError:
        return None
    titles = L[start + 1: tot]

    def block(label, pattern):
        try:
            j = L.index(label, tot)
        except ValueError:
            return []
        out = []
        for s in L[j + 1:]:
            m = re.match(pattern, s)
            if not m:
                break
            out.append(tuple(int(v) for v in m.groups()))
        return out

    n = len(titles)
    se = block("subjects affected / exposed", r"^(\d+) ?/ ?(\d+) \(")
    d = block("number of deaths (all causes)", r"^(\d+)$")
    da = block("number of deaths resulting from adverse events", r"^(\d+)$")
    return {"n_groups": n,
            "sae": [a for a, _ in se] if len(se) == n else None,
            "exposed": [b for _, b in se] if len(se) == n else None,
            "deaths": [a for a, in d] if len(d) == n else None,
            "deaths_ae": [a for a, in da] if len(da) == n else None}
