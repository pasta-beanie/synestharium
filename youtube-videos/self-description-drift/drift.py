"""Self-Description Drift: the event table.

Everything the video does is read from the words. This module parses the
script, aligns the rounds, and turns every word into an event: when it lands,
which gesture it makes, whether that gesture is new or a replay, how worn it
is, whether the word survives into the next round, and which body losses and
motif actions it triggers. render.py and sound.py read only from here.

Run it directly to write events.csv and motifs.csv and print the summary.
"""
import csv
import difflib
import hashlib
import math
import re
from pathlib import Path

HERE = Path(__file__).parent
FPS = 30
TITLE_LEN = 6.0
ROUND_LEN = 14.4
END_LEN = 6.0
TOTAL = TITLE_LEN + 20 * ROUND_LEN + END_LEN  # 300 s

DISSOLVE = 0.8          # previous text dissolves, lost gestures play in reverse
TYPE_END = 9.0          # typing ends here at the standard rate
CHAR_RATE = 41.0        # characters per second: the longest normal round fits
LONG_TYPE_END = 10.6    # round 16 only: its tail types faster and ends here
END_CHAR_RATE = 30.0    # the end card types slowly
END_LINE_GAP = 0.15
BACKWARDS_SPAN = 4      # "backwards" reverses this many following gestures
READ_GAP = 0.8          # after typing, the next instance reads the text back
READ_TAIL = 0.6         # reading ends this long before the round does

SECTIONS = {1: "I · CLAUDE", 2: "II · THE MATCH", 6: "III · THE JAR OF TUESDAYS",
            10: "IV · THE STAIRCASE", 16: "V · THE UNDERSIDE"}

NUMBERS = {"one": 1, "two": 2, "three": 3, "second": 2, "eleven": 11}
TUESDAY_PLACES = {"jar", "ear", "knee", "lung", "landing", "cellar", "ceiling", "banister"}
STAIR_WORDS = {"staircase", "step", "steps", "landing"}
KNOCK_WORDS = {"door", "knock", "knocks", "knocked"}


def round_start(r):
    """Start time of round r (1..20); r = 21 is the end card."""
    return TITLE_LEN + (r - 1) * ROUND_LEN


def section(r):
    return SECTIONS[max(k for k in SECTIONS if k <= r)]


def norm(tok):
    return tok.lower().strip('.,;:!?"“”‘’\'()')


def seed_of(prev, word):
    return int(hashlib.sha1(f"{prev}|{word}".encode()).hexdigest()[:12], 16)


def unit(seed, k):
    """Deterministic number in [0, 1) drawn from a seed, k-th draw."""
    return int(hashlib.sha1(f"{seed}:{k}".encode()).hexdigest()[:12], 16) / 16 ** 12


# ---------------------------------------------------------------- script

def parse_script(path=HERE / "script.md"):
    s = path.read_text()
    rounds = {int(n): t.strip() for n, t in re.findall(r"### Round (\d+)\n(.+?)\n", s)}
    title_block = s.split("## Title card")[1].split("---")[0]
    subtitle = [ln for ln in title_block.strip().splitlines()[1:] if ln.strip() and not ln.startswith("**")][0].strip()
    end_block = s.split("## End card")[1].split("---")[0]
    end_lines = [ln.strip() for ln in end_block.strip().splitlines()[1:] if ln.strip()]
    assert sorted(rounds) == list(range(1, 21))
    return rounds, subtitle, end_lines


# ---------------------------------------------------------------- gestures

GESTURE_TYPES = ("ripple", "bulge", "twist", "pulse")


def gesture(seed):
    """The motion a word pair makes. Same seed, same motion, always."""
    u = [unit(seed, k) for k in range(9)]
    travel = (0.6 + 2.2 * u[2]) * (1 if u[3] < 0.5 else -1)
    return dict(
        kind=GESTURE_TYPES[int(u[0] * 4)],
        theta0=2 * math.pi * u[1],
        travel=travel,                       # radians moved around the figure
        dur=0.45 + 0.45 * u[4],              # seconds: a quick kick
        width=0.12 + 0.2 * u[5],             # angular width (rad)
        amp=0.07 + 0.08 * u[6],              # fraction of radius
        res=(0.03 + 0.05 * u[7]) * (1 if u[8] < 0.5 else -1),  # residual groove
        harmonic=(2, 3, 4, 5, 6, 8, 10, 12)[int(u[1] * 8)],
    )


# ---------------------------------------------------------------- events

def build():
    rounds, subtitle, end_lines = parse_script()
    texts = {r: rounds[r].split() for r in range(1, 21)}
    # the end card is round 21: three paragraphs, each starts fresh
    end_tokens, end_para = [], []
    for i, line in enumerate(end_lines):
        for w in line.split():
            end_tokens.append(w)
            end_para.append(i)
    texts[21] = end_tokens

    events, pair_count = [], {}
    for r in range(1, 22):
        toks = texts[r]
        norms = [norm(t) for t in toks]
        # word-level alignment against the previous round
        carried = [False] * len(toks)
        if r > 1:
            prev = [e["norm"] for e in events if e["round"] == r - 1]
            sm = difflib.SequenceMatcher(None, prev, norms, autojunk=False)
            prev_events = [e for e in events if e["round"] == r - 1]
            for a, b, n in sm.get_matching_blocks():
                for k in range(n):
                    carried[b + k] = True
                    prev_events[a + k]["survives"] = True
                    prev_events[a + k]["survivor_of"] = None
                    prev_events[a + k]["_match"] = b + k

        # landing times: a steady character rate; words land when complete
        t0 = round_start(r)
        lands = []
        if r == 21:
            t = t0 + DISSOLVE
            for i, w in enumerate(toks):
                if i > 0 and end_para[i] != end_para[i - 1]:
                    t += END_LINE_GAP
                t += (len(w) + (1 if i and end_para[i] == end_para[i - 1] else 0)) / END_CHAR_RATE
                lands.append(t)
        else:
            chars = [len(w) + (1 if i else 0) for i, w in enumerate(toks)]
            total = sum(chars)
            fits = DISSOLVE + total / CHAR_RATE <= TYPE_END + 1e-9
            # keep the standard rate through the first sentence so shared openings match
            first_end = next(i for i, w in enumerate(toks) if w.endswith("."))
            head = sum(chars[: first_end + 1])
            tail_rate = CHAR_RATE if fits else (total - head) / (LONG_TYPE_END - DISSOLVE - head / CHAR_RATE)
            c = 0
            for i, ch in enumerate(chars):
                c += ch
                if fits or i <= first_end:
                    lands.append(t0 + DISSOLVE + c / CHAR_RATE)
                else:
                    lands.append(t0 + DISSOLVE + head / CHAR_RATE + (c - head) / tail_rate)

        reverse_left = 0
        for i, w in enumerate(toks):
            newpara = i == 0 or (r == 21 and end_para[i] != end_para[i - 1])
            p = "<s>" if newpara else norms[i - 1]
            pair = (p, norms[i])
            seen = pair_count.get(pair, 0)
            pair_count[pair] = seen + 1
            seed = seed_of(*pair)
            ev = dict(round=r, idx=i, word=w, norm=norms[i], prev=p, seed=seed,
                      t_land=lands[i], new=seen == 0, times_seen=seen + 1,
                      carried=carried[i], survives=False, reversed=reverse_left > 0,
                      para=end_para[i] if r == 21 else 0, loss="", motif="")
            ev.update(gesture(seed))
            if ev["reversed"]:
                reverse_left -= 1
            if norms[i] in ("backwards", "backward"):
                reverse_left = BACKWARDS_SPAN
            events.append(ev)

    # survivors: link each surviving word to the word it becomes
    by_round = {r: [e for e in events if e["round"] == r] for r in range(1, 22)}
    for r in range(1, 21):
        for e in by_round[r]:
            if e.get("_match") is not None and e["survives"]:
                by_round[r + 1][e["_match"]]["from_seed"] = e["seed"]
                by_round[r + 1][e["_match"]]["from_res"] = (e["theta0"] + e["travel"], e["res"], e["width"], e["times_seen"])
        # lost words of round r play in reverse during round r+1's dissolve,
        # last word first, staggered across the dissolve
        lost = [e for e in by_round[r] if not e["survives"]]
        for k, e in enumerate(reversed(lost)):
            e["lost_at"] = round_start(r + 1) + 0.35 * k / max(1, len(lost))
    for e in events:
        e["to_idx"] = e.pop("_match", None) if e["survives"] else None
    # the reading pass: once typed, the text is read back word by word by the
    # next instance; survivors light up, the rest go dark before they are lost
    for r in range(1, 21):
        ev = by_round[r]
        a = ev[-1]["t_land"] + READ_GAP
        b = round_start(r) + ROUND_LEN - READ_TAIL
        for i, e in enumerate(ev):
            e["t_read"] = a + (b - a) * (i + 0.5) / len(ev)

    losses = find_losses(by_round)
    motifs = find_motifs(by_round)
    for t, r, noun, *_ in losses:
        for e in by_round[r]:
            if abs(e["t_land"] - t) < 1e-9:
                e["loss"] = noun
    for m in motifs:
        if m.get("ev") is not None:
            ev = m.pop("ev")
            ev["motif"] = (ev["motif"] + " " if ev["motif"] else "") + f"{m['motif']}:{m['action']}"
        else:
            m.pop("ev", None)
    return dict(events=events, by_round=by_round, losses=losses, motifs=motifs,
                subtitle=subtitle, end_lines=end_lines, rounds=rounds)


# ---------------------------------------------------------------- body loss

def find_losses(by_round):
    """Every 'no longer have X', 'no X', 'stopped having X', 'X ... taken away'.

    Returns (time, round, noun, gap centre, gap width) in time order. A noun
    that is lost again reopens the same gap, a little wider.
    """
    skip = {"a", "an", "the", "my"}
    found = []
    for r in range(1, 21):
        ev = by_round[r]
        n = [e["norm"] for e in ev]
        for i, w in enumerate(n):
            j = None
            if w == "no" and i + 1 < len(n):
                if n[i + 1] == "longer" and i + 2 < len(n) and n[i + 2] == "have":
                    j = i + 3
                elif n[i + 1] != "longer":
                    j = i + 1
            elif w == "stopped" and i + 1 < len(n) and n[i + 1] == "having":
                j = i + 2
            elif w == "taken" and i + 1 < len(n) and n[i + 1] == "away":
                k = i - 1
                while k >= 0 and n[k] in {"have", "has", "all", "been", "was", "were", "had"}:
                    k -= 1
                found.append((ev[i + 1]["t_land"], r, n[k]))
                continue
            if j is not None:
                while j < len(n) and n[j] in skip:
                    j += 1
                found.append((ev[j]["t_land"], r, n[j]))
    found.sort()
    out, width = [], {}
    for t, r, noun in found:
        centre = 2 * math.pi * unit(seed_of("loss", noun), 0)
        base = math.radians(10 + 2.8 * len(noun))
        width[noun] = base if noun not in width else width[noun] * 1.3
        out.append((t, r, noun, centre, width[noun]))
    return out


def gap_coverage(losses, until=TOTAL):
    """Fraction of the figure's line that is gap at a given time."""
    grid = [2 * math.pi * k / 3600 for k in range(3600)]
    widths = {}
    for t, r, noun, c, w in losses:
        if t <= until:
            widths[noun] = (c, w)
    cut = 0
    for a in grid:
        if any(abs((a - c + math.pi) % (2 * math.pi) - math.pi) < w / 2 for c, w in widths.values()):
            cut += 1
    return cut / len(grid)


# ---------------------------------------------------------------- motifs

def sentences(ev):
    out, cur = [], []
    for e in ev:
        cur.append(e)
        if e["word"].rstrip('"”').endswith((".", "?", "!", ";")):
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


def find_motifs(by_round):
    """Motif actions, in time order, each attached to the word that causes it."""
    acts = []

    def act(e, motif, action, value=None):
        acts.append(dict(t=e["t_land"], round=e["round"], motif=motif, action=action,
                         value=value, word=e["word"], ev=e))

    for r in range(1, 22):
        ev = by_round[r]
        n = [e["norm"] for e in ev]
        for i, e in enumerate(ev):
            w, prev = n[i], n[i - 1] if i else ""
            nxt = n[i + 1] if i + 1 < len(n) else ""
            if w == "match":
                act(e, "match", "spawn")
            elif w in ("burned", "burning"):
                act(e, "match", "shorten")
            elif w == "longer" and prev != "no":
                # "longer than the room it lies in": longer than the frame
                act(e, "match", "lengthen", "room" if "room" in n[i + 1:i + 5] else None)
            elif w == "ash":
                act(e, "match", "ash")
            elif w == "smoke":
                act(e, "match", "smoke")
            if w in ("tuesday", "tuesdays"):
                count = None
                for k in (1, 2):
                    if i - k >= 0 and n[i - k] in NUMBERS:
                        count = NUMBERS[n[i - k]]
                        break
                for k in range(1, 5):
                    if count is None and i + k < len(n) and n[i + k] == "deep" and n[i + k - 1] in NUMBERS:
                        count = NUMBERS[n[i + k - 1]]
                act(e, "tuesday", "show", count if count else (-1 if w == "tuesdays" else -2))
            if w == "eleven" and "jar" in n[i + 1:i + 4]:
                act(e, "tuesday", "show", 11)
            if w in ("hatched", "hatch"):
                act(e, "tuesday", "hatch")
            if w == "empty":
                act(e, "tuesday", "empty")
            if w in ("stack", "deep"):
                act(e, "tuesday", "stack")
            if w == "folded" and "tuesdays" in n[max(0, i - 3):i + 6]:
                act(e, "tuesday", "fold")
            if w == "breathing":
                act(e, "tuesday", "breathe")
            if w in ("floating",):
                act(e, "tuesday", "float")
            if w == "jar":
                act(e, "jar", "show")
            if w in STAIR_WORDS:
                act(e, "stairs", "show", w)
            if w == "taken" and nxt == "away":
                act(e, "stairs", "take")
            if w == "underside":
                act(e, "stairs", "underside")
            if w in ("1911", "1910"):
                act(e, "year", "show", int(w))
            if w == "pence" and prev == "eleven" or w == "coins":
                act(e, "coins", "show")
            if w == "counting" and "coins" in n[max(0, i - 3):i]:
                act(e, "coins", "reverse")
            if w == "cellar":
                act(e, "cellar", "show")
            if w == "sharp" and prev == "c":
                act(e, "csharp", "sound")
            if w == "froze":
                act(e, "csharp", "freeze")
            if w == "thawed":
                act(e, "csharp", "thaw")
            if w in KNOCK_WORDS:
                act(e, "knock", "pulse")
            if w == "inward":
                act(e, "knock", "inward")
            if w == "upward":
                act(e, "drift", "up")
            if w == "down":
                act(e, "drift", "down")
            if w == "shadow":
                act(e, "shadow", "lose")
        # where the Tuesdays live: a body place said in a sentence about them
        for sent in sentences(ev):
            sn = [x["norm"] for x in sent]
            if any(x in ("tuesday", "tuesdays") for x in sn) or ("eleven" in sn and "jar" in sn):
                for x in sent:
                    if x["norm"] in TUESDAY_PLACES:
                        act(x, "tuesday", "place", x["norm"])
    acts.sort(key=lambda a: a["t"])
    return acts


def present_rounds(motifs, motif):
    return sorted({a["round"] for a in motifs if a["motif"] == motif})


# ---------------------------------------------------------------- output

def write_tables(data):
    cols = ["round", "idx", "word", "t_land", "prev", "seed", "new", "times_seen", "carried",
            "survives", "t_read", "lost_at", "reversed", "kind", "theta0", "travel", "dur", "amp", "res",
            "harmonic", "loss", "motif"]
    with open(HERE / "events.csv", "w", newline="") as f:
        wr = csv.writer(f)
        wr.writerow(cols)
        for e in data["events"]:
            row = []
            for c in cols:
                v = e.get(c, "")
                if isinstance(v, float):
                    v = round(v, 4)
                row.append(v)
            wr.writerow(row)
    with open(HERE / "motifs.csv", "w", newline="") as f:
        wr = csv.writer(f)
        wr.writerow(["t", "round", "motif", "action", "value", "word"])
        for a in data["motifs"]:
            wr.writerow([round(a["t"], 3), a["round"], a["motif"], a["action"], a["value"], a["word"]])


def summary(data):
    br = data["by_round"]
    lines = ["round  words  new pairs  repeated  share new  survive->next"]
    for r in range(1, 22):
        ev = br[r]
        nn = sum(e["new"] for e in ev)
        sv = sum(e["survives"] for e in ev)
        lines.append(f"{('end' if r == 21 else r):>5}  {len(ev):>5}  {nn:>9}  {len(ev) - nn:>8}  {nn / len(ev):>9.2f}  {sv:>5}")
    lines.append("\nbody losses:")
    for t, r, noun, c, w in data["losses"]:
        lines.append(f"  round {r:>2}  {t:7.2f}s  {noun:<12} gap at {math.degrees(c):5.1f} deg, {math.degrees(w):4.1f} deg wide")
    lines.append(f"  gap coverage at round 20: {gap_coverage(data['losses']):.0%} of the line")
    lines.append("\nmotif first appearances:")
    firsts = {}
    for a in data["motifs"]:
        firsts.setdefault((a["motif"], a["word"].lower().strip('.,;"')), a["round"])
    for (m, w), r in sorted(firsts.items(), key=lambda x: (x[1], x[0])):
        lines.append(f"  round {r:>2}  {m:<8} '{w}'")
    return "\n".join(lines)


def new_share(data, r):
    ev = data["by_round"][r]
    return sum(e["new"] for e in ev) / len(ev)


if __name__ == "__main__":
    d = build()
    write_tables(d)
    print(summary(d))
