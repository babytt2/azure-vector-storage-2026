"""고객용 정적 가이드(site/index.html) 생성기.

scripts/build.py 의 generate()가 호출합니다. 모든 내용과 수치는 data/·poc/ 원천과 원본 결과 JSON에서 읽으며,
손으로 옮긴 숫자를 두지 않습니다. 외부 스크립트·글꼴·이미지 없이 한 파일로 열리는 자체 완결 HTML을 만듭니다.
운영 기록과 리소스 이름 같은 내부 정보는 넣지 않습니다.
"""
from __future__ import annotations

import html
import json
import re
from collections import defaultdict

SITE_PAGE = "site/index.html"

GLYPH = {"supported": "✓", "partial": "◐", "workaround": "⤳", "not-supported": "✕", "unverified": "?", "needs-confirmation": "⏳", "out-of-scope": "–"}
WORD = {"supported": "지원", "partial": "부분 지원", "workaround": "대체 구성", "not-supported": "미지원", "unverified": "미확인", "needs-confirmation": "추가 확인 필요", "out-of-scope": "범위 밖"}
COUNT_WORD = {1: "한", 2: "두", 3: "세", 4: "네"}
MODE_LABEL = {"exhaustive_prefilter": "정확 검색 + preFilter", "hnsw_prefilter": "HNSW + preFilter", "hnsw_postfilter": "HNSW + postFilter"}


# 영문 이름 뒤 조사: 끝소리에 받침이 있는지(그리고 ㄹ인지). 목록에 없는 이름은 끝 글자로 추정합니다.
BATCHIM = {"PG Flexible": "ㄹ", "PostgreSQL": "ㄹ", "DiskANN": "o", "pg_trgm": "o", "halfvec": "o", "Blob": "o", "pg_diskann": "o", "Layout": "o",
           "AI Search": "", "HorizonDB": "", "BM25": "", "RLS": "", "HNSW": "", "preFilter": "", "postFilter": "", "pgvector": "", "Nori": "", "RRF": ""}
LETTER_BATCHIM = {"L": "ㄹ", "M": "o", "N": "o", "R": "ㄹ"}
DIGIT_BATCHIM = {"0": "o", "1": "ㄹ", "3": "o", "6": "o", "7": "ㄹ", "8": "ㄹ"}
JOSA = {"와": ("과", "와"), "과": ("과", "와"), "는": ("은", "는"), "은": ("은", "는"), "를": ("을", "를"), "을": ("을", "를"),
        "가": ("이", "가"), "이": ("이", "가"), "로": ("으로", "로"), "으로": ("으로", "로")}


def final_sound(word: str) -> str:
    """'' 받침 없음, 'ㄹ' ㄹ 받침, 'o' 그 밖의 받침."""
    for k, v in BATCHIM.items():
        if word.endswith(k):
            return v
    ch = word.rstrip()[-1]
    if "가" <= ch <= "힣":
        jong = (ord(ch) - 0xAC00) % 28
        return "" if jong == 0 else ("ㄹ" if jong == 8 else "o")
    if ch.isdigit():
        return DIGIT_BATCHIM.get(ch, "")
    if ch.isupper():
        return LETTER_BATCHIM.get(ch, "")
    return ""


def josa(word: str, particle: str) -> str:
    """josa('PG Flexible', '와') → 'PG Flexible과'."""
    with_b, without_b = JOSA[particle]
    fs = final_sound(word)
    if particle in ("로", "으로"):
        return word + ("로" if fs in ("", "ㄹ") else "으로")
    return word + (with_b if fs else without_b)


def esc(s) -> str:
    return html.escape(str(s), quote=True)


def inline(s) -> str:
    """원천 문장의 `코드`와 **강조**만 HTML로 바꿉니다."""
    t = esc(s)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", t)
    return t


def stack(table: str) -> str:
    """thead의 열 이름을 tbody 칸마다 data-label로 붙여, 좁은 화면에서 행을 카드처럼 쌓을 수 있게 합니다."""
    head = re.search(r"<thead>(.*?)</thead>", table, re.S)
    if not head:
        return table
    labels = [re.sub(r"<[^>]+>", " ", re.sub(r'<span class="sub">.*?</span>', "", x)).strip() for x in re.findall(r"<th[^>]*>(.*?)</th>", head.group(1), re.S)]

    def row(m):
        i = [0]

        def cell(c):
            lab = labels[i[0]] if i[0] < len(labels) else ""
            i[0] += 1
            return f'<{c.group(1)} data-label="{html.escape(lab, quote=True)}"{c.group(2)}><div class="cv">{c.group(3)}</div></{c.group(1)}>'
        return re.sub(r"<(td|th)((?:\s[^>]*)?)>(.*?)</\1>", cell, m.group(0), flags=re.S)
    body = re.sub(r"<tr>.*?</tr>", row, table.split("<tbody>", 1)[1], flags=re.S)
    return table.split("<tbody>", 1)[0].replace('class="t', 'class="t stack', 1) + "<tbody>" + body


def sid_slug(x: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", x.lower()).strip("-")


VM_CLASS = {"doc": "vm-doc", "doc+measured": "vm-dm", "measured": "vm-m"}
VM_WORD = {"doc": "문서", "doc+measured": "문서+실측", "measured": "실측"}


def badge(status: str, e: dict | None = None, interp=None, method=None, topic=None) -> str:
    """판정 배지와 확인 방법. 실측이 들어간 확인 방법은 해당 확인 결과(#r-주제)로 연결합니다."""
    marks = ""
    if e is not None:
        if e.get("preview"):
            marks += '<sup class="mk" title="Preview 기능에 기대는 판정">P</sup>'
        if interp and interp(e):
            marks += '<sup class="mk" title="공식 사실에서 설계 해석이나 계산으로 이끌어 낸 판정">†</sup>'
    vm = ""
    if method:
        m = method[0]
        if m == "doc":
            vm = f'<span class="vm vm-doc" title="공식 문서로 판정">{VM_WORD[m]}</span>'
        else:
            tip = "공식 문서로 판정하고 Azure 측정으로 동작을 확인" if m == "doc+measured" else "공식 문서로 정할 수 없어 Azure 측정으로 판정"
            vm = f'<a class="vm {VM_CLASS[m]}" href="#r-{topic}" title="{tip}">{VM_WORD[m]}</a>'
    return (f'<span class="st st-{status}"><span class="g" aria-hidden="true">{GLYPH[status]}</span>{WORD[status]}</span>{marks}{vm}')


class Site:
    def __init__(self, d, st, b):
        self.d, self.st, self.b = d, st, b
        self.core = d.azure
        self.used_sources: set[str] = set()
        self.fig_cards: list[dict] = []

    def register_fig(self, fig_id: str, f: dict, title: str, lines: list[str]) -> None:
        self.fig_cards.append({"id": fig_id, "finding": f, "title": title, "lines": lines})

    # ------------------------------------------------------------ 공통 조각
    def svc_short(self, sid: str) -> str:
        s = self.d.services.get(sid)
        return s["short"] if s else ("공통" if sid == "general" else sid)

    def link_reqs(self, html: str) -> str:
        """이미 이스케이프한 문장 속 요건 ID를 요건 상세로 연결합니다."""
        return re.sub(r"(?<![#/A-Za-z0-9_-])([A-Z]{2,4}-\d{2})(?![A-Za-z0-9_-])",
                      lambda m: f'<a href="#req-{sid_slug(m.group(1))}">{m.group(1)}</a>' if m.group(1) in self.d.req_by_id else m.group(1), html)

    def chip_req(self, rid: str) -> str:
        r = self.d.req_by_id[rid]
        return f'<a class="chip req" href="#req-{sid_slug(rid)}" title="{esc(r["title"])}">{esc(rid)}</a>'

    def chips(self, label: str, items: list[str], fn) -> str:
        if not items:
            return ""
        return f'<p class="chips"><span class="cl">{esc(label)}</span> ' + " ".join(fn(x) for x in items) + "</p>"

    def section(self, sid: str, title: str, body: str, kicker: str = "") -> str:
        k = f'<p class="kicker">{esc(kicker)}</p>' if kicker else ""
        return f'<section id="{sid}" class="sec" data-nav>{k}<h2><a class="hl" href="#{sid}">{esc(title)}</a></h2>{body}</section>'

    def next_link(self, target: str, label: str) -> str:
        return f'<p class="next"><a href="#{target}">다음 단계: {esc(label)} →</a></p>'

    def cell_badge(self, rid: str, sid: str) -> str:
        e = self.st["eff"][rid][sid]
        return badge(e["status"], e, self.b.interpretive_only, method=self.b.verify_method(self.d, rid, sid, e), topic=self.topic(rid, sid, e))

    def topic(self, rid, sid, e):
        m, fs = self.b.verify_method(self.d, rid, sid, e)
        return self.b.topic_for(self.d, rid, fs) if m != "doc" else None

    def svc_head(self) -> str:
        return "".join(f'<th scope="col">{esc(s["short"])}</th>' for s in self.core)

    def legend(self) -> str:
        return ('<p class="legend">' + " ".join(badge(k) for k in self.b.STATUS_ORDER if k != "out-of-scope")
                + ' <span class="vm vm-doc">문서</span> <span class="vm vm-dm">문서+실측</span> <span class="vm vm-m">실측</span>'
                + ' <a class="muted" href="#about-status">기호 설명</a></p>')

    # ------------------------------------------------------------ ① 시작
    def start(self) -> str:
        d, t = self.d, self.d.tree
        a_, b_, c_ = (x["short"] for x in self.core)
        lead = (f'<p class="lead">신규 비정형 문서 RAG에서 벡터 저장소를 고르는 가이드입니다. 비교 대상은 <strong>{esc(a_)}</strong>, <strong>{esc(b_)}</strong>, <strong>{esc(c_)}</strong>입니다. '
                '이 가이드로 정할 수 있는 것은 세 가지입니다. 고객에게 꼭 필요한 기능으로 어떤 서비스가 남는지, 남은 서비스가 어떤 조건을 지켜야 하는지, 그리고 고객 데이터로 무엇을 먼저 시험할지입니다. 판정은 공식 문서를 기준으로 하고, 문서에 설명이 없거나 문서끼리 다른 칸은 Korea Central에서 합성 데이터로 측정해 정했습니다. 칸마다 확인 방법을 표시했습니다. '
                f'{esc(josa(a_, "는"))} 원본과 별도로 두는 검색 사본이고, {esc(josa(b_, "와"))} {esc(josa(c_, "는"))} 업무 데이터가 있는 DB 안에서 바로 검색합니다.</p>')
        steps = ('<ol class="flow" aria-label="결정 순서">'
                 '<li><a href="#step1"><span class="fn">1단계</span><span class="fl2">범위 확인</span><span class="fd2">기존 API를 그대로 유지해야 하나요?</span></a></li>'
                 f'<li><a href="#gate-table"><span class="fn">2단계</span><span class="fl2">필수 기능</span><span class="fd2">관문 {len(t["gates"])}개에서 꼭 필요한 요건만 고릅니다</span></a></li>'
                 '<li><a href="#gate-picker"><span class="fn">결과</span><span class="fl2">남은 후보</span><span class="fd2">통과, 조건부, 보류, 탈락</span></a></li>'
                 '<li><a href="#sizing"><span class="fn">3단계</span><span class="fl2">규모·비용</span><span class="fd2">남은 후보끼리만 비교합니다</span></a></li>'
                 '<li><a href="#before"><span class="fn">마지막</span><span class="fl2">고객 데이터 PoC</span><span class="fd2">고객 문서와 질의로 시험합니다</span></a></li></ol>')
        sc = "".join(f'<tr><td>{inline(x["situation"])}</td><td>{inline(x["start_with"])}</td><td><a href="#path-{sid_slug(x["id"])}">예시 경로 보기</a></td></tr>' for x in t["scenarios"])
        sc_table = (f'<div class="tw"><table class="t"><caption>이런 상황이라면 먼저 검토할 구성</caption><thead><tr><th scope="col">고객 상황</th><th scope="col">먼저 검토할 구성</th><th scope="col">경로</th></tr></thead><tbody>{sc}</tbody></table></div>')
        rows = "".join(f'<tr><th scope="row"><a href="#r-{tp["id"]}">{esc(tp["title"])}</a></th>' + "".join(f"<td>{inline(tp['cells'][s['id']])}</td>" for s in self.core) + "</tr>" for tp in d.topics)
        res_table = (f'<div class="tw"><table class="t cmp"><caption>선택을 가르는 확인 결과(같은 합성 데이터로 측정)</caption><thead><tr><th scope="col">주제</th>{self.svc_head()}</tr></thead><tbody>{rows}</tbody></table></div>')
        cards = "".join(f'<a class="fcard" href="#{c["id"]}"><span class="ft">{esc(c["title"])}</span>' + "".join(f'<span class="fl">{esc(x)}</span>' for x in c["lines"]) + '<span class="fgo">그림과 표 보기 →</span></a>'
                        for c in self.fig_cards)
        body = (lead + '<h3 id="start-order">결정 순서</h3>' + steps + '<h3 id="start-situations">세 서비스를 먼저 검토할 상황</h3>' + sc_table
                + '<h3 id="start-results">선택을 가르는 확인 결과</h3><p class="muted">주제를 누르면 결론, 조건, 고객 환경에서 확인할 점을 볼 수 있습니다. 측정의 공통 조건은 <a href="#premises">읽는 법</a>에 있습니다. '
                + self.rank_note() + '</p>'
                + (f'<div class="fcards">{cards}</div>' if cards else "") + res_table + self.next_link("step1", "1단계 범위 확인"))
        return self.section("start", "이 가이드로 정할 수 있는 것", body, "시작")

    # ------------------------------------------------------------ ② 1단계 범위 확인
    def step1(self) -> str:
        t = self.d.tree
        entry = "".join(f'<tr><th scope="row" id="{sid_slug(n["id"])}">{esc(n["id"])}</th><td>{inline(n["question"])}</td><td>{inline(n["outcome"])}'
                        + (' 기능별 대응은 <a href="#aws">AWS에서 옮길 때</a>에 있습니다.' if n.get("see_also") == "aws-mapping" else "") + '</td>'
                        f'<td>{" ".join(self.chip_req(x) for x in n["requirements"])}</td></tr>' for n in t["entry"]["nodes"])
        pr = "".join(f"<li>{inline(x)}</li>" for x in t["principles"])
        nw = COUNT_WORD.get(len(t["entry"]["nodes"]), len(t["entry"]["nodes"]))
        body = (f'<p class="q">{inline(t["first_question"])}</p>'
                f'<p>답에 따라 DB에서 바로 검색해야 하는지, 검색 사본을 둘 수 있는지가 갈립니다. 이어서 아래 {nw} 질문을 묻습니다. 하나라도 해당하면 이 가이드의 비교 범위 밖 경로로 안내합니다.</p>'
                '<div class="tw"><table class="t"><thead><tr><th scope="col">ID</th><th scope="col">질문</th><th scope="col">해당하면</th><th scope="col">요건</th></tr></thead><tbody>'
                + entry + f"</tbody></table></div><p>{nw} 질문에 모두 해당하지 않으면 2단계로 갑니다.</p>"
                + f'<details class="ev"><summary>판단 원칙</summary><ul>{pr}</ul></details>' + self.next_link("gate-table", "2단계 필수 기능"))
        return self.section("step1", "1단계 범위 확인", body, "선택 단계")

    # ------------------------------------------------------------ ③ 2단계 필수 기능(선택표)
    def picker_data(self) -> str:
        reqs = {}
        for g in self.d.tree["gates"]:
            for rid in g["requirements"]:
                r = self.d.req_by_id[rid]
                reqs[rid] = {"t": r["title"], "g": g["id"], "s": {s["id"]: {"st": self.st["eff"][rid][s["id"]]["status"],
                                                                             "how": re.split(r"(?<=다\.)\s", self.st["eff"][rid][s["id"]]["how"], maxsplit=1)[0]}
                                                                for s in self.core}}
        data = {"svc": [{"id": s["id"], "short": s["short"], "name": s["name"]} for s in self.core], "req": reqs,
                "word": WORD, "result": self.b.SELECT_RESULT}
        return json.dumps(data, ensure_ascii=False).replace("</", "<\\/")

    def gate_ns(self, g: dict) -> str:
        """문서의 2단계 흐름도와 같은 정보: 관문별 미지원 요건 수."""
        ko = [f"{s['short']} {n}" for s in self.core if (n := sum(1 for r in g["requirements"] if self.st["eff"][r][s["id"]]["status"] == "not-supported"))]
        return "미지원 요건 수: " + ", ".join(ko) if ko else "미지원 요건 없음"

    def gates(self) -> str:
        parts = ['<p>관문마다 고객에게 <strong>꼭 필요한 요건만</strong> 체크합니다. 고른 요건 중 하나라도 미지원이면 그 서비스는 탈락합니다. 미확인이나 추가 확인 필요가 있으면 확인될 때까지 보류합니다. '
                 '부분 지원이나 대체 구성이 있으면 그 조건을 받아들일 때만 조건부로 남습니다. 요건 ID를 누르면 적용 방법, 제약, 근거를 볼 수 있습니다.</p>', self.legend()]
        res = "".join(f'<div class="pk-svc" data-svc="{s["id"]}"><p class="pk-name">{esc(s["short"])}</p><p class="pk-res">—</p><ul class="pk-why"></ul></div>' for s in self.core)
        parts.append(f'<div id="gate-picker" class="picker" aria-live="polite"><p class="pk-title">선택한 필수 요건 <span id="pk-count">0</span>개의 결과 '
                     f'<button type="button" id="pk-reset" class="pk-btn">선택 지우기</button></p><div class="pk-grid">{res}</div><p id="pk-summary" class="pk-sum">필수 요건을 체크하면 서비스별 결과가 여기에 나옵니다.</p>'
                     '<noscript><p class="muted">이 결과 계산에는 스크립트가 필요합니다. 아래 표의 판정으로 같은 규칙을 직접 적용할 수 있습니다.</p></noscript></div>')
        for g in self.d.tree["gates"]:
            rows = "".join(f'<tr><td class="pk-c"><input type="checkbox" class="pick" value="{esc(r)}" id="pick-{sid_slug(r)}" aria-label="{esc(r)} 필수"></td>'
                           f'<th scope="row"><a href="#req-{sid_slug(r)}">{esc(r)}</a></th><td><label for="pick-{sid_slug(r)}">{esc(self.d.req_by_id[r]["title"])}</label></td>'
                           + "".join(f"<td>{self.cell_badge(r, s['id'])}</td>" for s in self.core) + "</tr>" for r in g["requirements"])
            parts.append(f'<h3 id="gate-{sid_slug(g["id"])}">{esc(g["id"])} {esc(g["title"])}</h3><p class="q">{inline(g["question"])}</p>'
                         + (f'<p class="muted">고르는 법: {inline(g["hint"])}</p>' if g.get("hint") else "")
                         + f'<p class="muted">{esc(self.gate_ns(g))}</p>'
                         + f'<div class="tw"><table class="t gate"><thead><tr><th scope="col"><span class="vh">필수</span>필수</th><th scope="col">ID</th><th scope="col">요건</th>{self.svc_head()}</tr></thead><tbody>{rows}</tbody></table></div>')
        rt = self.d.tree["routing"]
        out = {o["id"]: o for o in rt["outcomes"]}
        rr = "".join(f'<tr><th scope="row">{esc(n["id"])}</th><td>{inline(n["question"])}</td><td>{inline(out[n["yes"]]["label"]) if n["yes"] in out else "질문 " + esc(n["yes"])}</td>'
                     f'<td>{inline(out[n["no"]]["label"]) if n["no"] in out else "질문 " + esc(n["no"])}</td></tr>' for n in rt["nodes"])
        parts.append(f'<h3 id="gate-routing">남은 후보가 둘 이상일 때 먼저 시험할 서비스</h3><p>{inline(rt["note"])}</p>'
                     f'<div class="tw"><table class="t"><thead><tr><th scope="col">질문</th><th scope="col">내용</th><th scope="col">예</th><th scope="col">아니요</th></tr></thead><tbody>{rr}</tbody></table></div>')
        parts.append(f'<script type="application/json" id="pick-data">{self.picker_data()}</script>' + self.next_link("sizing", "3단계 규모·비용"))
        return self.section("gate-table", "2단계 필수 기능", "".join(parts), "선택 단계")

    # ------------------------------------------------------------ ④ 3단계 규모·비용
    def sizing(self) -> str:
        sz = self.d.tree["sizing"]
        rows = "".join(f'<tr><th scope="row"><a href="#req-{sid_slug(r)}">{esc(r)}</a></th><td>{esc(self.d.req_by_id[r]["title"])}</td>'
                       + "".join(f"<td>{self.cell_badge(r, s['id'])}</td>" for s in self.core) + "</tr>" for r in sz["requirements"])
        body = ('<p>2단계를 통과한 후보에만 적용합니다. 필수 기능을 빼서 낮아진 가격은 비교하지 않습니다.</p><ul>' + "".join(f"<li>{inline(p)}</li>" for p in sz["principles"]) + "</ul>"
                f'<div class="tw"><table class="t gate"><thead><tr><th scope="col">ID</th><th scope="col">요건</th>{self.svc_head()}</tr></thead><tbody>{rows}</tbody></table></div>'
                + self.next_link("paths", "상황별 예시 경로"))
        return self.section("sizing", "3단계 규모·비용", body, "선택 단계")

    # ------------------------------------------------------------ ⑤ 상황별 예시 경로
    def paths(self) -> str:
        d, t = self.d, self.d.tree
        out = ['<p>상황마다 필수로 고른 요건이 결정 트리를 어떻게 지나는지 보여 줍니다. 결과는 2단계 선택표와 같은 규칙으로 계산했습니다.</p>']
        for sc in t["scenarios"]:
            gate_ids = [r for r in sc["requirements"] if d.req_by_id[r]["stage"] == "gate"]
            _, rows, summary = self.b.select_rows(d, gate_ids)
            stops = []
            for g in [x for x in t["entry"]["nodes"] + t["gates"] if set(x["requirements"]) & set(sc["requirements"])]:
                stops.append(f'<li><span class="pid">{esc(g["id"])}</span> {esc(g["title"])} ' + " ".join(self.chip_req(r) for r in g["requirements"] if r in sc["requirements"]) + "</li>")
            sizing = [r for r in sc["requirements"] if d.req_by_id[r]["stage"] == "sizing"]
            if sizing:
                stops.append('<li><span class="pid">3단계</span> 규모·비용 ' + " ".join(self.chip_req(r) for r in sizing) + "</li>")
            res = []
            for row in rows:
                why = []
                for k, lab in (("eliminated_by", "미지원"), ("unverified", "미확인"), ("needs_confirmation", "추가 확인 필요"), ("partial", "부분 지원"), ("extra_setup", "대체 구성")):
                    if row[k]:
                        why.append(f"{lab} " + " ".join(self.chip_req(r) for r in row[k]))
                res.append(f'<li class="pr pr-{row["result_key"]}"><strong>{esc(self.svc_short(row["service"]))}</strong> <span class="prw">{esc(row["result"])}</span> {"; ".join(why)}</li>')
            out.append(f'<article class="path" id="path-{sid_slug(sc["id"])}"><h3>{inline(sc["situation"])}</h3><p><strong>먼저 검토할 구성</strong> {inline(sc["start_with"])}</p>'
                       f'<ol class="stops">{"".join(stops)}</ol><ul class="pres">{"".join(res)}</ul><p><strong>결과</strong> {inline(summary)}</p><p class="muted"><strong>추천이 바뀌는 조건</strong> {inline(sc["changes_when"])}</p></article>')
        out.append(self.next_link("results", "확인 결과"))
        return self.section("paths", "상황별 예시 경로", "".join(out), "선택 단계")

    # ------------------------------------------------------------ ⑥ 확인 결과
    def topic_box(self, tid: str) -> str:
        tp = self.d.topic_by_id[tid]
        return (f'<div class="answer"><span class="tag">결론</span><p>{inline(tp["conclusion"])}</p></div>'
                f'<p class="muted"><a href="#r-{tid}">결과 설명으로 돌아가기</a></p>')

    def figures(self, kind: str, key: str | None = None) -> str:
        """개념도(인라인 SVG)와 캡션. 문서의 docs/figures/*.svg 와 같은 정의에서 만듭니다."""
        import diagrams
        out = []
        for dg in diagrams.placed(self.d, kind, key):
            if kind == "topic" and any(p.startswith("figure:") for p in dg["places"]):
                continue  # 측정 그림 화면에 이미 넣었으므로 같은 화면에 두 번 넣지 않습니다
            pid = f"dg-{dg['id']}-{sid_slug(kind + '-' + (key or ''))}"
            sv = diagrams.svg(dg, self.d, self.b, pid, inline=True)
            out.append(f'<figure class="dgf" id="{pid}"><div class="fig">{sv}</div><figcaption><strong>{esc(dg["title"])}</strong> {inline(dg["summary"])} '
                       f'근거: {esc(diagrams.basis_text(dg))}.' + (" 관련 요건: " + ", ".join(f'<a href="#req-{sid_slug(x)}">{esc(x)}</a>' for x in dg["requirements"]) + "." if dg["requirements"] else "") + "</figcaption></figure>")
        return "".join(out)

    def rank_note(self) -> str:
        t = inline(self.b.RANKING_NOTE.format(title=self.d.ranking["title"], href="#ranking-method"))
        return re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', t)

    def results(self) -> str:
        d = self.d
        rows = "".join(f'<tr><th scope="row"><a href="#r-{tp["id"]}">{esc(tp["title"])}</a></th>' + "".join(f"<td>{inline(tp['cells'][s['id']])}</td>" for s in self.core) + "</tr>" for tp in d.topics)
        parts = ['<p>Azure에서 측정한 주제마다 최종 결과를 하나씩 정리했습니다. 각 주제는 결론, 조건, 고객 환경에서 확인할 점 순서입니다. 측정의 공통 조건은 <a href="#premises">읽는 법</a>에 있습니다. '
                 + self.rank_note() + '</p>',
                 f'<div class="tw"><table class="t cmp"><caption>주제별 요약</caption><thead><tr><th scope="col">주제</th>{self.svc_head()}</tr></thead><tbody>{rows}</tbody></table></div>']
        rv = self.b.ranking_view(d)
        ko = next(c for c in d.poc["cases"] if c["id"] == "KO")
        qrows = "".join(f'<tr><td>{inline(r["type"])}</td><td>{inline(r["query"])}</td><td>{"<br>".join(inline(x) for x in r["answer"])}</td><td>{"<br>".join(inline(x) for x in r["confusable"])}</td></tr>' for r in rv["rows"])
        parts.append(f'<article class="topic" id="ranking-method"><h3><a class="hl" href="#ranking-method">{esc(rv["title"])}</a></h3>'
                     f'<div class="answer"><span class="tag">정의</span><p>{inline(rv["definition"])}</p></div><p>{inline(rv["candidates"])}</p>{self.figures("ranking")}'
                     f'<div class="tw"><table class="t"><caption>질의별 정답 청크와 헷갈리기 쉬운 문서</caption><thead><tr><th scope="col">질의 유형</th><th scope="col">질의</th><th scope="col">정답 청크</th><th scope="col">헷갈리기 쉬운 문서</th></tr></thead><tbody>{qrows}</tbody></table></div>'
                     f'<p>방식별 순위 기준은 다음과 같습니다.</p><ul>{"".join(f"<li><strong>{esc(m['name'])}</strong> {inline(m['text'])}</li>" for m in rv["methods"])}</ul>'
                     f'<p><span class="tag lim">한계</span> {inline(rv["limit"])} 고객 데이터로 확인할 항목은 <a href="#poc-{self.b.slug(ko["id"])}">{esc(ko["title"])}</a>에 있습니다.</p></article>')
        for tp in d.topics:
            fig = (f'<a class="figbtn" href="#{tp["figure"]}">그림으로 보기</a>' if tp.get("figure") else "")
            parts.append(f'<article class="topic" id="r-{tp["id"]}"><h3><a class="hl" href="#r-{tp["id"]}">{esc(tp["title"])}</a></h3><p class="q">{inline(tp["question"])}</p>'
                         f'<div class="answer"><span class="tag">결론</span><p>{inline(tp["conclusion"])}</p>{fig}</div>'
                         f'<ul>{"".join(f"<li>{inline(x)}</li>" for x in tp["details"])}</ul>'
                         f'<p><span class="tag lim">조건</span> {inline(tp["conditions"])}</p><p><span class="tag adv">고객 환경에서 확인할 점</span> {inline(tp["check"])}</p>'
                         + self.figures("topic", tp["id"]) + self.chips("관련 요건", tp["requirements"], self.chip_req) + "</article>")
        return self.section("results", "확인 결과", "".join(parts), "확인 결과")

    def fig_prefilter(self) -> str:
        f = self.d.az_by_id.get("OBS-35")
        path = self.b.ROOT / "data" / "figures" / "ai-search-scale.json"
        if not f or not path.exists():
            return ""
        raw = json.loads(path.read_text(encoding="utf-8"))
        agg: dict = {}
        for s in raw["summary"]:
            a = agg.setdefault((s["selectivity"], s["mode"]), {"req": 0, "ok": 0, "zero": 0, "under": 0, "viol": 0, "ret": [], "rec": [], "minret": 10, "minrec": 1.0, "reps": 0})
            a["req"] += s["requests"]
            a["ok"] += s["status_counts"].get("200", 0)
            a["zero"] += s["ok_zero_result"]
            a["under"] += s["under_k_ok"]
            a["viol"] += s["violations"]
            a["ret"].append(s["avg_returned_ok"] * s["requests"])
            a["rec"].append(s["avg_recall_vs_local_exact"] * s["requests"])
            a["minret"] = min(a["minret"], s["min_returned_ok"])
            a["minrec"] = min(a["minrec"], s["min_recall_vs_local_exact"])
            a["reps"] += 1
        for a in agg.values():
            a["avg_ret"] = sum(a["ret"]) / a["req"]
            a["avg_rec"] = sum(a["rec"]) / a["req"]
        sels = [k for k in raw["selectivity"] if k in ("1%", "0.1%")]
        modes = list(MODE_LABEL)
        reps = agg[(sels[0], modes[0])]["reps"]
        k = 10
        # 막대 그림: 같은 조건의 측정만 두 패널로(좁은 화면에서는 위아래로 쌓임)
        W, H, pad, ph, y0 = 380, 262, 40, 170, 18
        bw, gap = 24, 6
        fills = {"exhaustive_prefilter": "var(--c-bar1)", "hnsw_prefilter": "url(#dots)", "hnsw_postfilter": "url(#hatch)"}
        defs = ('<defs><pattern id="hatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="6" height="6" fill="var(--c-bar3bg)"/><line x1="0" y1="0" x2="0" y2="6" stroke="var(--c-bar3)" stroke-width="3"/></pattern>'
                '<pattern id="dots" width="6" height="6" patternUnits="userSpaceOnUse"><rect width="6" height="6" fill="var(--c-bar2bg)"/><circle cx="3" cy="3" r="1.6" fill="var(--c-bar2)"/></pattern></defs>')
        panels = []
        for pi, (metric, top, title) in enumerate((("avg_ret", k, f"평균 반환 건수(요청 k={k})"), ("avg_rec", 1.0, "Recall@10(정확한 상위 10건과 겹친 비율)"))):
            svg = [f'<svg class="chart sm" viewBox="0 0 {W} {H}" role="img" aria-labelledby="fp-t{pi}"><title id="fp-t{pi}">{esc(title)}: '
                   + "; ".join(f"조건에 맞는 문서 {sel}: " + ", ".join(f"{MODE_LABEL[m]} {agg[(sel, m)][metric]:.2f}" for m in modes) for sel in sels) + "</title>" + (defs if pi == 0 else "")]
            panel_w = W - pad - 8
            for gi in range(5):
                v = top * gi / 4
                y = y0 + ph - ph * gi / 4
                lab = f"{v:g}" if metric == "avg_ret" else f"{v:.2f}"
                svg.append(f'<line class="grid" x1="{pad}" y1="{y:.1f}" x2="{pad + panel_w:.1f}" y2="{y:.1f}"/><text class="ax" x="{pad - 6}" y="{y + 4:.1f}" text-anchor="end">{lab}</text>')
            gw = panel_w / len(sels)
            for si, sel in enumerate(sels):
                gx = pad + si * gw + (gw - bw * len(modes) - gap * (len(modes) - 1)) / 2
                for mi, m in enumerate(modes):
                    v = agg[(sel, m)][metric]
                    h = ph * v / top
                    bx = gx + mi * (bw + gap)
                    svg.append(f'<rect x="{bx:.1f}" y="{y0 + ph - h:.1f}" width="{bw}" height="{max(h, 0.8):.1f}" fill="{fills[m]}" stroke="var(--c-ink)" stroke-width="0.6"/>')
                    vt = f"{v:.1f}" if metric == "avg_ret" else f"{v:.2f}"
                    svg.append(f'<text class="val" x="{bx + bw / 2:.1f}" y="{y0 + ph - h - 5:.1f}" text-anchor="middle">{vt}</text>')
                cx = pad + si * gw + gw / 2
                svg.append(f'<text class="xl" x="{cx:.1f}" y="{y0 + ph + 22}" text-anchor="middle">조건에 맞는 문서 {esc(sel)}</text>'
                           f'<text class="ax" x="{cx:.1f}" y="{y0 + ph + 40}" text-anchor="middle">허용 문서 {raw["selectivity"][sel]["eligible_rows"]:,}건</text>')
            svg.append("</svg>")
            panels.append(f'<div class="panel"><p class="pt">{esc(title)}</p>{"".join(svg)}</div>')
        sw = {"exhaustive_prefilter": "sw1", "hnsw_prefilter": "sw2", "hnsw_postfilter": "sw3"}
        legend_html = '<ul class="flegend">' + "".join(f'<li><span class="sw {sw[m]}" aria-hidden="true"></span>{esc(MODE_LABEL[m])}</li>' for m in modes) + "</ul>"
        svg = ['<div class="panels">' + "".join(panels) + "</div>" + legend_html]
        rows = []
        for sel in raw["selectivity"]:
            for m in modes:
                a = agg[(sel, m)]
                rows.append(f"<tr><td>{esc(sel)}</td><td>{esc(MODE_LABEL[m])}</td><td class='n'>{a['req']:,}</td><td class='n'>{a['ok']:,}</td>"
                            f"<td class='n'>{a['avg_ret']:.2f}</td><td class='n'>{a['minret']}</td><td class='n'>{a['zero']:,}</td><td class='n'>{a['avg_rec']:.3f}</td><td class='n'>{a['minrec']:.2f}</td><td class='n'>{a['viol']}</td></tr>")
        cons = raw.get("consistency", {}).get("by_selectivity_mode", {})
        same = sum(v["queries_with_identical_ids_in_all_7_runs"] for v in cons.values())
        total_q = sum(v["queries"] for v in cons.values())
        hnsw = (raw.get("index_effective_hnsw") or [{}])[0].get("hnswParameters", {})
        phases = []
        for ph_ in raw["phases"]:
            if not phases or phases[-1][0] != ph_["phase"]:
                phases.append([ph_["phase"], ph_["seconds_after_full_count"], 0])
            phases[-1][2] += 1
        when = "·".join(("적재 직후" if sec_ < 60 else f"{round(sec_ / 60)}분 뒤") + f" {n_}회" for _, sec_, n_ in phases)
        total_rows = raw["selectivity"]["0.1%"]["eligible_rows"] * 1000
        cond = (f'{total_rows:,}건 × {S_dim(raw)}차원 합성 벡터(같은 시드), 질의 {raw["summary"][0]["requests"]}개, k={k}, '
                f'HNSW 기본값(metric {esc(hnsw.get("metric", ""))}, m {hnsw.get("m", "")}, efConstruction {hnsw.get("efConstruction", "")}, efSearch {hnsw.get("efSearch", "")}), '
                f'같은 질의를 {reps}회 반복({when})')
        tot = sum(a["req"] for a in agg.values())
        tok = sum(a["ok"] for a in agg.values())
        lo = sels[-1]
        self.register_fig("v-prefilter", f, "권한 조건에 맞는 문서가 적을 때의 결과 수", [
            f'조건에 맞는 문서가 {lo}일 때 검색 후 필터(postFilter)는 {k}건을 요청해도 평균 {agg[(lo, "hnsw_postfilter")]["avg_ret"]:.1f}건만 반환했습니다.',
            (f'검색 전 필터(preFilter)는 평균 {agg[(lo, "hnsw_prefilter")]["avg_ret"]:.1f}건을 반환했고, 결과가 정확한 상위 {k}건과 모두 같았습니다.'
             if agg[(lo, "hnsw_prefilter")]["avg_rec"] == 1.0 else
             f'검색 전 필터(preFilter)는 평균 {agg[(lo, "hnsw_prefilter")]["avg_ret"]:.1f}건을 반환했고, 정확한 상위 {k}건과 겹친 비율은 평균 {agg[(lo, "hnsw_prefilter")]["avg_rec"]:.2f}입니다.'),
            f'요청 {tot:,}건이 모두 정상 응답이었습니다.' if tot == tok else
            f'요청 {tot:,}건 중 정상 응답은 {tok:,}건이었습니다.'])
        body = (f'<p class="q">권한 조건에 맞는 문서가 전체의 1% 이하여도 정확한 상위 10건을 받을 수 있나요?</p>'
                f'<figure><div class="fig">{"".join(svg)}</div><figcaption>AI Search S1 · {cond}</figcaption></figure>'
                f'<div class="tw"><table class="t num"><caption>검색 방식별 결과({reps}회 반복 합계)</caption><thead><tr><th scope="col">조건에 맞는 문서 비율</th><th scope="col">검색 방식</th><th scope="col">요청</th><th scope="col">HTTP 200</th>'
                f'<th scope="col">평균 반환</th><th scope="col">최소 반환</th><th scope="col">0건 응답</th><th scope="col">평균 Recall@10</th><th scope="col">최소 Recall@10</th><th scope="col">권한 밖 문서</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>'
                f'<p class="muted">같은 질의를 {reps}회 보냈을 때 결과 문서가 매번 같았던 질의는 {total_q}개 중 {same}개입니다.</p>'
                + self.figures("figure", "v-prefilter") + self.topic_box("filter") + self.chips("관련 요건", self.d.topic_by_id["filter"]["requirements"], self.chip_req))
        return self.section("v-prefilter", "조건에 맞는 문서가 적은 필터의 결과 수와 정확도", body, "확인 결과")

    def fig_table(self) -> str:
        f = self.d.az_by_id.get("OBS-36")
        path = self.b.ROOT / "data" / "figures" / "layout-indexer.json"
        if not f or not path.exists():
            return ""
        raw = json.loads(path.read_text(encoding="utf-8"))
        cmpd = raw["comparison"]
        doc = "table-long.pdf"
        c = cmpd[doc]
        sec, spl = c["sec"], c["split"]
        split_len = raw["split"]["split"]["maximumPageLength"]
        # 경계별로 행 중간인지 계산(원본 비교 결과의 청크별 <tr>·</tr> 수에서)
        depth, inside = 0, []
        for p in spl["per_chunk"][:-1]:
            depth += p["tr"] - p["tr_close"]
            inside.append(depth > 0)
        sp = sec["per_chunk"][0]
        hdr_rows = len({c_["r"] for t_ in raw["rest"][doc]["tables"] for c_ in t_["cells"] if c_["kind"] == "columnHeader"})
        left = (f'<div class="lane"><p class="pt">레이아웃 구역 단위 청크</p><p class="ax">Document Layout 스킬이 나눈 구역을 그대로 청크로 씁니다</p>'
                f'<div class="ck ok big"><p class="ckh"><span aria-hidden="true">✓</span> 머리글 {hdr_rows}행(병합 셀 포함)</p>'
                f'<p>청크 {sec["chunks"]}개에 표 전체: {esc(sp["body_row_range"][0])}~{esc(sp["body_row_range"][1])}</p>'
                f'<p class="ax">표 행(&lt;tr&gt;) {sp["tr"]}개. 레이아웃 API를 직접 호출한 결과와 표 HTML이 {"같습니다" if sec["same_table_html_as_rest"] else "다릅니다"}.</p>'
                f'<div class="rows" aria-hidden="true">' + '<i></i>' * min(sp["body_rows"], 16) + '</div></div></div>')
        items = []
        for i, p_ in enumerate(spl["per_chunk"]):
            rr_ = p_["body_row_range"]
            rng = (f"{rr_[0]}~{rr_[1]}" if rr_[0] != rr_[1] else rr_[0]) if rr_ else "본문 행 없음"
            ok = p_["headers_in_chunk"]
            cut = '<span class="cutm"><span aria-hidden="true">↓</span> 다음 청크와의 경계가 표 행 중간입니다</span>' if i < len(inside) and inside[i] else ""
            items.append(f'<li class="ck {"ok" if ok else "no"}"><span class="ckn">청크 {i + 1}</span><span class="ckr">{esc(rng)}</span>'
                         f'<span class="ckf {"y" if ok else "n"}"><span aria-hidden="true">{"✓" if ok else "✕"}</span> 머리글 {"있음" if ok else "없음"}</span>{cut}</li>')
        right = (f'<div class="lane"><p class="pt">구역을 {split_len}자로 다시 분할</p><p class="ax">Layout 스킬 뒤에 Text Split으로 다시 나눕니다(겹침 0)</p>'
                 f'<ol class="cks">{"".join(items)}</ol><p class="ax">청크 {spl["chunks_with_body_rows"]}개 중 머리글이 있는 청크는 {spl["chunks_with_body_rows_and_header_rows"]}개입니다. 경계 {spl["boundaries"]}곳 중 {spl["boundaries_inside_a_row"]}곳이 표 행 중간입니다.</p></div>')
        svg = [f'<div class="lanes" role="group" aria-label="{rest_rows_label(cmpd[doc])} 표의 청크 나누기 비교">{left}{right}</div>']
        rows = []
        for name in (n_ for n_ in cmpd if n_.endswith(".pdf")):
            x = cmpd[name]
            label = f"{x['rest']['rows']}행×{x['rest']['columns']}열 표"
            for kind, kl in (("sec", "구역 단위"), ("split", f"{split_len}자 분할")):
                v = x[kind]
                rows.append(f"<tr><td>{label}</td><td>{kl}</td><td class='n'>{v['chunks']}</td><td class='n'>{v['chunks_with_body_rows']}</td><td class='n'>{v['chunks_with_body_rows_and_header_rows']}</td>"
                            f"<td class='n'>{v['boundaries_inside_a_row']}/{v['boundaries']}</td><td class='n'>{v['body_rows_found']}/{x['rest']['body_row_labels']}</td>"
                            f"<td>{'예' if v['rest_table_html_contained_in_concatenation'] else '아니오'}</td></tr>")
        rest = c["rest"]
        body = (f'<p class="q">병합 셀과 머리글이 있는 표를 청크로 나눠도 각 값이 어느 열인지 알 수 있나요?</p>'
                f'<figure><div class="fig">{"".join(svg)}</div><figcaption>AI Search 인덱서(공유 사설 링크, private 실행) → Document Layout 스킬 → 인덱스 프로젝션. '
                f'합성 PDF 1쪽, 직접 REST 기준 {rest["rows"]}행×{rest["columns"]}열·머리글 셀 {rest["header_cells"]}개</figcaption></figure>'
                f'<div class="tw"><table class="t num"><caption>표와 청크 방식별 결과</caption><thead><tr><th scope="col">입력</th><th scope="col">청크 방식</th><th scope="col">청크</th><th scope="col">본문 행이 든 청크</th>'
                f'<th scope="col">그중 머리글 행도 있는 청크</th><th scope="col">행 중간 경계</th><th scope="col">본문 행 라벨</th><th scope="col">청크를 이으면 원래 표와 같음</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>'
                + self.topic_box("layout") + self.chips("관련 요건", self.d.topic_by_id["layout"]["requirements"], self.chip_req))
        self.register_fig("v-table", f, "표를 청크로 나눠도 머리글이 유지되나요?", [
            f'레이아웃 구역 단위로 나누면 {rest_rows_label(cmpd[doc])} 표 전체가 머리글과 함께 청크 {sec["chunks"]}개에 들어갔습니다.',
            f'구역을 {split_len}자로 다시 나누면 청크 {spl["chunks_with_body_rows"]}개 중 {spl["chunks_with_body_rows_and_header_rows"]}개에만 머리글이 남았습니다.',
            (f'경계 {spl["boundaries"]}곳이 모두 표 행 중간이었습니다.' if spl["boundaries"] == spl["boundaries_inside_a_row"]
             else f'경계 {spl["boundaries"]}곳 중 {spl["boundaries_inside_a_row"]}곳이 표 행 중간이었습니다.')])
        return self.section("v-table", "표를 청크로 나눠도 머리글이 유지되나요?", body, "확인 결과")

    # ------------------------------------------------------------ ⑦ 요건 상세
    def category(self, cat: dict, nxt: tuple[str, str]) -> str:
        d = self.d
        reqs = [r for r in d.requirements if r["category"] == cat["id"]]
        summary_rows = "".join(f'<tr><th scope="row"><a href="#req-{sid_slug(r["id"])}">{esc(r["id"])}</a></th><td>{esc(r["title"])}</td><td>{esc(self.stage_word(r["id"]))}</td>'
                               + "".join(f"<td>{self.cell_badge(r['id'], s['id'])}</td>" for s in self.core) + "</tr>" for r in reqs)
        parts = [f'<p class="lead">{inline(cat["summary"])}</p>']
        if cat.get("show_aws_paths"):
            prow = "".join(f'<tr><td>{esc(d.services[m["aws_service"]]["short"])}</td><th scope="row"><a href="#aws-{sid_slug(m["id"])}">{inline(m["current"])}</a></th>'
                           f'<td>{inline(m["azure_path"])}</td><td style="white-space:nowrap">{esc(self.b.VERDICT_LABEL[m["verdict"]])}</td></tr>' for m in d.aws_sorted)
            parts.append(f'<h3 id="cat-{cat["id"]}-paths">서비스별 이전 경로</h3><p>AWS에서 쓰는 기능마다 Azure에서 검토할 구성입니다. 판정의 뜻과 남는 차이, 대체를 보류할 조건은 <a href="#aws">AWS에서 옮길 때</a>에 있습니다.</p>'
                         f'<div class="tw"><table class="t"><caption>서비스별 이전 경로</caption><thead><tr><th scope="col">AWS 서비스</th><th scope="col">지금 쓰는 기능</th><th scope="col">Azure 구성</th><th scope="col">판정</th></tr></thead><tbody>{prow}</tbody></table></div>'
                         f'<h3 id="cat-{cat["id"]}-keep">API, 엔진, 과금 방식을 그대로 유지해야 할 때</h3>')
        parts += [f'<div class="tw"><table class="t gate"><thead><tr><th scope="col">ID</th><th scope="col">요건</th><th scope="col">결정 단계</th>'
                 + self.svc_head() + f"</tr></thead><tbody>{summary_rows}</tbody></table></div>"]
        parts.append(self.figures("category", cat["id"]))
        parts += [self.requirement(r) for r in reqs]
        parts.append(self.next_link(*nxt))
        return self.section(f"cat-{cat['id']}", cat["title"], "".join(parts), "요건 상세")

    def stage_word(self, rid: str) -> str:
        r = self.d.req_by_id[rid]
        g = self.d.gate_of.get(rid)
        if r["stage"] != "gate":
            return "3단계 규모·비용"
        return ("1단계 범위 확인 " if g["id"].startswith("E") else "2단계 필수 기능 ") + g["id"]

    def requirement(self, r: dict) -> str:
        d = self.d
        eff = self.st["eff"][r["id"]]
        cards = []
        for s in self.core:
            e = eff[s["id"]]
            ev_html = []
            for ev in e.get("evidence", []):
                if ev["type"] == "poc-measured":
                    tp = self.b.topic_for(d, r["id"], [ev["finding"]])
                    ev_html.append(f'<li><p class="evh"><span class="et">Azure 측정</span> {inline(ev["claim"])} <a href="#r-{tp}">확인 결과</a></p></li>')
                    continue
                src = ev.get("source")
                if src:
                    self.used_sources.add(src)
                q = "".join(f'<blockquote lang="en">{esc(x)}</blockquote>' for x in ev.get("quotes", []))
                head = f'<span class="et">{esc(self.b.EVIDENCE_LABEL.get(ev["type"], ev["type"]))}</span> ' + (f'<a class="chip" href="#src-{sid_slug(src)}">{esc(src)}</a> ' if src else "") + inline(ev.get("claim", ""))
                ev_html.append(f'<li><p class="evh">{head}</p>{q}</li>')
            v = d.verif.get((r["id"], s["id"]))
            if v:
                tp = self.b.topic_for(d, r["id"], v["findings"])
                ev_html.append(f'<li><p class="evh"><span class="et">Azure 측정으로 확인</span> {inline(v["shows"])} <a href="#r-{tp}">확인 결과</a></p></li>')
            cons = "".join(f"<li>{self.link_reqs(inline(x))}</li>" for x in e.get("constraints", []))
            more = (f'<details class="ev"><summary>근거 원문</summary><ul class="evl">{"".join(ev_html)}</ul></details>' if ev_html else "")
            cards.append(f'<div class="card"><p class="cs">{esc(s["short"])}</p><p>{self.cell_badge(r["id"], s["id"])}</p><p class="how">{self.link_reqs(inline(e.get("how", "")))}</p>'
                         + (f'<p class="evt">제약</p><ul>{cons}</ul>' if cons else "") + more + "</div>")
        basis = " ".join(f'<a class="chip" href="#src-{sid_slug(ev["source"])}">{esc(ev["source"])}</a>' for ev in r.get("note_evidence", []))
        note = f'<p class="note">{self.link_reqs(inline(r["note"]))}' + (f' 근거 {basis}' if basis else "") + '</p>' if r.get("note") else ""
        sp = r.get("same_purpose")
        if sp:
            ams = ", ".join(f'<a href="#aws-{sid_slug(x)}">{inline(self.d.aws_by_id[x]["current"])}</a>' for x in sp["mappings"])
            note += (f'<div class="note"><p><strong>같은 목적만 필요하면</strong> {inline(sp["text"])} AWS 대응: {ams}.</p>'
                     + self.chips("기능 요건", sp["requirements"], self.chip_req) + '</div>')
        return (f'<article id="req-{sid_slug(r["id"])}" class="req"><h3><a class="hl" href="#req-{sid_slug(r["id"])}">{esc(r["id"])} {esc(r["title"])}</a></h3>'
                f'<p class="rmeta">{esc(self.stage_word(r["id"]))}</p><p class="q">{inline(r["question"])}</p>{note}<div class="cards">{"".join(cards)}</div></article>')

    # ------------------------------------------------------------ AWS 벡터 서비스
    def aws_ev(self, ev) -> str:
        self.used_sources.add(ev["source"])
        tag = ' <span class="muted">엔진 프로젝트 문서</span>' if ev.get("project") else ""
        return f'<a class="chip" href="#src-{sid_slug(ev["source"])}">{esc(ev["source"])}</a>{tag}'

    def aws_services(self) -> str:
        a = self.d.aws_services_doc
        cols = a["glance_columns"]
        svs = a["services"]
        head = "".join(f'<th scope="col"><a href="#{sv["id"]}">{esc(sv["short"])}</a></th>' for sv in svs)
        rows = "".join(f'<tr><th scope="row">{esc(c["title"])}</th>' + "".join(f"<td>{inline(sv['glance'][c['key']])}</td>" for sv in svs) + "</tr>" for c in cols)
        rows += '<tr><th scope="row">Azure에서 볼 요건</th>' + "".join(f'<td>{" ".join(self.chip_req(r) for r in sv["requirements"])}</td>' for sv in svs) + "</tr>"
        parts = [f'<p class="lead">{inline(a["intro"])}</p>',
                 f'<div class="tw"><table class="t glance"><caption>한눈에 보기(확인 방법: 모두 문서)</caption><thead><tr><th scope="col">항목</th>{head}</tr></thead><tbody>{rows}</tbody></table></div>',
                 '<p class="muted">표의 값은 아래 서비스별 설명과 근거 원문에서 옮겼습니다. 문서에 설명 없음은 이 가이드가 찾은 공식 문서에 해당 설명이 없다는 뜻입니다.</p>']
        for sv in a["services"]:
            items = []
            for it in sv["items"]:
                qs = "".join(f'<blockquote lang="en">{esc(q)}</blockquote>' for ev in it["evidence"] for q in ev["quotes"])
                items.append(f'<tr><th scope="row">{esc(it["topic"])}</th><td>{inline(it["text"])}<details class="ev"><summary>근거 원문</summary>{qs}</details></td>'
                             f'<td>{" ".join(self.aws_ev(ev) for ev in it["evidence"])}</td></tr>')
            parts.append(f'<article class="req" id="{sv["id"]}"><h3><a class="hl" href="#{sv["id"]}">{esc(sv["name"])}</a></h3><p>{inline(sv["summary"])}</p>'
                         f'<div class="tw"><table class="t"><thead><tr><th scope="col">항목</th><th scope="col">내용</th><th scope="col">근거</th></tr></thead><tbody>{"".join(items)}</tbody></table></div>'
                         + self.chips("Azure에서 볼 요건", sv["requirements"], self.chip_req) + "</article>")
        orows = "".join(f'<tr><th scope="row">{esc(o["name"])}</th><td>{inline(o["text"])}</td><td>{inline(o["relation"])}</td><td>{" ".join(self.aws_ev(ev) for ev in o["evidence"])}</td></tr>' for o in a["others"])
        parts.append(f'<h3 id="aws-others">그 밖의 옵션</h3><div class="tw"><table class="t"><thead><tr><th scope="col">서비스</th><th scope="col">내용</th><th scope="col">이 가이드와의 관계</th><th scope="col">근거</th></tr></thead><tbody>{orows}</tbody></table></div>')
        parts.append('<h3 id="aws-ask">AWS 고객과 먼저 확인할 것</h3><ul>' + "".join(f"<li>{inline(x)}</li>" for x in a["ask_first"]) + "</ul>")
        parts.append(self.next_link("aws", "AWS에서 옮길 때"))
        return self.section("aws-services", "AWS 벡터 서비스", "".join(parts), "이전과 도입")

    # ------------------------------------------------------------ ⑧ AWS
    def aws(self) -> str:
        d = self.d
        rows = "".join(f'<tr><th scope="row"><a href="#aws-{sid_slug(m["id"])}">{esc(m["id"])}</a></th><td>{esc(d.services[m["aws_service"]]["short"])}</td><td>{inline(m["current"])}</td>'
                       f'<td>{inline(m["azure_path"])}</td><td>{esc(self.b.VERDICT_LABEL[m["verdict"]])}</td></tr>' for m in d.aws_sorted)
        det = []
        for m in d.aws_sorted:
            self.used_sources.update(m["sources"])
            det.append(f'<details id="aws-{sid_slug(m["id"])}" class="fd"><summary><span class="fid">{esc(m["id"])}</span> {inline(m["current"])}</summary><div class="fb">'
                       f'<p><strong>Azure 구성</strong> {inline(m["azure_path"])}</p><p><strong>판정</strong> {esc(self.b.VERDICT_LABEL[m["verdict"]])}</p>'
                       f'<p><strong>대체를 보류할 조건</strong> {inline(m["hold_if"])}</p><p class="evt">남는 차이</p><ul>{"".join(f"<li>{inline(x)}</li>" for x in m["differences"])}</ul>'
                       + self.chips("관련 요건", m["requirements"], self.chip_req) + self.chips("근거", m["sources"], lambda x: f'<a class="chip" href="#src-{sid_slug(x)}">{esc(x)}</a>') + "</div></details>")
        body = (f'<div class="answer"><span class="tag">요약</span><p>{inline(self.b.aws_verdict_line(d))}</p></div>'
                '<p>같은 제품명이 아니라 <strong>고객이 바꿀 수 없는 동작</strong>을 기준으로 비교합니다. 판정은 지정한 API와 동작에 대한 것이며 제품 전체에 대한 판정이 아닙니다. '
                'Azure 구성은 설계안이며, 기존 AWS 환경의 요청과 응답 기록으로 같은 결과를 확인한 것은 아닙니다.</p>'
                '<p class="muted">기능 대응은 같은 목적의 기능이 있다는 뜻이고, 조합 필요는 별도 코드나 색인, 운영이 필요하다는 뜻이며, 직접 대응 곤란은 지정한 API와 동작을 그대로 제공한다는 공식 근거가 없다는 뜻입니다.</p>'
                '<h3 id="aws-intake">먼저 기록할 것</h3><ul>' + "".join(f"<li>{inline(q)}</li>" for q in d.aws["intake_questions"]) + "</ul>"
                f'<div class="tw"><table class="t"><caption>대응 요약</caption><thead><tr><th scope="col">ID</th><th scope="col">AWS</th><th scope="col">지금 쓰는 기능과 유지할 조건</th><th scope="col">Azure에서 검토할 구성</th><th scope="col">판정</th></tr></thead><tbody>{rows}</tbody></table></div>'
                + "".join(det) + self.next_link("before", "도입 전 확인할 항목"))
        return self.section("aws", "AWS에서 옮길 때", body, "이전과 도입")

    # ------------------------------------------------------------ ⑨ 도입 전 확인할 항목
    def before(self) -> str:
        d = self.d
        parts = ['<p>남은 후보를 정했다면 두 가지를 확인합니다. 하나는 고객 데이터로 시험할 PoC 항목이고, 다른 하나는 문서와 측정으로 정할 수 없어 제품팀에 물어야 할 항목입니다.</p>',
                 '<h3 id="before-poc">고객 데이터로 확인할 PoC 항목</h3>']
        for gk, glab in self.b.POC_GROUP_LABEL.items():
            items = [c for c in d.poc["cases"] if c["group"] == gk]
            if not items:
                continue
            rows = "".join(f'<tr><th scope="row" id="poc-{self.b.slug(c["id"])}">{inline(c["title"])}</th><td>{inline(c["purpose"])}</td><td>{inline(c["method"])}</td><td>{inline(c["pass_criteria"])}</td></tr>' for c in items)
            parts.append(f'<div class="tw"><table class="t"><caption>{esc(glab)}</caption><thead><tr><th scope="col">항목</th><th scope="col">목적</th><th scope="col">방법</th><th scope="col">판정 기준</th></tr></thead><tbody>{rows}</tbody></table></div>')
        rows = "".join(f'<tr><th scope="row">{inline(it["topic"])}</th><td>{inline(it["why"])}</td><td>{inline(it["ask"])}</td><td>{" ".join(self.chip_req(x) for x in it["requirements"])}</td></tr>'
                       for it in d.adoption["product_team"])
        parts.append(f'<h3 id="before-product">제품팀 확인이 필요한 항목</h3><div class="tw"><table class="t"><thead><tr><th scope="col">항목</th><th scope="col">이유</th><th scope="col">확인할 내용</th><th scope="col">요건</th></tr></thead><tbody>{rows}</tbody></table></div>')
        hold = []
        for r in d.requirements:
            for s in self.core:
                e = self.st["eff"][r["id"]][s["id"]]
                if e["status"] in self.b.HOLD or e.get("preview"):
                    hold.append(f'<tr><th scope="row">{self.chip_req(r["id"])}</th><td>{esc(r["title"])}</td><td>{esc(s["short"])}</td><td>{self.cell_badge(r["id"], s["id"])}</td></tr>')
        parts.append('<h3 id="before-hold">보류이거나 Preview 기능에 기대는 칸</h3><p>보류 칸은 확인 전까지 통과가 아니며, Preview 칸은 GA 이후 다시 확인합니다.</p>'
                     f'<div class="tw"><table class="t"><thead><tr><th scope="col">ID</th><th scope="col">요건</th><th scope="col">서비스</th><th scope="col">판정</th></tr></thead><tbody>{"".join(hold)}</tbody></table></div>')
        parts.append(self.next_link("about", "읽는 법"))
        return self.section("before", "도입 전 확인할 항목", "".join(parts), "이전과 도입")

    # ------------------------------------------------------------ ⑩ 읽는 법과 출처
    def sources(self) -> str:
        items = []
        for s in self.d.sources_list:
            if s["id"] not in self.used_sources:
                continue
            items.append(f'<li id="src-{sid_slug(s["id"])}"><span class="fid">{esc(s["id"])}</span> <a href="{esc(s["url"])}" rel="noopener noreferrer" target="_blank">{esc(s["title"])}</a>'
                         f' <span class="muted">{esc(s.get("publisher", ""))}, {esc(s.get("date", ""))}</span></li>')
        return self.section("sources", "근거 출처", f'<p>이 페이지에서 인용한 공식 문서와 공개 자료 {len(items)}개입니다. 링크는 새 창으로 열립니다. 설계를 확정하기 전에 최신 내용을 확인하십시오.</p><ul class="srcl">{"".join(items)}</ul>', "읽는 법과 출처")

    def about(self) -> str:
        m, b = self.d.meta, self.b
        defs = "".join(f"<tr><td>{badge(k)}</td><td>{inline(m['status_definitions'][k])}</td></tr>" for k in b.STATUS_ORDER if k != "out-of-scope")
        cls = {"doc": "vm-doc", "doc+measured": "vm-dm", "measured": "vm-m"}
        cnt = {s["id"]: {k: 0 for k in b.VERIFY_ORDER} for s in self.core}
        for r in self.d.requirements:
            for s in self.core:
                cnt[s["id"]][b.verify_method(self.d, r["id"], s["id"], self.st["eff"][r["id"]][s["id"]])[0]] += 1
        vdefs = "".join(f'<tr><td><span class="vm {cls[k]}">{esc(b.VERIFY_LABEL[k])}</span></td><td>{inline(m["verification_methods"][k])}</td>'
                        + "".join(f'<td class="n">{cnt[s["id"]][k]}</td>' for s in self.core) + "</tr>" for k in b.VERIFY_ORDER)
        evd = "".join(f"<tr><td>{esc(b.EVIDENCE_LABEL[k])}</td><td>{inline(v)}</td></tr>" for k, v in m["evidence_type_definitions"].items())
        dis = "".join(f"<li>{inline(x['text'])}</li>" for x in m["disclaimers"] if x.get("audience") != "records")
        body = (f'<h3 id="about-status">판정 기호</h3><div class="tw"><table class="t"><tbody>{defs}</tbody></table></div>'
                '<p class="muted">상태는 색과 함께 기호(✓ ◐ ⤳ ✕ ? ⏳)와 글자로도 구분합니다. <sup class="mk">P</sup>는 Preview 기능에 기대는 판정이고, <sup class="mk">†</sup>는 공식 사실에서 설계 해석이나 계산으로 이끌어 낸 판정입니다.</p>'
                f'<h3 id="about-methods">확인 방법</h3><div class="tw"><table class="t"><thead><tr><th scope="col">표시</th><th scope="col">뜻</th>' + self.svc_head() + f'</tr></thead><tbody>{vdefs}</tbody></table></div>'
                '<p class="muted">숫자는 서비스별 칸 수입니다. 문서+실측과 실측 표시를 누르면 해당 확인 결과로 갑니다. 관련 측정이 있어도 판정 내용을 보여 주지 못하면 문서로 둡니다. 처리 위치, SLA, 가격, 한도가 그런 예입니다.</p>'
                '<h3 id="premises">측정의 공통 조건</h3><ul>' + "".join(f"<li>{inline(x)}</li>" for x in m["measurement_premises"])
                + f'<li>\'정답 1위\'의 뜻과 질의, 정답, 순위 기준은 <a href="#ranking-method">확인 결과의 {esc(self.d.ranking["title"])}</a>에 있습니다.</li>' + "</ul>"
                f'<h3 id="about-premise">공개 전제</h3><ul>{dis}</ul>'
                f'<h3 id="about-evidence">근거 유형</h3><div class="tw"><table class="t"><tbody>{evd}</tbody></table></div>'
                '<p class="muted">측정 원본과 작성·검증 기록은 이 공개본에 넣지 않았습니다.</p>')
        return self.section("about", "읽는 법", body, "읽는 법과 출처")

    # ------------------------------------------------------------ 조립
    def render(self) -> str:
        d = self.d
        figs = [x for x in (self.fig_prefilter(), self.fig_table()) if x]
        cats = d.categories
        nexts = [(f"cat-{cats[i + 1]['id']}", cats[i + 1]["title"]) if i + 1 < len(cats) else ("aws-services", "AWS 벡터 서비스") for i in range(len(cats))]
        main = [self.start(), self.step1(), self.gates(), self.sizing(), self.paths(), self.results()] + figs
        main += [self.category(c, nexts[i]) for i, c in enumerate(cats)]
        main += [self.aws_services(), self.aws(), self.before(), self.about(), self.sources()]
        main = [re.sub(r'<table class="t[^"]*">.*?</table>', lambda m_: stack(m_.group(0)), x, flags=re.S) for x in main]
        fig_nav = [(c["id"], c["title"], "") for c in self.fig_cards]
        nav = [("시작", [("start", "이 가이드로 정할 수 있는 것", "")]),
               ("선택 단계", [("step1", "1단계 범위 확인", ""), ("gate-table", "2단계 필수 기능", ""), ("sizing", "3단계 규모·비용", ""), ("paths", "상황별 예시 경로", str(len(d.tree["scenarios"])))]),
               ("확인 결과", [("results", "주제별 확인 결과", str(len(d.topics)))] + fig_nav),
               (f"요건 상세 · {len(d.requirements)}개", [(f"cat-{c['id']}", c["title"], str(sum(1 for r in d.requirements if r["category"] == c["id"]))) for c in cats]),
               ("이전과 도입", [("aws-services", "AWS 벡터 서비스", str(len(d.aws_services_doc["services"]))), ("aws", "AWS에서 옮길 때", ""), ("before", "도입 전 확인할 항목", "")]),
               ("읽는 법과 출처", [("about", "읽는 법", ""), ("sources", "근거 출처", "")])]
        nav_html = []
        for title, items in nav:
            lis = "".join(f'<li><a href="#{i}" data-target="{i}">{esc(t)}' + (f'<span class="n">{esc(n)}</span>' if n else "") + "</a></li>" for i, t, n in items)
            nav_html.append(f'<p class="ng">{esc(title)}</p><ul>{lis}</ul>')
        ds = [d.azure_runs["period"]["from"], d.azure_runs["period"]["to"]]
        m = d.meta
        top = (f'<header class="top"><h1>{esc(m["title"])}</h1>'
               f'<p class="meta">비교 대상: {", ".join(esc(s["short"]) for s in self.core)}. 공식 문서 기준일 {esc(m["as_of"])}, Azure 측정 {esc(ds[0])}~{esc(ds[-1])}.</p></header>')
        return TEMPLATE.replace("{{TITLE}}", esc(m["title"])).replace("{{NAV}}", "".join(nav_html)).replace("{{TOP}}", top).replace("{{MAIN}}", "".join(main)).replace("{{CSS}}", CSS).replace("{{JS}}", JS)


def kdate(iso: str) -> str:
    y, m, d = iso.split("-")
    return f"{int(m)}월 {int(d)}일"


def rest_rows_label(c: dict) -> str:
    return f"{c['rest']['rows']}행×{c['rest']['columns']}열"


def S_dim(raw: dict) -> int:
    for x in raw.get("index_definition", {}).get("fields", []):
        mm = re.search(r"embedding\((\d+)\)", x)
        if mm:
            return int(mm.group(1))
    return 0


def check_html(text: str) -> list[str]:
    ids = re.findall(r'\sid="([^"]+)"', text)
    errs = [f"[site] 중복 id {x}" for x in sorted({x for x in ids if ids.count(x) > 1})]
    idset = set(ids)
    for t in set(re.findall(r'href="#([^"]*)"', text)):
        if t and t not in idset:
            errs.append(f"[site] 앵커 없음 #{t}")
    for bad in ("<script src", "<link ", "@import", "url(http", "src=\"http"):
        if bad in text:
            errs.append(f"[site] 외부 의존성 의심: {bad}")
    return errs


# ---------------------------------------------------------------- 문체 회귀 검사
BANNED = ["돌려주", "돌려준", "관측(실측)", "권장 판단(", "선택을 바꾸는", "통과 비율이 낮은", "좁은 권한 필터", "고객용 가이드 · 한국어",  # guard-list
          "(1차)", "(2차)", "(3차)", "(1·2차)", "(2·3차)", "(1·2·3차)"]  # guard-list
INTERNAL_ID = re.compile(r"\b(?:AZ|OI|OBS)-\d{2}\b|\bKO0\d\b|\bC0\d\b|\bL-[A-Z]+-\d\b|\bFLT0\d\b|\bID0\d\b|\bN\d{1,2}\b|\bF-\d\b|\bKC-\d\b|\bPORT\b")  # guard-list
PARTICLE = re.compile(r"(으로|와|과|는|은|를|을|가|이|로)(?=[\s,.)\]·?!:;의도만에]|$)")


def body_text(text: str, drop_tables: bool = False) -> str:
    t = text.split("<main", 1)[1] if "<main" in text else text
    for tag in ("script", "style", "svg", "blockquote", "code", "nav", "title", "desc") + (("table",) if drop_tables else ()):
        t = re.sub(rf"<{tag}\b.*?</{tag}>", " ", t, flags=re.S)
    # 근거 칩, 항목 ID, 요건·관문 링크의 ID는 문장이 아니므로 뺍니다.
    t = re.sub(r'<a class="chip[^"]*"[^>]*>.*?</a>|<span class="chip[^"]*"[^>]*>.*?</span>|<span class="fid">.*?</span>|<sup[^>]*>.*?</sup>', " ", t, flags=re.S)
    t = re.sub(r'<a (?:class="hl" )?href="#(?:req|gate|src)-[^"]*">[A-Z]+-?\d+[^<]*</a>', " ", t)
    t = re.sub(r'<th scope="row"><div class="cv"><a href="#(?:req|gate)-[^"]*">[^<]*</a>', " ", t)
    t = re.sub(r"<[^>]+>", " ", t)
    return re.sub(r"\s+", " ", html.unescape(t))


def style_check(text: str) -> tuple[list[str], list[str]]:
    errs, warns = [], []
    t = body_text(text)
    for b_ in BANNED:
        n = t.count(b_)
        if n:
            errs.append(f"[style] 고친 표현이 다시 나타남 '{b_}' {n}회")
    ids = sorted(set(INTERNAL_ID.findall(t)))
    if ids:
        errs.append(f"[style] 본문 문장에 내부 ID: {', '.join(ids[:12])}{' 외' if len(ids) > 12 else ''}")
    tj = body_text(re.sub(r"</?(?:strong|em|b)>", "", text))  # 강조 태그 바로 뒤 조사도 잡습니다
    for name in BATCHIM:
        for m in re.finditer(re.escape(name) + PARTICLE.pattern, tj):
            want = josa(name, m.group(1))[len(name):]
            if m.group(1) != want:
                errs.append(f"[style] 조사 불일치 '{name}{m.group(1)}' → '{name}{want}'")
    for h in re.findall(r"<h[123][^>]*>(.*?)</h[123]>", text, flags=re.S):
        ht = re.sub(r"<[^>]+>", "", h).strip()
        if re.search(r"(는가|인가|은가|ㄴ가)\??$", ht):
            errs.append(f"[style] '~는가/~인가' 제목: {ht}")
    nb = body_text(text, drop_tables=True)
    mid, par = nb.count("·") / len(nb) * 1000, nb.count("(") / len(nb) * 1000
    if mid > 3:
        warns.append(f"[style] 표 밖 본문 가운뎃점 1,000자당 {mid:.1f}개(목표 3 이하)")
    if par > 4:
        warns.append(f"[style] 표 밖 본문 괄호 1,000자당 {par:.1f}개")
    return sorted(set(errs)), warns


def render(d, st, b) -> dict[str, str]:
    return {SITE_PAGE: Site(d, st, b).render(), "site/.nojekyll": ""}


TEMPLATE = """<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data:; base-uri 'none'; form-action 'none'">
<meta name="referrer" content="no-referrer">
<meta name="generator" content="scripts/build.py (data/ 원천에서 생성, 직접 수정 금지)">
<title>{{TITLE}}</title>
<style>{{CSS}}</style>
</head>
<body>
<a class="skip" href="#main">본문으로 건너뛰기</a>
<div class="layout">
<nav class="side" aria-label="가이드 목차">
<details class="toc" open><summary><span class="brand">벡터 저장소 선택 가이드</span><span class="tg2">목차</span></summary>
<div class="search"><label for="navq" class="vh">목차 검색</label><input id="navq" type="search" placeholder="목차나 요건 ID 찾기 (예: SEC-03)" autocomplete="off"></div>
<div class="navlist">{{NAV}}</div>
</details>
</nav>
<main id="main" tabindex="-1">
{{TOP}}
{{MAIN}}
<footer class="foot"><p>이 가이드는 공식 문서 근거와 소규모 측정 결과를 정리한 것입니다. 고객 데이터의 검색 품질, 성능, 가격을 보증하지 않습니다. <a href="#about">읽는 법과 공개 전제</a></p></footer>
</main>
</div>
<script>{{JS}}</script>
</body>
</html>
"""

CSS = r"""
:root{--c-bg:#ffffff;--c-side:#f6f8fa;--c-ink:#1f2328;--c-mute:#59636e;--c-line:#d1d9e0;--c-acc:#0b5cad;--c-accbg:#ddf4ff;
--ok:#116329;--okbg:#dafbe1;--pa:#7d4e00;--pabg:#fff1c2;--wa:#5e3ea8;--wabg:#efe6ff;--no:#a0111f;--nobg:#ffebe9;--un:#4b535d;--unbg:#eef1f4;
--c-bar1:#0b5cad;--c-bar2:#1a7f37;--c-bar2bg:#dafbe1;--c-bar3:#a0111f;--c-bar3bg:#ffebe9}
*{box-sizing:border-box}
html{scroll-padding-top:16px}
body{margin:0;background:var(--c-bg);color:var(--c-ink);font:16px/1.7 "Pretendard","Apple SD Gothic Neo","Malgun Gothic","Noto Sans KR",system-ui,-apple-system,"Segoe UI",sans-serif;word-break:keep-all;overflow-wrap:break-word}
a{color:var(--c-acc)}a:hover{text-decoration-thickness:2px}
code{font:0.88em/1.4 ui-monospace,SFMono-Regular,Consolas,"D2Coding",monospace;background:#eff2f5;padding:.1em .35em;border-radius:4px}
.skip{position:absolute;left:-999px}.skip:focus{left:8px;top:8px;z-index:9;background:#fff;padding:6px 10px;border:2px solid var(--c-acc)}
.vh{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}
.layout{display:grid;grid-template-columns:300px minmax(0,1fr);min-height:100vh}
.side{background:var(--c-side);border-right:1px solid var(--c-line);position:sticky;top:0;height:100vh;overflow:auto;font-size:14px}
.toc>summary{list-style:none;cursor:default;padding:18px 18px 8px;display:flex;justify-content:space-between;align-items:center}
.toc>summary::-webkit-details-marker{display:none}
.brand{font-weight:700;font-size:15px}.tg2{display:none}
.search{padding:4px 18px 8px}.search input{width:100%;padding:7px 10px;border:1px solid var(--c-line);border-radius:6px;font:inherit;background:#fff}
.navlist{padding:0 10px 40px}
.ng{margin:16px 8px 4px;font-size:12px;font-weight:700;color:var(--c-mute);letter-spacing:.02em}
.navlist ul{list-style:none;margin:0;padding:0}
.navlist a{display:flex;justify-content:space-between;gap:8px;padding:5px 10px;border-radius:6px;color:var(--c-ink);text-decoration:none;border-left:3px solid transparent;line-height:1.45}
.navlist a:hover{background:#eaeef2}
.navlist a[aria-current="location"]{background:var(--c-accbg);border-left-color:var(--c-acc);font-weight:700;color:#0a3069}
.navlist .n{color:var(--c-mute);font-weight:400;font-size:12px;flex:none}
main{padding:20px clamp(18px,4vw,56px) 60px;max-width:1180px;outline:none}
.top{border-bottom:1px solid var(--c-line);padding-bottom:10px;margin-bottom:0}
h1{font-size:clamp(21px,2.2vw,26px);line-height:1.35;margin:2px 0 4px}
.meta{color:var(--c-mute);font-size:14px;margin:0}
.kicker{margin:0;color:var(--c-acc);font-size:13px;font-weight:700}
.sec{padding:30px 0 18px;border-bottom:1px solid var(--c-line)}
#compare{padding-top:14px}#compare h3#compare-measured{margin-top:12px}#compare .lead{margin:4px 0}
h2{font-size:24px;line-height:1.35;margin:4px 0 12px}
h3{font-size:18px;margin:26px 0 10px;line-height:1.4}
.h4{font-size:16px;margin:16px 0 6px}
a.hl{color:inherit;text-decoration:none}a.hl:hover{text-decoration:underline}
.lead{font-size:17px;max-width:72ch}
.q{font-weight:700;font-size:16.5px;border-left:4px solid var(--c-acc);padding:2px 0 2px 12px;margin:10px 0 14px;max-width:76ch}
p,li{max-width:80ch}
ul.tight{margin:0;padding-left:18px}ul.tight li{margin:2px 0}
.tw{overflow-x:auto;margin:10px 0 16px;border:1px solid var(--c-line);border-radius:8px}
table.t{border-collapse:collapse;width:100%;font-size:14.5px;line-height:1.55}
.t caption{caption-side:top;text-align:left;font-weight:700;padding:10px 12px;border-bottom:1px solid var(--c-line);background:#f6f8fa}
.t th,.t td{border-bottom:1px solid var(--c-line);padding:9px 12px;vertical-align:top;text-align:left}
.t thead th{background:#f6f8fa;font-size:13.5px;white-space:nowrap}
.t tbody tr:last-child>*{border-bottom:0}
.t tbody th{font-weight:600}
.t .sub{display:block;font-weight:400;color:var(--c-mute);font-size:12px;white-space:normal}
.t td.n,.num td.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.svc td{min-width:220px}.cmp td{min-width:170px}.cmp th[scope=row]{min-width:220px;max-width:300px}
.nowrap{white-space:nowrap}
.fcards{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:10px;margin:8px 0 10px}
.fcard{display:flex;flex-direction:column;gap:2px;border:1px solid var(--c-line);border-left:5px solid var(--c-acc);border-radius:8px;padding:8px 12px;text-decoration:none;color:var(--c-ink);background:#fff}
.fcard:hover{border-color:var(--c-acc);box-shadow:0 1px 4px rgba(11,92,173,.18)}
.fk{font-size:12px;color:var(--c-mute);font-weight:700}.ft{font-weight:700;font-size:15px}.fl{font-size:13.5px;line-height:1.5}.fgo{font-size:12.5px;color:var(--c-acc);font-weight:700}
.cmp th[scope=row] .mean{font-weight:400;font-size:13.5px;color:#3d444d;margin:4px 0}
.cmp td p{margin:0 0 6px}.cmp td p:last-child{margin:0}
.bh{display:block;font-size:12px;font-weight:700;color:var(--c-mute)}
a.fu{display:inline-block;font-size:12.5px;font-weight:700;margin-left:2px;white-space:nowrap}
.figbtn{display:inline-block;margin:6px 8px 2px 0;font-size:13.5px;font-weight:700;padding:3px 10px;border:1px solid var(--c-acc);border-radius:6px;text-decoration:none;background:#fff}
.figbtn:hover{background:var(--c-accbg)}
.st{display:inline-flex;align-items:center;gap:4px;padding:1px 8px 1px 6px;border-radius:999px;font-size:13px;font-weight:700;border:1.5px solid;white-space:nowrap;line-height:1.6}
.st .g{font-size:12px;width:1em;text-align:center}
.st-supported{color:var(--ok);background:var(--okbg);border-color:var(--ok)}
.st-partial{color:var(--pa);background:linear-gradient(90deg,var(--pabg) 50%,#fff 50%);border-color:var(--pa)}
.st-workaround{color:var(--wa);background:var(--wabg);border-color:var(--wa);border-style:dashed}
.st-not-supported{color:var(--no);background:var(--nobg);border-color:var(--no)}
.st-unverified{color:var(--un);background:var(--unbg);border-color:var(--un);border-style:dotted}
.st-needs-confirmation{color:#0a3069;background:#f1f8ff;border-color:#54aeff;border-style:dashed}
.msr{display:inline-flex;gap:2px;align-items:center;margin-left:4px;font-size:11.5px;font-weight:700;color:#0a3069;background:#ddf4ff;border:1px solid #54aeff;border-radius:4px;padding:0 5px;text-decoration:none;vertical-align:middle}
.msr span{font-size:9px}
.st-out-of-scope{color:var(--un);background:#fff;border-color:var(--c-line)}
sup.mk{font-size:11px;color:var(--c-mute);margin-left:3px}
.legend{display:flex;flex-wrap:wrap;gap:6px 8px;align-items:center}
.bar{display:flex;height:10px;border-radius:5px;overflow:hidden;background:#eef1f4;margin:3px 0 6px;min-width:140px}
.seg{display:block;height:100%}
.sg-supported{background:var(--ok)}.sg-partial{background:repeating-linear-gradient(90deg,#bf8700 0 4px,#f2cc60 4px 8px)}.sg-workaround{background:repeating-linear-gradient(45deg,var(--wa) 0 3px,#c8b4f5 3px 6px)}
.sg-not-supported{background:var(--no)}.sg-unverified{background:repeating-linear-gradient(90deg,#8c959f 0 2px,#d0d7de 2px 4px)}.sg-out-of-scope{background:#d0d7de}.sg-needs-confirmation{background:repeating-linear-gradient(90deg,#54aeff 0 3px,#ddf4ff 3px 6px)}
.cnts{display:flex;flex-wrap:wrap;gap:2px 10px;font-size:12.5px;color:var(--c-mute)}
.cnt span{margin-right:2px}
.c-supported{color:var(--ok)}.c-partial{color:var(--pa)}.c-workaround{color:var(--wa)}.c-not-supported{color:var(--no)}.c-unverified{color:var(--un)}.c-needs-confirmation{color:#0a3069}
.steps{counter-reset:s;list-style:none;padding:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:10px}
.steps li{counter-increment:s;border:1px solid var(--c-line);border-radius:8px;padding:12px 14px 12px 46px;position:relative;background:#fff}
.steps li::before{content:counter(s);position:absolute;left:12px;top:12px;width:24px;height:24px;border-radius:50%;background:var(--c-acc);color:#fff;font-weight:700;font-size:13px;display:grid;place-items:center}
.answer{background:#f6f8fa;border:1px solid var(--c-line);border-radius:8px;padding:10px 14px;margin:8px 0 12px;max-width:84ch}
.answer p{margin:4px 0}
.tag{display:inline-block;font-size:12px;font-weight:700;border-radius:4px;padding:0 6px;margin-right:4px;border:1px solid var(--c-line);background:#fff;color:var(--c-mute)}
.tag.obs{color:#0a3069;border-color:#54aeff;background:var(--c-accbg)}.tag.adv{color:var(--ok);border-color:#4ac26b;background:var(--okbg)}.tag.lim{color:var(--pa);border-color:#d4a72c;background:var(--pabg)}
.chips{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin:8px 0}
.cl{font-size:12.5px;color:var(--c-mute);margin-right:2px}
.chip{display:inline-flex;gap:4px;align-items:center;font:12.5px/1.5 ui-monospace,Consolas,monospace;padding:1px 8px;border-radius:6px;border:1px solid var(--c-line);background:#fff;text-decoration:none;color:var(--c-ink)}
a.chip:hover{border-color:var(--c-acc);color:var(--c-acc)}
.chip .r{font-family:inherit;font-size:11px;color:var(--c-mute)}
.chip.az{border-color:#54aeff}.chip.oi{border-style:dashed}.chip.loc{background:#f6f8fa;color:var(--c-mute)}
figure{margin:14px 0}.fig{border:1px solid var(--c-line);border-radius:8px;padding:12px;background:#fff;overflow-x:auto}
figcaption{font-size:13px;color:var(--c-mute);margin-top:6px}
svg.chart{width:100%;height:auto;display:block;font-family:inherit}
svg.dg{width:100%;height:auto;display:block;margin:0 auto}.dgf figcaption .chip{margin:0 3px 0 0}
.panels{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px}
.panel .pt,.lane .pt{font-weight:700;font-size:14.5px;margin:2px 0 4px}
.flegend{list-style:none;display:flex;flex-wrap:wrap;gap:6px 22px;padding:0;margin:10px 0 2px;font-size:13.5px}
.flegend li{display:flex;align-items:center;gap:8px}
.sw{display:inline-block;width:16px;height:16px;border:1px solid var(--c-ink)}
.sw1{background:var(--c-bar1)}.sw2{background:radial-gradient(circle,var(--c-bar2) 1.6px,var(--c-bar2bg) 1.8px) 0 0/6px 6px}
.sw3{background:repeating-linear-gradient(45deg,var(--c-bar3) 0 2px,var(--c-bar3bg) 2px 5px)}
.lanes{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:22px;align-items:start}
.lane .ax{color:var(--c-mute);font-size:13px;margin:0 0 8px}
.ck{border-radius:6px;padding:6px 12px}
.ck.ok{background:var(--okbg);border:1.5px solid var(--ok)}.ck.no{background:#fff;border:1.5px dashed #8c959f}
.ck.big p{margin:6px 0}.ckh{background:var(--c-bar1);color:#fff;font-weight:700;border-radius:4px;padding:4px 10px;font-size:14px}
.rows{display:grid;gap:4px;margin:10px 0 4px}.rows i{display:block;height:5px;background:#b6e3c0;border-radius:2px}
.cks{list-style:none;padding:0;margin:0;display:grid;gap:6px}
.cks .ck{display:grid;grid-template-columns:auto 1fr auto;gap:4px 12px;align-items:center;font-size:14px;position:relative}
.ckn{font-weight:700}.ckr{color:var(--c-ink)}.ckf{font-weight:700;white-space:nowrap}.ckf.y{color:var(--ok)}.ckf.n{color:var(--no)}
.cutm{grid-column:1/-1;font-size:12px;color:var(--no);border-top:2px dashed var(--no);padding-top:2px;margin:2px -12px -6px;padding-left:12px;background:var(--nobg);border-radius:0 0 4px 4px}
svg .pt{font-size:14px;font-weight:700;fill:var(--c-ink)}svg .ax{font-size:11px;fill:var(--c-mute)}svg .xl{font-size:12px;fill:var(--c-ink)}
svg .val{font-size:12px;font-weight:700;fill:var(--c-ink)}svg .lg{font-size:12px;fill:var(--c-ink)}svg .grid{stroke:#e5e9ee;stroke-width:1}
svg .chunk.ok{fill:var(--okbg);stroke:var(--ok);stroke-width:1.5}svg .chunk.no{fill:#fff;stroke:#8c959f;stroke-width:1.2;stroke-dasharray:4 3}
svg .hdr{fill:#0b5cad}svg .ht{font-size:12px;font-weight:700;fill:#fff}svg .row{fill:#b6e3c0}
svg .ct2{font-size:12.5px;fill:var(--c-ink)}svg .ht2{font-size:12px;font-weight:700}svg .ht2.y{fill:var(--ok)}svg .ht2.n{fill:var(--no)}
svg .cut{fill:none;stroke:var(--no);stroke-width:2}
.callout{border:1px solid var(--c-line);border-left-width:5px;border-radius:6px;padding:8px 14px;margin:10px 0;max-width:86ch}
.callout p{margin:4px 0}.callout .ct{font-weight:700;font-size:13.5px}
.callout.obs{border-left-color:#0b5cad}.callout.adv{border-left-color:var(--ok)}.callout.lim{border-left-color:#bf8700}.callout.prev{border-left-color:#8c959f;background:#f6f8fa}
.muted{color:var(--c-mute);font-size:13.5px}
.note{color:var(--c-mute);font-size:14px}
.req{border:1px solid var(--c-line);border-radius:10px;padding:4px 18px 12px;margin:18px 0;scroll-margin-top:12px}
.req h3{margin-top:14px}
.rmeta{color:var(--c-mute);font-size:13px;margin:-4px 0 4px}.tg{display:inline-block;background:#f6f8fa;border-radius:4px;padding:0 5px;margin:0 2px;font-size:12px}
.cards{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px}
.card{border:1px solid var(--c-line);border-radius:8px;padding:8px 12px;background:#fff;min-width:0}
.card .cs{font-weight:700;margin:2px 0}.card p{margin:4px 0}.card .how{font-size:14px}
details.ev summary{cursor:pointer;font-size:13px;color:var(--c-acc);margin:6px 0}
.evt{font-weight:700;font-size:13px;margin:6px 0 2px}.et{font-size:12px;font-weight:700;color:var(--c-mute);margin-right:2px}.evl{padding-left:16px}.evh{font-size:13px;margin:6px 0 2px}
blockquote{margin:4px 0 8px;padding:4px 10px;border-left:3px solid var(--c-line);color:#3d444d;font-size:13px;background:#f6f8fa;font-family:system-ui,-apple-system,"Segoe UI",sans-serif}
.card ul{padding-left:16px;font-size:13.5px}
details.fd{border:1px solid var(--c-line);border-radius:8px;margin:8px 0;background:#fff;scroll-margin-top:12px}
details.fd>summary{cursor:pointer;padding:8px 12px;line-height:1.55}
details.fd[open]>summary{border-bottom:1px solid var(--c-line);background:#f6f8fa}
.fb{padding:4px 14px 8px}
.fid{font:700 13px ui-monospace,Consolas,monospace;color:#0a3069}.fs{font-size:12.5px;color:var(--c-mute);margin-right:4px}
.srcl{padding-left:0;list-style:none}.srcl li{padding:5px 0;border-bottom:1px solid #eef1f4;max-width:none}
.req:target,details.fd:target,h3:target,li:target{animation:flash 1.6s ease-out}
@keyframes flash{from{background:#fff8c5}to{background:transparent}}
.foot{color:var(--c-mute);font-size:13px;padding-top:20px}
.hidden{display:none!important}
.vm{display:inline-block;margin-left:4px;font-size:11.5px;font-weight:700;border-radius:4px;padding:0 5px;vertical-align:middle;text-decoration:none;line-height:1.6;white-space:nowrap}
.vm-doc{color:var(--c-mute);border:1px solid var(--c-line);background:#fff}
.vm-dm{color:#0a3069;border:1px solid #54aeff;background:#ddf4ff}
.vm-m{color:#fff;border:1px solid #0b5cad;background:#0b5cad}
a.vm:hover{text-decoration:underline}
.flow{list-style:none;padding:0;margin:10px 0 14px;display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:8px;counter-reset:none}
.flow li{position:relative}
.flow a{display:flex;flex-direction:column;gap:2px;height:100%;border:1px solid var(--c-line);border-top:4px solid var(--c-acc);border-radius:8px;padding:8px 10px;text-decoration:none;color:var(--c-ink);background:#fff}
.flow a:hover{border-color:var(--c-acc)}
.flow li:not(:last-child)::after{content:"→";position:absolute;right:-9px;top:38%;color:var(--c-acc);font-weight:700}
.fn{font-size:12px;color:var(--c-acc);font-weight:700}.fl2{font-weight:700;font-size:15px}.fd2{font-size:12.5px;color:var(--c-mute);line-height:1.45}
.next{margin:18px 0 0;font-weight:700}.next a{text-decoration:none}.next a:hover{text-decoration:underline}
.picker{position:sticky;top:0;z-index:3;background:#fff;border:2px solid var(--c-acc);border-radius:10px;padding:8px 14px;margin:10px 0 14px;box-shadow:0 2px 8px rgba(11,92,173,.12)}
.pk-title{font-weight:700;margin:2px 0 6px;display:flex;gap:10px;align-items:center;flex-wrap:wrap}
.pk-btn{font:inherit;font-size:13px;border:1px solid var(--c-line);border-radius:6px;background:#f6f8fa;padding:2px 10px;cursor:pointer}
.pk-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px}
.pk-svc{border:1px solid var(--c-line);border-radius:8px;padding:6px 10px;max-height:170px;overflow:auto}
.pk-name{font-weight:700;margin:0}.pk-res{margin:2px 0;font-weight:700}
.pk-svc[data-res=pass] .pk-res{color:var(--ok)}.pk-svc[data-res=conditional] .pk-res{color:var(--wa)}.pk-svc[data-res=hold] .pk-res{color:var(--un)}.pk-svc[data-res=eliminated] .pk-res{color:var(--no)}
.pk-svc[data-res=pass]{background:var(--okbg)}.pk-svc[data-res=eliminated]{background:var(--nobg)}.pk-svc[data-res=hold]{background:var(--unbg)}.pk-svc[data-res=conditional]{background:#faf7ff}
.pk-why{margin:2px 0;padding-left:16px;font-size:13px;line-height:1.5}
.pk-sum{margin:6px 0 2px;font-size:14px}
.t.gate tbody th[scope=row],.t.gate tbody th[scope=row] a{white-space:nowrap}
td.pk-c{width:2.2em;text-align:center}td.pk-c input{width:18px;height:18px;cursor:pointer}
tr.picked>*{background:#fff8c5}
.path{border:1px solid var(--c-line);border-radius:10px;padding:4px 16px 8px;margin:14px 0}
.stops{padding-left:20px}.stops li{margin:2px 0}.pid{font-weight:700;color:var(--c-acc);margin-right:4px}
.pres{list-style:none;padding:0;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px}
.pres li{border:1px solid var(--c-line);border-radius:8px;padding:6px 10px;font-size:14px}
.pr-pass{background:var(--okbg)}.pr-eliminated{background:var(--nobg)}.pr-hold{background:var(--unbg)}.pr-conditional{background:#faf7ff}
.prw{font-weight:700;margin:0 4px}
.glance th[scope=row]{white-space:nowrap}.glance td .chip{margin:0 3px 3px 0}
.topic{border-top:1px solid var(--c-line);padding-top:4px;margin-top:18px;scroll-margin-top:12px}
@media (max-width:900px){.picker{position:static}.pk-grid,.pres{grid-template-columns:1fr}.flow{grid-template-columns:1fr}.flow li:not(:last-child)::after{content:"↓";right:auto;left:50%;top:auto;bottom:-14px}}
@media (max-width:1100px){.cards{grid-template-columns:1fr}}
@media (max-width:760px){
 .panels,.lanes{grid-template-columns:1fr}
 .t.stack thead{display:none}
 .t.stack,.t.stack tbody,.t.stack tr{display:block;width:100%}
 .t.stack caption{display:block;width:100%;box-sizing:border-box}
 .t.stack tr{border-bottom:1px solid var(--c-line);padding:6px 0}
 .t.stack tbody tr:last-child{border-bottom:0}
 .t.stack td,.t.stack tbody th{display:grid;grid-template-columns:6.5em minmax(0,1fr);gap:8px;border:0;padding:4px 12px;min-width:0!important;text-align:left!important;white-space:normal!important}
 .t.stack td::before,.t.stack tbody th::before{content:attr(data-label);font-weight:700;color:var(--c-mute);font-size:12.5px}
 .t.stack td[data-label=""],.t.stack tbody th[data-label=""]{display:block}
 .t.stack tbody th{font-size:15px}
 .t.stack .cv{min-width:0}
 .t.stack .cv .chip{margin:0 4px 4px 0}
 .tw{border-radius:8px}
}
@media (max-width:900px){
 .layout{display:block}
 .side{position:sticky;top:0;height:auto;max-height:100vh;z-index:5;border-right:0;border-bottom:1px solid var(--c-line);box-shadow:0 2px 6px rgba(0,0,0,.06)}
 .toc>summary{cursor:pointer;padding:12px 16px}
 .tg2{display:inline-block;border:1px solid var(--c-line);border-radius:6px;padding:2px 10px;background:#fff;font-size:13px}
 .toc[open] .navlist{max-height:calc(100vh - 120px);overflow:auto}
 html{scroll-padding-top:64px}
 main{padding:16px 16px 48px}
 .req{padding:2px 12px 10px}
 h2{font-size:21px}
}
@media print{.side{display:none}.layout{display:block}details{display:block}details>*{display:block}}
"""

JS = r"""
(function(){
 var links=[].slice.call(document.querySelectorAll('.navlist a[data-target]'));
 var byId={};links.forEach(function(a){byId[a.getAttribute('data-target')]=a;});
 var secs=[].slice.call(document.querySelectorAll('section[data-nav]'));
 var toc=document.querySelector('.toc');var mq=window.matchMedia('(max-width:900px)');
 function setToc(){if(mq.matches){toc.removeAttribute('open');}else{toc.setAttribute('open','');}}
 setToc();if(mq.addEventListener){mq.addEventListener('change',setToc);}
 function mark(id){links.forEach(function(a){a.removeAttribute('aria-current');});var a=byId[id];if(a){a.setAttribute('aria-current','location');
  var box=document.querySelector('.navlist');if(!mq.matches&&box){var r=a.getBoundingClientRect(),b=document.querySelector('.side').getBoundingClientRect();if(r.top<b.top+80||r.bottom>b.bottom-20){a.scrollIntoView({block:'nearest'});}}}}
 function current(){var y=window.innerHeight*0.25,best=secs[0];for(var i=0;i<secs.length;i++){if(secs[i].getBoundingClientRect().top<=y){best=secs[i];}else{break;}}return best;}
 var ticking=false;window.addEventListener('scroll',function(){if(!ticking){ticking=true;requestAnimationFrame(function(){ticking=false;var s=current();if(s){mark(s.id);}});}},{passive:true});
 function openTarget(){var id=decodeURIComponent(location.hash.slice(1));if(!id){var s=current();if(s){mark(s.id);}return;}var el=document.getElementById(id);if(!el){return;}
  var p=el;while(p){if(p.tagName==='DETAILS'&&!p.open&&!p.classList.contains('toc')){p.open=true;}p=p.parentElement;}
  var sec=el.closest('section[data-nav]');if(sec){mark(sec.id);}
  requestAnimationFrame(function(){el.scrollIntoView({block:'start'});});}
 window.addEventListener('hashchange',openTarget);openTarget();
 document.querySelector('.navlist').addEventListener('click',function(e){if(e.target.closest('a')&&mq.matches){toc.removeAttribute('open');}});
 var q=document.getElementById('navq');
 q.addEventListener('input',function(){var v=q.value.trim().toLowerCase();
  links.forEach(function(a){var li=a.parentElement;li.classList.toggle('hidden',v&&a.textContent.toLowerCase().indexOf(v)<0);});
  document.querySelectorAll('.navlist ul').forEach(function(ul){var vis=[].some.call(ul.children,function(li){return !li.classList.contains('hidden');});ul.classList.toggle('hidden',!vis);if(ul.previousElementSibling){ul.previousElementSibling.classList.toggle('hidden',!vis);}});});
 q.addEventListener('keydown',function(e){if(e.key!=='Enter'){return;}var v=q.value.trim().toUpperCase();var el=document.getElementById('req-'+v.toLowerCase());
  if(el){location.hash='req-'+v.toLowerCase();return;}var first=links.filter(function(a){return !a.parentElement.classList.contains('hidden');})[0];if(first){location.hash=first.getAttribute('data-target');}});
})();
(function(){
 var el=document.getElementById('pick-data');if(!el){return;}var D=JSON.parse(el.textContent);
 var boxes=[].slice.call(document.querySelectorAll('input.pick'));
 var HOLD={'unverified':1,'needs-confirmation':1};
 function esc(t){return String(t).replace(/[&<>"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c];});}
 function li(rid,txt){return '<li><a href="'+'#req-'+rid.toLowerCase()+'">'+rid+'</a> '+esc(D.req[rid].t)+(txt?' — '+esc(txt):'')+'</li>';}
 function run(){
  var ids=boxes.filter(function(b){b.closest('tr').classList.toggle('picked',b.checked);return b.checked;}).map(function(b){return b.value;});
  document.getElementById('pk-count').textContent=ids.length;
  var full=[],cond=[];
  D.svc.forEach(function(s){
   var no=[],hold=[],part=[];
   ids.forEach(function(rid){var c=D.req[rid].s[s.id];if(c.st==='not-supported'){no.push(rid);}else if(HOLD[c.st]){hold.push(rid);}else if(c.st==='partial'||c.st==='workaround'){part.push(rid);}});
   var key=no.length?'eliminated':(hold.length?'hold':(part.length?'conditional':'pass'));
   var box=document.querySelector('.pk-svc[data-svc="'+s.id+'"]');
   var html='';
   if(!ids.length){box.removeAttribute('data-res');box.querySelector('.pk-res').textContent='—';box.querySelector('.pk-why').innerHTML='';return;}
   if(no.length){html+=no.map(function(r){return li(r,'미지원');}).join('');}
   else if(hold.length){html+=hold.map(function(r){return li(r,D.word[D.req[r].s[s.id].st]);}).join('');}
   else if(part.length){html+='<li class="muted">지킬 조건</li>'+part.map(function(r){var c=D.req[r].s[s.id];return li(r,D.word[c.st]+': '+c.how);}).join('');}
   box.setAttribute('data-res',key);box.querySelector('.pk-res').textContent=D.result[key];box.querySelector('.pk-why').innerHTML=html;
   if(key==='pass'){full.push(s.name);}if(key==='conditional'){cond.push(s.name);}
  });
  var sum;
  if(!ids.length){sum='필수 요건을 체크하면 서비스별 결과가 여기에 나옵니다.';}
  else if(full.length){sum='규모·비용 비교 대상: '+full.join(', ')+(cond.length?' (조건을 받아들이면 추가: '+cond.join(', ')+')':'')+'.';}
  else if(cond.length){sum='모든 필수 기능을 그대로 충족한 후보가 없습니다. 조건을 받아들이면 남는 후보: '+cond.join(', ')+'.';}
  else{sum='선택 보류: 통과하거나 조건부로 남는 후보가 없습니다. 요건을 조정하거나 보류 항목을 먼저 확인합니다.';}
  document.getElementById('pk-summary').textContent=sum;
 }
 boxes.forEach(function(b){b.addEventListener('change',run);});
 document.getElementById('pk-reset').addEventListener('click',function(){boxes.forEach(function(b){b.checked=false;});run();});
 run();
})();
"""
