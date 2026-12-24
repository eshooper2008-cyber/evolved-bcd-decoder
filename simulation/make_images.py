# Draws every picture in ../images from the recorded runs. Needs only Python.
import math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "python"))
from check import CORRECT, FINAL, run, score, segments, split, used

BG, PANEL, OFF, LINE = "#10161d", "#18212b", "#2b3744", "#4a5a6b"
TEXT, SOFT, ON, BAD = "#eef3f8", "#a9b7c6", "#ffb224", "#ff6b6b"


def save(file, w, h, body, title):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" '
           f'font-family="Segoe UI, Helvetica, Arial, sans-serif"><title>{title}</title>'
           f'<rect width="{w}" height="{h}" rx="14" fill="{BG}"/>{"".join(body)}</svg>')
    with open(os.path.join(HERE, "..", "images", file), "w", encoding="utf-8", newline="\n") as f:
        f.write(svg)


def text(x, y, s, size=16, fill=TEXT, anchor="start", weight=400, inner=""):
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" '
            f'font-weight="{weight}">{s}{inner}</text>')


def flip(attr, values, seconds):
    """Step through values, one after another, forever."""
    if len(set(values)) == 1:
        return ""
    n, times, steps = len(values), [], []
    for i, v in enumerate(values):
        if i == 0 or v != values[i - 1]:
            times.append(f"{i / n:.5f}".rstrip("0").rstrip(".") or "0")
            steps.append(str(v))
    return (f'<animate attributeName="{attr}" calcMode="discrete" dur="{seconds}s" repeatCount="indefinite" '
            f'values="{";".join(steps)}" keyTimes="{";".join(times)}"/>')


def frames(items, seconds):
    """Show one item at a time."""
    out = []
    for i, item in enumerate(items):
        on = [1 if k == i else 0 for k in range(len(items))]
        out.append(f'<g opacity="{on[0]}">{flip("opacity", on, seconds)}{item}</g>')
    return "".join(out)


def seg_shape(k, x, y, w, t):
    """Outline of segment k (a to g) of a display with width w and thickness t."""
    h = w * 1.8
    r, m = t / 2, h / 2
    gap = t * 0.15
    if k in (0, 3, 6):
        cy = y + {0: r, 3: h - r, 6: m}[k]
        a, b = x + r + gap, x + w - r - gap
        p = [(a, cy), (a + r, cy - r), (b - r, cy - r), (b, cy), (b - r, cy + r), (a + r, cy + r)]
    else:
        cx = x + (w - r if k in (1, 2) else r)
        a, b = (y + r + gap, y + m - gap) if k in (1, 5) else (y + m + gap, y + h - r - gap)
        p = [(cx, a), (cx + r, a + r), (cx + r, b - r), (cx, b), (cx - r, b - r), (cx - r, a + r)]
    return " ".join(f"{px:.1f},{py:.1f}" for px, py in p)


# ---------------------------------------------------------------- gate symbols
def symbol(kind, x, y, inner=""):
    """Gate drawing, 44 wide and 32 tall, centred on y."""
    t, b = y - 16, y + 16
    bubble = kind in ("NAND", "NOR", "XNOR", "NOT")
    e = x + (36 if bubble else 44)
    if kind in ("AND", "NAND"):
        d = f"M{x} {t}H{e - 16}A16 16 0 0 1 {e - 16} {b}H{x}Z"
    elif kind == "NOT":
        d = f"M{x} {t}L{e} {y}L{x} {b}Z"
    else:
        d = f"M{x} {t}Q{x + 22} {t} {e} {y}Q{x + 22} {b} {x} {b}Q{x + 11} {y} {x} {t}Z"
    s = f'<path d="{d}" fill="{PANEL}" stroke="{TEXT}" stroke-width="2"/>'
    if kind in ("XOR", "XNOR"):
        s += f'<path d="M{x - 6} {t}Q{x + 5} {y} {x - 6} {b}" fill="none" stroke="{TEXT}" stroke-width="2"/>'
    if bubble:
        s += f'<circle cx="{e + 4}" cy="{y}" r="4" fill="{BG}" stroke="{TEXT}" stroke-width="2"/>'
    return s


# ---------------------------------------------------------------- final circuit
def circuit():
    gates, sec = split(FINAL), 15
    # gate, type, inputs (0-3 are the input bits, 4 and up are gates)
    names = ["AND", "OR", "NAND", "NOR", "XOR", "XNOR"]
    order = [0, 7, 11, 2, 4, 9, 5, 13, 14, 15, 16, 17, 18, 19]
    states = [run(gates, d) for d in range(10)]
    colour = lambda n: [ON if s[n] else LINE for s in states]
    body = [text(30, 40, "The final circuit: 14 gates", 24, weight=700),
            text(30, 66, "Yellow means 1, grey means 0. Watch it count from 0 to 9.", 16, SOFT)]
    rail = {k: 60 + 26 * k for k in range(4)}
    x0, y0, dx, dy = 178, 130, 66, 47
    place = {g: (x0 + dx * c, y0 + dy * c) for c, g in enumerate(order)}
    for g, (x, y) in place.items():
        rail[g + 4] = x + 56
    reads = {}
    for g in order:
        v = gates[g]
        if g == 7:
            reads[g] = [(v & 31, 0)]
        else:
            reads[g] = [(v & 31, -8), (v >> 5 & 31, 8)]
    last = {}
    for g in order:
        for n, off in reads[g]:
            last[n] = max(last.get(n, 0), place[g][1] + off)
    wires, dots = [], []

    def wire(d, n):
        c = colour(n)
        wires.append(f'<path d="{d}" fill="none" stroke="{c[0]}" stroke-width="2.5">{flip("stroke", c, sec)}</path>')

    for n, x in rail.items():
        top = 116 if n < 4 else place[n - 4][1]
        if n >= 4:
            wire(f"M{place[n - 4][0] + 44} {top}H{x}", n)
        if n in last:
            wire(f"M{x} {top}V{last[n]}", n)
        if n < 4:
            c = colour(n)
            body.append(text(x, 94, f"in{n}", 14, SOFT, "middle"))
            vals = "".join(f'<g opacity="{int(v == states[0][n])}">{flip("opacity", [int(s[n] == v) for s in states], sec)}'
                           f'{text(x, 112, v, 16, TEXT, "middle", 700)}</g>' for v in (0, 1))
            body.append(vals)
    for g in order:
        x, y = place[g]
        for n, off in reads[g]:
            wire(f"M{rail[n]} {y + off}H{x + 5}", n)
            c = colour(n)
            dots.append(f'<circle cx="{rail[n]}" cy="{y + off}" r="4" fill="{c[0]}">{flip("fill", c, sec)}</circle>')
    end = 1170
    for k in range(7):
        g = 13 + k
        x, y = place[g]
        wire(f"M{x + 44} {y}H{end}", g + 4)
        c = [ON if s[g + 4] else OFF for s in states]
        t = [BG if s[g + 4] else TEXT for s in states]
        dots.append(f'<circle cx="{end + 14}" cy="{y}" r="15" fill="{c[0]}">{flip("fill", c, sec)}</circle>'
                    f'<text x="{end + 14}" y="{y + 6}" font-size="17" font-weight="700" text-anchor="middle" fill="{t[0]}">'
                    f'{"abcdefg"[k]}{flip("fill", t, sec)}</text>')
    body += wires + dots
    for g in order:
        x, y = place[g]
        kind = "NOT" if g == 7 else names[gates[g] >> 10]
        body.append(symbol(kind, x, y))
        body.append(text(x + 62, y - 9, f"g{g} {kind}", 13, SOFT))
    # big display in the empty corner
    X, Y, W, T = 960, 60, 150, 26
    body.append(f'<rect x="{X - 40}" y="{Y - 26}" width="{W + 80}" height="{W * 1.8 + 52:.0f}" rx="12" fill="{PANEL}"/>')
    for k in range(7):
        c = [ON if s[17 + k] else OFF for s in states]
        body.append(f'<polygon points="{seg_shape(k, X, Y, W, T)}" fill="{c[0]}">{flip("fill", c, sec)}</polygon>')
    save("circuit.svg", 1220, 790, body, "The evolved 14 gate circuit counting from 0 to 9")


# ---------------------------------------------------------------- reading the logs
def read_log(file):
    ups, ats, ends = [], [], []
    for line in open(os.path.join(HERE, file)):
        p = line.split()
        if p[0] == "up":
            ups.append((int(p[2]), int(p[3]), int(p[4]), [int(v) for v in p[5].split(",")]))
        elif p[0] == "at":
            ats.append((int(p[2]), int(p[3]), int(p[4])))
        else:
            ends.append([int(v) for v in p[1:]])
    return ups, ats, ends


# ---------------------------------------------------------------- evolution movie
def evolution():
    ups, _, _ = read_log("run_r1.txt")
    show = ups + [ups[-1]] * 6
    sec = round(len(show) * 0.9, 1)
    W = 1100
    body = [text(30, 40, "Watch it learn to count", 24, weight=700),
            text(30, 66, "Every step is a real moment from the winning run where the score went up.", 16, SOFT)]
    looks = [[segments(g, d) for d in range(10)] for _, _, _, g in show]
    for d in range(10):
        x = 42 + d * 105
        body.append(f'<rect x="{x - 14}" y="90" width="92" height="150" rx="8" fill="{PANEL}"/>')
        body.append(text(x + 32, 230, d, 16, SOFT, "middle"))
        for k in range(7):
            want = CORRECT[d] >> k & 1
            fill, edge = [], []
            for look in looks:
                lit = look[d] >> k & 1
                fill.append((ON if want else BAD) if lit else OFF)
                edge.append(BAD if want and not lit else PANEL)
            body.append(f'<polygon points="{seg_shape(k, x + 4, 102, 56, 11)}" fill="{fill[0]}" stroke="{edge[0]}" '
                        f'stroke-width="1.8">{flip("fill", fill, sec)}{flip("stroke", edge, sec)}</polygon>')
    y = 268
    body += [f'<rect x="30" y="{y - 13}" width="16" height="16" rx="3" fill="{ON}"/>', text(54, y, "on, and should be", 15, SOFT),
             f'<rect x="210" y="{y - 13}" width="16" height="16" rx="3" fill="{BAD}"/>', text(234, y, "on, but should be off", 15, SOFT),
             f'<rect x="410" y="{y - 12}" width="14" height="14" rx="3" fill="{OFF}" stroke="{BAD}" stroke-width="2"/>',
             text(434, y, "off, but should be on", 15, SOFT)]
    widths = [f"{(W - 60) * s / 70:.1f}" for _, s, _, _ in show]
    body.append(f'<rect x="30" y="300" width="{W - 60}" height="14" rx="7" fill="{OFF}"/>'
                f'<rect x="30" y="300" width="{widths[0]}" height="14" rx="7" fill="{ON}">{flip("width", widths, sec)}</rect>')
    labels = [text(30, 344, f"score {s} / 70", 20, weight=700) + text(550, 344, f"kid number {k:,}", 20, anchor="middle")
              + text(W - 30, 344, f"{u} gates used", 20, anchor="end") for k, s, u, _ in show]
    # wiring picture
    base = 520
    px = lambda n: 50 + n * 43.4 + (14 if n >= 4 else 0) + (14 if n >= 17 else 0)
    for i, (_, _, _, g) in enumerate(show):
        keep, arcs = used(g), []
        for j in sorted(keep):
            a, b, kind = g[j] & 31, g[j] >> 5 & 31, g[j] >> 10
            for n, ignored in ((a, 7), (b, 6)):
                if kind != ignored and n < j + 4:
                    x1, x2 = px(n), px(j + 4)
                    r = (x2 - x1) / 2
                    arcs.append(f'<path d="M{x1:.0f} {base}A{r:.1f} {min(r, 135):.1f} 0 0 1 {x2:.0f} {base}" '
                                f'fill="none" stroke="{ON}" stroke-opacity=".6" stroke-width="2"/>')
        labels[i] += "".join(arcs)
    body.append(frames(labels, sec))
    for n in range(24):
        live = [n < 4 or (n - 4) in used(g) for _, _, _, g in show]
        c = [ON if v else OFF for v in live]
        t = [BG if v else SOFT for v in live]
        name = f"in{n}" if n < 4 else f"g{n - 4}"
        body.append(f'<circle cx="{px(n):.0f}" cy="{base}" r="17" fill="{c[0]}">{flip("fill", c, sec)}</circle>'
                    f'<text x="{px(n):.0f}" y="{base + 5}" font-size="13" font-weight="600" text-anchor="middle" fill="{t[0]}">'
                    f'{name}{flip("fill", t, sec)}</text>')
        if n >= 17:
            body.append(text(f"{px(n):.0f}", base + 38, "abcdefg"[n - 17], 16, TEXT, "middle", 700))
    body.append(text(30, base + 40, "Lines show which gates feed each other. Grey gates are not used.", 15, SOFT))
    save("evolution.svg", W, 580, body, "The circuit evolving from a score of 28 to a perfect 70")


# ---------------------------------------------------------------- the loop
def loop():
    steps = [("1. Copy", "Copy the best", "genome so far"), ("2. Change", "Flip up to 3", "random bits"),
             ("3. Test", "Try all digits,", "count right answers"), ("4. Pick", "Same or better? Keep it.", "Worse? Throw it away.")]
    body = [text(30, 40, "One round of evolution", 24, weight=700),
            text(30, 66, "The board does this 6.75 million times every second.", 16, SOFT)]
    for i, (a, b, c) in enumerate(steps):
        x = 30 + i * 265
        edge = [ON if k == i else OFF for k in range(4)]
        body.append(f'<rect x="{x}" y="92" width="225" height="118" rx="12" fill="{PANEL}" stroke="{edge[0]}" '
                    f'stroke-width="3">{flip("stroke", edge, 4)}</rect>'
                    + text(x + 112, 126, a, 20, TEXT, "middle", 700) + text(x + 112, 158, b, 16, SOFT, "middle")
                    + text(x + 112, 182, c, 16, SOFT, "middle"))
        if i < 3:
            body.append(f'<path d="M{x + 231} 151h22m-8 -7l8 7l-8 7" fill="none" stroke="{SOFT}" stroke-width="2.5"/>')
    body.append(f'<path d="M938 218v28H142v-24m-7 8l7 -8l7 8" fill="none" stroke="{SOFT}" stroke-width="2.5"/>')
    body.append(text(540, 270, "repeat until the score is 70", 16, SOFT, "middle"))
    save("loop.svg", 1085, 290, body, "Copy, change, test, pick, repeat")


# ---------------------------------------------------------------- 13 bits
def gate_bits():
    g = split(FINAL)[0]
    bits = f"{g:013b}"
    body = [text(30, 40, "One gate is 13 bits", 24, weight=700),
            text(30, 66, "This is gate 0 from the final circuit.", 16, SOFT)]
    parts = [(0, 3, "type", f"{g >> 10} = XOR"), (3, 8, "input B", f"{g >> 5 & 31} = in3"), (8, 13, "input A", f"{g & 31} = in1")]
    x = 60
    for a, b, title, mean in parts:
        w = (b - a) * 52
        for k in range(a, b):
            body.append(f'<rect x="{x + (k - a) * 52}" y="96" width="46" height="56" rx="6" fill="{PANEL}" stroke="{LINE}"/>'
                        + text(x + (k - a) * 52 + 23, 133, bits[k], 26, ON if bits[k] == "1" else SOFT, "middle", 700))
        body.append(f'<path d="M{x} 164v8h{w - 6}v-8" fill="none" stroke="{SOFT}" stroke-width="2"/>'
                    + text(x + w / 2 - 3, 200, title, 18, TEXT, "middle", 700) + text(x + w / 2 - 3, 226, mean, 17, SOFT, "middle"))
        x += w + 26
    body.append(text(405, 268, "So gate 0 is: in1 XOR in3", 20, TEXT, "middle", 700))
    save("gate_bits.svg", 810, 295, body, "The 13 bits of a gate: type, input B, input A")


# ---------------------------------------------------------------- mask
def mask():
    sec = 12
    body = [text(30, 40, "A gate can only look back", 24, weight=700),
            text(30, 66, "The yellow gate may read anything outlined in yellow. The rest reads as 0.", 16, SOFT)]
    for n in range(24):
        x = 32 + n * 43 + (12 if n >= 4 else 0)
        fill, edge, ink = [], [], []
        for i in range(20):
            me = n == i + 4
            fill.append(ON if me else PANEL)
            edge.append(ON if n <= i + 4 else OFF)
            ink.append(BG if me else TEXT if n < i + 4 else LINE)
        name = f"in{n}" if n < 4 else f"g{n - 4}"
        body.append(f'<rect x="{x}" y="92" width="37" height="44" rx="7" fill="{fill[0]}" stroke="{edge[0]}" stroke-width="2">'
                    f'{flip("fill", fill, sec)}{flip("stroke", edge, sec)}</rect>'
                    f'<text x="{x + 18.5}" y="119" font-size="14" font-weight="600" text-anchor="middle" fill="{ink[0]}">{name}'
                    f'{flip("fill", ink, sec)}</text>')
    save("mask.svg", 1100, 160, body, "Each gate can only read the inputs and earlier gates")


# ---------------------------------------------------------------- mutation movie
def mutation():
    big = (1 << 64) - 1
    r, parent, best, kid = 1, [0] * 20, 0, 0
    shots = []
    while kid < 60:
        kid += 1
        child = parent[:]
        spots = []
        for k in range(3):
            p = (r >> 10 * k & 1023) % 260
            child[p // 13] ^= 1 << p % 13
            spots.append(p)
        s = score(child)
        keep = s >= best
        changed = [p for p in range(260) if (child[p // 13] ^ parent[p // 13]) >> p % 13 & 1]
        if kid >= 33:
            shots.append((kid, best, s, keep, changed, child))
        if keep:
            parent, best = child, s
        r ^= r << 13 & big
        r ^= r >> 7
        r ^= r << 17 & big
    shots = shots[:20]
    sec = len(shots) * 1.4
    body = [text(30, 40, "Changing the genome", 24, weight=700),
            text(30, 66, "All 260 bits. Red boxes are the bits that just flipped. These are kids 33 to 52 of the real run.", 16, SOFT)]
    cw, ch, x0, y0 = 33, 17, 74, 92
    pos = lambda p: (x0 + (12 - p % 13) * cw, y0 + (p // 13) * ch)
    for i in range(20):
        body.append(text(x0 - 10, y0 + i * ch + 13, f"g{i}", 12, SOFT, "end"))
    for p in range(260):
        x, y = pos(p)
        c = [ON if s[5][p // 13] >> p % 13 & 1 else OFF for s in shots]
        body.append(f'<rect x="{x}" y="{y}" width="{cw - 3}" height="{ch - 3}" rx="2" fill="{c[0]}">{flip("fill", c, sec)}</rect>')
    notes = []
    for kid, old, s, keep, changed, _ in shots:
        n = "".join(f'<rect x="{pos(p)[0] - 2}" y="{pos(p)[1] - 2}" width="{cw + 1}" height="{ch + 1}" rx="3" fill="none" '
                    f'stroke="{BAD}" stroke-width="3"/>' for p in changed)
        word = "better: keep it" if s > old else "same: keep it" if keep else "worse: throw it away"
        n += (text(550, 150, f"kid {kid}", 30, weight=700) + text(550, 200, f"parent score {old}", 20, SOFT)
              + text(550, 232, f"kid score {s}", 20) + text(550, 286, word, 26, ON if keep else BAD, weight=700))
        notes.append(n)
    body.append(frames(notes, sec))
    body.append(f'<rect x="550" y="370" width="16" height="14" rx="2" fill="{ON}"/>' + text(574, 383, "bit is 1", 15, SOFT)
                + f'<rect x="660" y="370" width="16" height="14" rx="2" fill="{OFF}"/>' + text(684, 383, "bit is 0", 15, SOFT))
    save("mutation.svg", 860, 450, body, "Three bits flip, the kid is tested, then kept or thrown away")


# ---------------------------------------------------------------- whole run, sped up
def mutation_fast():
    shots = {}
    for line in open(os.path.join(HERE, "run_r1.txt")):
        p = line.split()
        if p[0] in ("up", "at"):
            shots[int(p[2])] = (int(p[2]), int(p[3]), [int(v) for v in p[5].split(",")])
    shots = [shots[k] for k in sorted(shots)]
    moving = len(shots)
    shots += [shots[-1]] * 20
    sec = round(len(shots) * 0.12, 1)
    body = [text(30, 40, "The whole run, sped up", 24, weight=700),
            text(30, 66, "Over 5 million kids in a few seconds. Yellow bits are 1. The time between steps keeps growing.", 16, SOFT)]
    cw, ch, x0, y0 = 33, 17, 74, 92
    for i in range(20):
        body.append(text(x0 - 10, y0 + i * ch + 13, f"g{i}", 12, SOFT, "end"))
    for p in range(260):
        x, y = x0 + (12 - p % 13) * cw, y0 + (p // 13) * ch
        on = [g[p // 13] >> p % 13 & 1 for _, _, g in shots]
        box = f'<rect x="{x}" y="{y}" width="{cw - 3}" height="{ch - 3}" rx="2" fill='
        body.append(f'{box}"{OFF}"/>')
        if any(on):
            body.append(f'{box}"{ON}" opacity="{on[0]}">{flip("opacity", on, sec)}</rect>')
    looks = [[segments(g, d) for d in range(10)] for _, _, g in shots]
    for d in range(10):
        x, y = 556 + d % 5 * 74, 92 + d // 5 * 118
        body.append(f'<rect x="{x}" y="{y}" width="66" height="110" rx="8" fill="{PANEL}"/>')
        for k in range(7):
            c = [(ON if CORRECT[d] >> k & 1 else BAD) if look[d] >> k & 1 else OFF for look in looks]
            body.append(f'<polygon points="{seg_shape(k, x + 11, y + 15, 44, 9)}" fill="{c[0]}">{flip("fill", c, sec)}</polygon>')
    widths = [f"{362 * s / 70:.0f}" for _, s, _ in shots]
    body.append(f'<rect x="556" y="342" width="362" height="12" rx="6" fill="{OFF}"/>'
                f'<rect x="556" y="342" width="{widths[0]}" height="12" rx="6" fill="{ON}">{flip("width", widths, sec)}</rect>')
    body.append(frames([text(556, 388, f"kid {k:,}", 22, weight=700) + text(918, 388, f"{s} / 70", 22, TEXT, "end", 700)
                        for k, s, _ in shots[:moving - 1]] + [""] * 21, sec))
    last = [int(i >= moving - 1) for i in range(len(shots))]
    body.append(f'<g opacity="0">{flip("opacity", last, sec)}' + text(556, 388, f"kid {shots[-1][0]:,}", 22, weight=700)
                + text(918, 388, "70 / 70", 22, ON, "end", 700) + '</g>')
    body.append(f'<rect x="556" y="410" width="14" height="14" rx="3" fill="{ON}"/>' + text(577, 422, "right", 15, SOFT)
                + f'<rect x="640" y="410" width="14" height="14" rx="3" fill="{BAD}"/>' + text(661, 422, "on, but should be off", 15, SOFT))
    save("mutation_fast.svg", 950, 450, body, "The genome changing over the whole run while the digits appear")
    print("fast movie:", moving, "steps,", sec, "seconds")


# ---------------------------------------------------------------- charts
def axis_x(body, x, top, bottom, marks):
    for v, label in marks:
        body.append(f'<path d="M{x(v):.1f} {top}V{bottom}" stroke="{OFF}"/>' + text(f"{x(v):.1f}", bottom + 22, label, 14, SOFT, "middle"))


def progress():
    ups, ats, ends = read_log("run_r1.txt")
    total = ends[0][1]
    x = lambda k: 80 + 960 * math.log10(max(k, 1)) / math.log10(1e7)
    ticks = [(1, "1"), (10, "10"), (100, "100"), (1e3, "1,000"), (1e4, "10,000"), (1e5, "100,000"), (1e6, "1 million"), (1e7, "10 million")]
    body = [text(30, 40, "Fast at first, then slow", 24, weight=700),
            text(30, 66, "Each step to the right is 10 times more kids.", 16, SOFT), text(80, 104, "Score (out of 70)", 16, weight=600)]
    y = lambda s: 330 - (s - 20) * 4.2
    for s in (20, 30, 40, 50, 60, 70):
        body.append(f'<path d="M80 {y(s)}H1040" stroke="{OFF}"/>' + text(70, y(s) + 5, s, 14, SOFT, "end"))
    d = f"M{x(1)} {y(ups[0][1]):.1f}"
    for k, s, _, _ in ups[1:]:
        d += f"H{x(k):.1f}V{y(s):.1f}"
    body.append(f'<path d="{d}" fill="none" stroke="{ON}" stroke-width="2.5"/><circle cx="{x(total):.1f}" cy="{y(70)}" r="6" fill="{ON}"/>')
    body.append(text(x(total) - 10, y(70) - 12, "70 at kid 5,004,520", 15, TEXT, "end", 600))
    y2 = lambda u: 600 - u * 9
    body.append(text(80, 388, "Gates used (out of 20)", 16, weight=600))
    for u in (0, 5, 10, 15, 20):
        body.append(f'<path d="M80 {y2(u)}H1040" stroke="{OFF}"/>' + text(70, y2(u) + 5, u, 14, SOFT, "end"))
    pts = sorted(set([(k, u) for k, _, u in ats] + [(k, u) for k, _, u, _ in ups]))
    body.append(f'<polyline points="{" ".join(f"{x(k):.1f},{y2(u):.1f}" for k, u in pts)}" fill="none" stroke="{ON}" stroke-width="2.5"/>'
                f'<circle cx="{x(total):.1f}" cy="{y2(14)}" r="6" fill="{ON}"/>' + text(x(total) + 12, y2(14) + 5, "14", 15, TEXT, weight=600))
    for v, label in ticks:
        body.append(text(f"{x(v):.1f}", 624, label, 14, SOFT, "middle"))
    body.append(text(560, 650, "kids tried", 15, SOFT, "middle"))
    save("progress.svg", 1100, 670, body, "Score and gates used during the winning run")


def fate():
    _, _, ends = read_log("run_r1.txt")
    better, same, worse = ends[0][4:7]
    body = [text(30, 40, "What happened to all the kids?", 24, weight=700),
            text(30, 66, "Each square is 1 out of every 100 kids.", 16, SOFT)]
    n_same = round(100 * same / (better + same + worse))
    for i in range(100):
        body.append(f'<rect x="{40 + i % 20 * 25}" y="{92 + i // 20 * 25}" width="21" height="21" rx="4" fill="{ON if i < n_same else LINE}"/>')
    rows = [("Worse, thrown away", f"{worse:,}", LINE), ("Same score, kept", f"{same:,}", ON), ("Better, kept", f"only {better} (too few to draw)", None)]
    for i, (a, b, c) in enumerate(rows):
        y = 114 + i * 42
        if c:
            body.append(f'<rect x="580" y="{y - 14}" width="16" height="16" rx="3" fill="{c}"/>')
        body.append(text(606, y, a, 17, weight=600) + text(800, y, b, 17, SOFT))
    save("fate.svg", 1100, 240, body, "Most kids were worse, 6 in 100 tied, only 26 were better")


def starts():
    _, _, ends = read_log("runs_1_to_40.txt")
    ends.sort(key=lambda e: (e[2] < 70, e[1]))
    good = sum(e[2] == 70 for e in ends)
    body = [text(30, 40, f"40 different starts: {good} solved it, {40 - good} ran out of time", 24, weight=700),
            text(30, 66, "Each bar is one run on a PC copy of the design. Shorter is faster. The limit was 60 million kids.", 16, SOFT)]
    x = lambda sec_: 60 + sec_ * 105
    axis_x(body, x, 86, 86 + 40 * 11, [(s, f"{s} s") for s in range(10)])
    for i, (r, kids, s, *_rest) in enumerate(ends):
        y, w = 88 + i * 11, x(kids / 6.75e6) - 60
        if s == 70:
            body.append(f'<path d="M60 {y}h{max(w - 3, 0):.1f}q3 0 3 3v2q0 3 -3 3H60Z" fill="{ON if r == 1 else LINE}"/>')
        else:
            body.append(f'<rect x="60.8" y="{y + .8}" width="{w - 1.6:.1f}" height="6.4" rx="2" fill="none" stroke="{SOFT}" stroke-dasharray="4 3"/>')
        if r == 1:
            body.append(text(x(kids / 6.75e6) + 10, y + 9, "the final build (r = 1)", 15, TEXT, weight=600))
    body.append(text(1035, 400, "dashed = still stuck at 69 of 70", 15, SOFT, "end", inner=""))
    body.append(text(530, 575, "time on the board at 6.75 million kids per second", 15, SOFT, "middle"))
    save("starts.svg", 1100, 595, body, "How long 40 different starting numbers took")


def used_chart():
    _, _, ends = read_log("runs_1_to_40.txt")
    count = {}
    for e in ends:
        if e[2] == 70:
            count[e[3]] = count.get(e[3], 0) + 1
    body = [text(30, 40, "How many gates did each answer use?", 24, weight=700),
            text(30, 66, "Every run had 20 gates to play with. None of them used all 20.", 16, SOFT)]
    for i, u in enumerate(range(13, 21)):
        n, x = count.get(u, 0), 70 + i * 92
        h = n * 15
        if n:
            body.append(f'<path d="M{x} 300V{300 - h + 4}q0 -4 4 -4h52q4 0 4 4V300Z" fill="{ON if u == 14 else LINE}"/>')
        body.append(text(x + 30, 292 - h, n, 16, TEXT, "middle", 600) + text(x + 30, 324, u, 16, SOFT, "middle"))
    body.append(f'<path d="M50 300H800" stroke="{SOFT}"/>' + text(425, 352, "gates used", 15, SOFT, "middle")
                + text(192, 238, "the final build", 14, TEXT, "middle", 600))
    save("gates_used.svg", 850, 370, body, "Gates used by the 34 runs that solved it")
    print("used counts", sorted(count.items()))


os.makedirs(os.path.join(HERE, "..", "images"), exist_ok=True)
for draw in (circuit, evolution, loop, gate_bits, mask, mutation, mutation_fast, progress, fate, starts, used_chart):
    draw()
