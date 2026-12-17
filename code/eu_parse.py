"""Parser A for EU Clinical Trials Register results pages (row-based HTML parser).
Only whitelisted trial fields and the adverse-event section are ever kept: contact rows are discarded."""
import re, html
from html.parser import HTMLParser

INFO = {"EudraCT number", "US NCT number", "Sponsor protocol code", "Analysis stage", "Date of interim/final analysis",
        "Global end of trial reached?", "Global end of trial date", "Was the trial ended prematurely?",
        "Is this the analysis of the primary completion data?", "Primary completion data reached?",
        "Primary completion date", "Actual start date of recruitment", "Worldwide total number of subjects",
        "Results version number", "This version publication date"}
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+")


def clean(s):
    return re.sub(r"\s+", " ", s.replace("\xa0", " ")).strip()


class Rows(HTMLParser):
    """Emits each <tr> as a list of its own cell texts (nested tables form their own rows)."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack, self.rows = [], []

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.stack.append([])
        elif tag in ("td", "th") and self.stack:
            self.stack[-1].append([])

    def handle_endtag(self, tag):
        if tag == "tr" and self.stack:
            r = [clean("".join(c)) for c in self.stack.pop()]
            if r:
                self.rows.append(r)

    def handle_data(self, d):
        if self.stack and self.stack[-1]:
            self.stack[-1][-1].append(d)


def rows(fragment):
    p = Rows()
    p.feed(fragment)
    p.close()
    return p.rows


def reduce_page(page):
    """Full page -> the only content that may be stored."""
    start = page.find('id="adverseEventsSection"')
    end = page.find('id="moreInformationSection"', start + 1) if start >= 0 else -1
    ae = ""
    if start >= 0:
        ae = EMAIL.sub("[removed]", page[page.rfind("<", 0, start): end if end > 0 else len(page)])
    info = {}
    for r in rows(page[: start if start >= 0 else len(page)]):
        if len(r) >= 2 and r[0] in INFO and r[0] not in info:
            info[r[0]] = EMAIL.sub("[removed]", r[1])[:100]
    return {"info": info, "ae_html": ae,
            "flag_placeholder": bool(re.search(r"not an accurate representation|system limitation", page, re.I)),
            "has_results": "Results version number" in page,
            "mentions_attachment": bool(re.search(r"Summary report|Summary attachment", page, re.I))}


COUNT = re.compile(r"^(\d+)\s*/\s*(\d+)\s*(\(.*\))?$")


def parse_ae(ae_html):
    """-> {'timeframe':str, 'groups':[{title, sae, exposed, deaths, deaths_ae}]} or None."""
    rs = rows(ae_html)
    timeframe, head, i = "", None, 0
    for i, r in enumerate(rs):
        if r[0] == "Timeframe for reporting adverse events" and len(r) > 1:
            timeframe = r[1]
        if r[0] == "Serious adverse events" and len(r) > 1:
            head = r[1:]
            break
    if head is None:
        return None
    g = [{"title": t, "sae": None, "exposed": None, "deaths": None, "deaths_ae": None} for t in head]
    seen = set()
    for r in rs[i + 1:]:
        lab, vals = r[0].lower(), r[1:]
        if len(vals) != len(g):
            continue
        if lab == "subjects affected / exposed" and "sae" not in seen:
            seen.add("sae")
            for a, v in zip(g, vals):
                m = COUNT.match(v)
                if m:
                    a["sae"], a["exposed"] = int(m.group(1)), int(m.group(2))
        elif lab.startswith("number of deaths") and lab not in seen:
            seen.add(lab)
            key = "deaths" if "all causes" in lab else "deaths_ae"
            for a, v in zip(g, vals):
                if v.isdigit():
                    a[key] = int(v)
        if len(seen) == 3:
            break
    return {"timeframe": timeframe, "groups": g}
