"""개념도 생성기. data/diagrams.yaml 한 곳의 정의에서 문서용 SVG 파일과 사이트용 인라인 SVG를 같은 모양으로 만듭니다.

외부 글꼴이나 스크립트를 쓰지 않습니다. 글자 폭은 보수적으로 추정해 줄을 바꾸고, 상자 높이는 줄 수에 맞춰 늘립니다.
"""
from __future__ import annotations

import html
import re

FIG_DIR = "docs/figures"
FONT = "system-ui, -apple-system, 'Segoe UI', 'Malgun Gothic', 'Apple SD Gothic Neo', 'Noto Sans KR', sans-serif"
MARGIN, GAP, ROW_GAP, GROUP_HEAD, PAD = 14, 34, 16, 26, 10
FS_LABEL, FS_SUB, FS_PILL = 13.5, 12, 11.5
LH_LABEL, LH_SUB, PILL_H = 18, 16, 20
MAX_NODES = 15
BASIS_WORD = {"doc": "공식 문서", "measured": "Azure 실측", "setting": "이 가이드의 측정 설정"}
# 판정 색(배경, 테두리·글자). 색만으로 구분하지 않도록 기호와 글자를 함께 씁니다.
STATUS_COLOR = {"supported": ("#dafbe1", "#1a7f37"), "partial": ("#fff8c5", "#7d4e00"), "workaround": ("#ddf4ff", "#0550ae"),
                "not-supported": ("#ffebe9", "#cf222e"), "unverified": ("#eaeef2", "#57606a"), "needs-confirmation": ("#fbefff", "#8250df"),
                "out-of-scope": ("#f6f8fa", "#57606a")}
KIND_STYLE = {"step": ("#f6f8fa", "#afb8c1", ""), "data": ("#ffffff", "#57606a", ""), "setting": ("#ffffff", "#6e7781", "5 3"),
              "good": ("#dafbe1", "#1a7f37", ""), "warn": ("#fff8c5", "#9a6700", "")}
NUM_WORDS = {"five": "5", "ten": "10", "two": "2", "three": "3", "four": "4"}


def esc(s) -> str:
    return html.escape(str(s), quote=True)


# ---------------------------------------------------------------- 글자 폭
def char_w(ch: str) -> float:
    o = ord(ch)
    if 0xAC00 <= o <= 0xD7A3 or 0x3130 <= o <= 0x318F or 0x4E00 <= o <= 0x9FFF:
        return 1.0
    if ch in "✓✕◐⤳⏳–":
        return 1.0
    if ch == " ":
        return 0.3
    if ch in ".,:;'\"`|!":
        return 0.32
    if ch in "()[]{}/·-":
        return 0.4
    if ch.isdigit():
        return 0.58
    if ch.isupper():
        return 0.7
    if ch.isalpha():
        return 0.58
    return 0.65


def text_w(s: str, fs: float) -> float:
    return sum(char_w(c) for c in s) * fs * 1.04


def wrap(s: str, fs: float, width: float) -> list[str]:
    lines, cur = [], ""
    for word in s.split(" "):
        cand = (cur + " " + word) if cur else word
        if text_w(cand, fs) <= width:
            cur = cand
            continue
        if cur:
            lines.append(cur)
        cur = ""
        while text_w(word, fs) > width:  # 한 단어가 줄보다 길면 글자 단위로 나눕니다
            i = 1
            while i < len(word) and text_w(word[: i + 1], fs) <= width:
                i += 1
            lines.append(word[:i])
            word = word[i:]
        cur = word
    if cur:
        lines.append(cur)
    return lines


# ---------------------------------------------------------------- 데이터 해석
def fill(s: str, vals: dict) -> str:
    return re.sub(r"\{(\w+)\}", lambda m: str(vals[m.group(1)]), s)


def values(d, b) -> dict:
    rv = b.ranking_view(d)
    sec = d.fixtures[d.ranking["fixture_section"]]
    return {"total": len(sec["chunks"]), "visible": len(sec["chunks"]) - len(sec["forbidden_ids_for_principal"]),
            "excluded": len(sec["forbidden_ids_for_principal"]), "queries": len(rv["rows"])}


def judge_pills(jd: dict, d) -> tuple[list[tuple[str, str]], str | None]:
    """(글자, 상태) 목록과, 서비스가 하나일 때 상자 색에 쓸 상태."""
    from sitegen import GLYPH, WORD
    core = [s for s in d.azure]
    sids = jd.get("services") or [s["id"] for s in core]
    eff = d.effective(d.req_by_id[jd["req"]])
    cells = [(s, eff[s]["status"], bool(eff[s].get("preview"))) for s in sids]
    short = {s["id"]: s["short"] for s in core}

    def word(st, pv):
        return f"{GLYPH[st]} {WORD[st]}" + (" (Preview)" if pv else "")
    if len(cells) == 1:
        s, st, pv = cells[0]
        return [(word(st, pv), st)], st
    if len({(st, pv) for _, st, pv in cells}) == 1:
        _, st, pv = cells[0]
        who = "세 서비스 모두" if len(cells) == 3 else "두 서비스 모두"
        return [(f"{who} {word(st, pv)}", st)], None
    return [(f"{short[s]} {word(st, pv)}", st) for s, st, pv in cells], None


def node_judges(n: dict) -> list[dict]:
    return ([n["judge"]] if n.get("judge") else []) + n.get("judges", [])


# ---------------------------------------------------------------- 배치와 그리기
def layout(dg: dict, d, b) -> dict:
    vals = values(d, b)
    widths = dg["col_widths"]
    xs, x = [], MARGIN
    for w in widths:
        xs.append(x)
        x += w + GAP
    total_w = x - GAP + MARGIN
    nodes = []
    for n in dg["nodes"]:
        c, r = n["at"]
        w = widths[c]
        inner = w - 2 * PAD
        label = wrap(fill(n["label"], vals), FS_LABEL, inner)
        sub = wrap(fill(n.get("sub", ""), vals), FS_SUB, inner) if n.get("sub") else []
        # 판정은 상자 색이 아니라 배지(기호와 글자)로만 보여 줍니다. 상자 색은 판정과 무관한 중립색입니다.
        blocks = []
        for jd in node_judges(n):
            pills, _ = judge_pills(jd, d)
            rows_p, cur, curw = [], [], 0.0
            for t, s in pills:
                pw = min(text_w(t, FS_PILL) + 14, inner)
                if cur and curw + 4 + pw > inner:
                    rows_p.append(cur)
                    cur, curw = [], 0.0
                cur.append((t, s, pw))
                curw += (4 if curw else 0) + pw
            if cur:
                rows_p.append(cur)
            blocks.append({"jlabel": wrap(f"{jd['label']}({jd['req']})", FS_SUB - 0.5, inner), "pills": rows_p})
        h = PAD * 2 + len(label) * LH_LABEL + len(sub) * LH_SUB + sum(6 + len(bk["jlabel"]) * (LH_SUB - 1) + len(bk["pills"]) * (PILL_H + 4) for bk in blocks)
        fill_c, stroke, dash = KIND_STYLE[n.get("kind", "step")]
        nodes.append({"id": n["id"], "c": c, "r": float(r), "w": w, "h": h, "label": label, "sub": sub, "blocks": blocks,
                      "fill": fill_c, "stroke": stroke, "dash": dash, "x": xs[c]})
    nrows = int(max(n["r"] for n in nodes)) + 1
    row_h = [0.0] * nrows
    for n in nodes:
        k = round(n["r"])
        if n["r"] == k:
            row_h[k] = max(row_h[k], n["h"])
    for n in nodes:  # 반 칸 위치의 상자도 들어갈 만큼 양쪽 행을 늘립니다
        if n["r"] != round(n["r"]):
            lo, hi = int(n["r"]), int(n["r"]) + 1
            need = (n["h"] - ROW_GAP) / 2
            row_h[lo] = max(row_h[lo], need)
            if hi < nrows:
                row_h[hi] = max(row_h[hi], need)
    row_h = [max(h, 34) for h in row_h]
    starts = {g["rows"][0] for g in dg.get("groups", [])}
    tops, y = [], MARGIN
    for k in range(nrows):
        if k in starts:
            y += GROUP_HEAD
        tops.append(y)
        y += row_h[k] + ROW_GAP
    total_h = y - ROW_GAP + MARGIN + (8 if dg.get("groups") else 0)
    centers = [tops[k] + row_h[k] / 2 for k in range(nrows)]
    for n in nodes:
        lo = int(n["r"])
        cy = centers[lo] if n["r"] == lo else centers[lo] + (centers[min(lo + 1, nrows - 1)] - centers[lo]) * (n["r"] - lo)
        n["y"] = cy - n["h"] / 2
    groups = []
    for g in dg.get("groups", []):
        c0, c1 = g["cols"]
        r0, r1 = g["rows"]
        gx = xs[c0] - 10
        gw = xs[c1] + widths[c1] + 10 - gx
        gy = tops[r0] - GROUP_HEAD + 2
        bottom = max([tops[r1] + row_h[r1]] + [n["y"] + n["h"] for n in nodes if c0 <= n["c"] <= c1 and r0 <= n["r"] <= r1]) + 8
        groups.append({"x": gx, "y": gy, "w": gw, "h": bottom - gy, "label": wrap(g["label"], 12.5, gw - 16)[0], "full": g["label"]})
    total_h = max(total_h, max(g["y"] + g["h"] for g in groups) + MARGIN if groups else 0, max(n["y"] + n["h"] for n in nodes) + MARGIN)
    return {"w": total_w, "h": total_h, "nodes": nodes, "groups": groups, "by": {n["id"]: n for n in nodes}}


def svg(dg: dict, d, b, pid: str, inline: bool = False) -> str:
    L = layout(dg, d, b)
    by = L["by"]
    W, H = round(L["w"]), round(L["h"])
    desc = "; ".join(" ".join(n["label"] + n["sub"]) for n in L["nodes"])
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" class="dg"{f' style="max-width:{W}px"' if inline else ''} role="img" aria-labelledby="{pid}-t {pid}-d" '
           f'font-family="{FONT}">',
           f'<title id="{pid}-t">{esc(dg["title"])}</title><desc id="{pid}-d">{esc(desc)}</desc>',
           f'<defs><marker id="{pid}-a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
           f'<path d="M0 0L10 5L0 10z" fill="#57606a"/></marker></defs>',
           f'<rect width="{W}" height="{H}" fill="#ffffff"/>']
    for g in L["groups"]:
        out.append(f'<rect x="{g["x"]:.1f}" y="{g["y"]:.1f}" width="{g["w"]:.1f}" height="{g["h"]:.1f}" rx="8" fill="#f6f8fa" fill-opacity="0.55" stroke="#d0d7de" stroke-dasharray="4 3"/>'
                   f'<text x="{g["x"] + 8:.1f}" y="{g["y"] + 16:.1f}" font-size="12.5" font-weight="600" fill="#57606a">{esc(g["label"])}</text>')
    for e in dg["edges"]:
        a, z = by[e[0]], by[e[1]]
        link = len(e) > 2 and e[2] == "link"
        style = 'stroke="#8c959f" stroke-dasharray="3 3"' if link else f'stroke="#57606a" marker-end="url(#{pid}-a)"'
        if z["c"] > a["c"]:
            x1, y1 = a["x"] + a["w"], a["y"] + a["h"] / 2
            x2, y2 = z["x"] - 1.5, z["y"] + z["h"] / 2
            xm = x1 + GAP / 2
            d_ = f"M{x1:.1f} {y1:.1f}H{x2:.1f}" if abs(y1 - y2) < 0.5 else f"M{x1:.1f} {y1:.1f}H{xm:.1f}V{y2:.1f}H{x2:.1f}"
        else:
            x1 = a["x"] + a["w"] / 2
            d_ = f"M{x1:.1f} {a['y'] + a['h']:.1f}V{z['y'] - 1.5:.1f}"
        out.append(f'<path d="{d_}" fill="none" stroke-width="1.4" {style}/>')
    for n in L["nodes"]:
        x, y = n["x"], n["y"]
        dash = f' stroke-dasharray="{n["dash"]}"' if n["dash"] else ""
        out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{n["w"]}" height="{n["h"]:.1f}" rx="6" fill="{n["fill"]}" stroke="{n["stroke"]}" stroke-width="1.2"{dash}/>')
        cy = y + PAD
        for line in n["label"]:
            out.append(f'<text x="{x + PAD:.1f}" y="{cy + LH_LABEL - 5:.1f}" font-size="{FS_LABEL}" font-weight="600" fill="#1f2328">{esc(line)}</text>')
            cy += LH_LABEL
        for line in n["sub"]:
            out.append(f'<text x="{x + PAD:.1f}" y="{cy + LH_SUB - 4:.1f}" font-size="{FS_SUB}" fill="#424a53">{esc(line)}</text>')
            cy += LH_SUB
        for bk in n["blocks"]:
            cy += 6
            for line in bk["jlabel"]:
                out.append(f'<text x="{x + PAD:.1f}" y="{cy + LH_SUB - 5:.1f}" font-size="{FS_SUB - 0.5}" fill="#57606a">{esc(line)}</text>')
                cy += LH_SUB - 1
            for row in bk["pills"]:
                px = x + PAD
                for t, st, pw in row:
                    bg, fg = STATUS_COLOR[st]
                    out.append(f'<rect x="{px:.1f}" y="{cy + 2:.1f}" width="{pw:.1f}" height="{PILL_H}" rx="10" fill="{bg}" stroke="{fg}" stroke-width="1"/>'
                               f'<text x="{px + 7:.1f}" y="{cy + 16.5:.1f}" font-size="{FS_PILL}" font-weight="600" fill="{fg}">{esc(t)}</text>')
                    px += pw + 4
                cy += PILL_H + 4
    out.append("</svg>")
    return "".join(out)


# ---------------------------------------------------------------- 자리와 캡션
def placed(d, kind: str, key: str | None = None) -> list[dict]:
    want = kind if key is None else f"{kind}:{key}"
    return [g for g in d.diagrams if want in g["places"]]


def basis_text(dg: dict) -> str:
    return ", ".join(BASIS_WORD[x] for x in dg["basis"])


def file_name(dg: dict) -> str:
    return f"{FIG_DIR}/{dg['id']}.svg"


def files(d, b) -> dict[str, str]:
    return {file_name(g): svg(g, d, b, f"dg-{g['id']}") + "\n" for g in d.diagrams}


# ---------------------------------------------------------------- 검증
def fit_errors(d, b) -> list[str]:
    """추정 폭으로도 판정 표시가 상자 안에 들어가는지, 상자가 서로 겹치지 않는지 확인합니다."""
    errs = []
    for g in d.diagrams:
        try:
            L = layout(g, d, b)
        except Exception as e:  # 잘못된 정의는 validate 에서 따로 알립니다
            errs.append(f"data/diagrams.yaml {g['id']}: 배치 실패 {e}")
            continue
        for n in L["nodes"]:
            for row in [r for bk in n["blocks"] for r in bk["pills"]]:
                for t, _, pw in row:
                    if text_w(t, FS_PILL) + 14 > n["w"] - 2 * PAD:
                        errs.append(f"data/diagrams.yaml {g['id']}/{n['id']}: 판정 표시 '{t}'가 상자보다 넓습니다")
        for gr in L["groups"]:
            if text_w(gr["full"], 12.5) > gr["w"] - 16:
                errs.append(f"data/diagrams.yaml {g['id']}: 묶음 이름 '{gr['full']}'이 한 줄에 들어가지 않습니다")
        ns = L["nodes"]
        for i, a in enumerate(ns):
            for z in ns[i + 1:]:
                if a["c"] == z["c"] and not (a["y"] + a["h"] <= z["y"] or z["y"] + z["h"] <= a["y"]):
                    errs.append(f"data/diagrams.yaml {g['id']}: 상자 {a['id']}와 {z['id']}가 겹칩니다")
    return errs


def corpus(d, ref: str) -> str:
    if ref == "ranking":
        import build as b_
        rv = b_.ranking_view(d)
        parts = [rv["definition"], rv["candidates"], rv["limit"]] + [m["text"] for m in rv["methods"]] + [str(len(rv["rows"]))]
    elif ref.startswith("topic:"):
        t = d.topic_by_id[ref[6:]]
        parts = [t["conclusion"], t["conditions"], t["check"]] + t["details"] + list(t["cells"].values())
    else:
        r = d.req_by_id[ref[4:]]
        parts = []
        for e in r["services"].values():
            parts += [e["how"]] + e.get("constraints", []) + [ev.get("claim", "") for ev in e["evidence"]] + [q for ev in e["evidence"] for q in ev.get("quotes", [])]
    text = " ".join(parts)
    for w, n in NUM_WORDS.items():
        text = re.sub(rf"\b{w}\b", n, text)
    return text


NUM = re.compile(r"(?<![A-Za-z_\d])\d+(?:[.,]\d+)*")  # BM25, ts_rank 같은 이름 속 숫자는 빼고 봅니다


def validate(d) -> list[str]:
    errs = []
    core = {s["id"] for s in d.azure}
    cats = {c["id"] for c in d.categories}
    figs = {"v-prefilter", "v-table"}
    seen = set()
    for g in d.diagrams:
        w = f"data/diagrams.yaml {g['id']}"
        if g["id"] in seen:
            errs.append(f"{w}: 중복 ID")
        seen.add(g["id"])
        if len(g["nodes"]) > MAX_NODES:
            errs.append(f"{w}: 상자가 {len(g['nodes'])}개입니다. {MAX_NODES}개 이하로 나눕니다")
        for rid in g["requirements"]:
            if rid not in d.req_by_id:
                errs.append(f"{w}: 알 수 없는 요건 {rid}")
        for sid in g["sources"]:
            if sid not in d.sources:
                errs.append(f"{w}: 알 수 없는 출처 {sid}")
        for t in g["topics"]:
            if t not in d.topic_by_id:
                errs.append(f"{w}: 알 수 없는 확인 결과 주제 {t}")
        if "measured" in g["basis"] and not g["topics"]:
            errs.append(f"{w}: Azure 실측을 근거로 들려면 확인 결과 주제(topics)를 적습니다")
        for p in g["places"]:
            k, _, v = p.partition(":")
            ok = (k == "category" and v in cats) or (k == "topic" and v in d.topic_by_id) or (k == "figure" and v in figs) or p == "ranking"
            if not ok:
                errs.append(f"{w}: 알 수 없는 자리 {p}")
        ids = {n["id"] for n in g["nodes"]}
        if len(ids) != len(g["nodes"]):
            errs.append(f"{w}: 상자 ID가 겹칩니다")
        for n in g["nodes"]:
            c, _ = n["at"]
            if c >= len(g["col_widths"]):
                errs.append(f"{w}/{n['id']}: 열 {c}이 col_widths 밖입니다")
            for jd in node_judges(n):
                if jd["req"] not in d.req_by_id:
                    errs.append(f"{w}/{n['id']}: 알 수 없는 요건 {jd['req']}")
                elif jd["req"] not in g["requirements"]:
                    errs.append(f"{w}/{n['id']}: {jd['req']}를 그림의 requirements에도 적습니다")
                for s in jd.get("services", []):
                    if s not in core:
                        errs.append(f"{w}/{n['id']}: 비교 대상이 아닌 서비스 {s}")
            text = n["label"] + " " + n.get("sub", "")
            nums = [x for x in NUM.findall(re.sub(r"\{\w+\}", "", text))]
            if nums:
                ref = n.get("cite")
                if not ref:
                    errs.append(f"{w}/{n['id']}: 숫자가 있는 문장에는 cite로 출처를 적습니다")
                    continue
                if ref.startswith("topic:") and ref[6:] not in d.topic_by_id or ref.startswith("req:") and ref[4:] not in d.req_by_id:
                    errs.append(f"{w}/{n['id']}: 알 수 없는 cite {ref}")
                    continue
                src = corpus(d, ref)
                for x in nums:
                    if not re.search(rf"(?<![\d.]){re.escape(x)}(?![\d])", src):
                        errs.append(f"{w}/{n['id']}: 숫자 {x}가 출처({ref}) 문장에 없습니다")
        for e in g["edges"]:
            if e[0] not in ids or e[1] not in ids:
                errs.append(f"{w}: 화살표 {e} 의 상자가 없습니다")
                continue
            a = next(n for n in g["nodes"] if n["id"] == e[0])
            z = next(n for n in g["nodes"] if n["id"] == e[1])
            if z["at"][0] < a["at"][0] or (z["at"][0] == a["at"][0] and z["at"][1] <= a["at"][1]):
                errs.append(f"{w}: 화살표 {e} 는 오른쪽이나 아래로만 그립니다")
        for gr in g.get("groups", []):
            if gr["cols"][1] >= len(g["col_widths"]):
                errs.append(f"{w}: 묶음 '{gr['label']}'의 열이 밖입니다")
    return errs
