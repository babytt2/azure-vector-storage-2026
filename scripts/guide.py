"""고객용 Markdown 문서 생성기(README.md, docs/ 중 기록 폴더 밖).

scripts/build.py 의 generate()가 호출합니다. 문서 순서는 site/index.html과 같습니다.
① 시작(README) → ②③④⑤ 결정 트리 → ⑥ 확인 결과 → ⑦ 요건 상세(카테고리) → 이전 안내 → ⑨ 도입 전 확인할 항목 → ⑩ 읽는 법과 근거 출처.
측정 차수와 과정, 검토 이력, 운영 기록, 내부 관측 ID는 넣지 않습니다.
"""
from __future__ import annotations

import re

RESULTS = "docs/results.md"
TREE = "docs/decision-tree.md"
AWS = "docs/aws-mapping.md"
AWS_SVC = "docs/aws-services.md"
BEFORE = "docs/before-adoption.md"
READING = "docs/reading.md"
SOURCES = "docs/sources.md"
MATRIX = "docs/matrix.md"
SCOPE = "docs/scope.md"
COUNT_WORD = {1: "한", 2: "두", 3: "세", 4: "네"}
# 공개판 사이트 주소(GitHub Pages). 저장소 이름이 바뀌면 이 한 줄만 고칩니다.
SITE_URL = "https://babytt2.github.io/azure-vector-storage-2026/"


class Guide:
    def __init__(self, d, st, b):
        self.d, self.st, self.b = d, st, b
        self.core = d.azure
        cats = [(b.R(d).cat_page(c["id"]), c["title"]) for c in d.categories]
        self.flow = ([("README.md", "시작"), (TREE, "결정 트리"), (RESULTS, "확인 결과")] + cats
                     + [(AWS_SVC, "AWS 벡터 서비스"), (AWS, "AWS에서 옮길 때"), (BEFORE, "도입 전 확인할 항목"), (READING, "읽는 법"), (SOURCES, "근거 출처")])


    # ------------------------------------------------------------ 공통
    def rel(self, page, to):
        return self.b.rel(page, to)

    def header(self, title):
        return [self.b.GENERATED_NOTE, "", f"# {title}", ""]

    def cat_page(self, cid):
        c = self.d.cat_by_id[cid]
        return f"docs/categories/{c['order']:02d}-{c['id']}.md"

    def req(self, page, rid, title=False):
        r = self.d.req_by_id[rid]
        text = f"{rid} {r['title']}" if title else rid
        return f"[{text}]({self.rel(page, self.cat_page(r['category']))}#{self.b.slug(rid)})"

    def link_reqs(self, page, text):
        """문장 속 요건 ID(예: KO-01)를 해당 요건 상세로 연결합니다."""
        return re.sub(r"(?<![\[#/A-Za-z0-9_-])([A-Z]{2,4}-\d{2})(?![\]A-Za-z0-9_-])",
                      lambda m: self.req(page, m.group(1)) if m.group(1) in self.d.req_by_id else m.group(1), text)

    def figure(self, page, dg):
        """개념도(docs/figures/*.svg)와 캡션. 캡션에는 근거 종류와 관련 요건을 적습니다."""
        import diagrams
        reqs = ", ".join(self.req(page, x) for x in dg["requirements"])
        return [f"![{dg['title']}]({self.rel(page, diagrams.file_name(dg))})", "",
                f"*그림. {dg['title']}* — {dg['summary']} 근거: {diagrams.basis_text(dg)}." + (f" 관련 요건: {reqs}." if reqs else ""), ""]

    def figures(self, page, kind, key=None):
        import diagrams
        out = []
        for dg in diagrams.placed(self.d, kind, key):
            out += self.figure(page, dg)
        return out

    def src(self, page, sid):
        return f"[{sid}]({self.rel(page, SOURCES)}#src-{self.b.slug(sid)})"

    def method(self, page, rid, sid, e):
        m, fs = self.b.verify_method(self.d, rid, sid, e)
        label = self.b.VERIFY_LABEL[m]
        if m == "doc":
            return label
        return f"[{label}]({self.rel(page, RESULTS)}#r-{self.b.topic_for(self.d, rid, fs)})"

    def marks(self, e):
        mk = []
        if e.get("preview"):
            mk.append("P")
        if self.b.interpretive_only(e):
            mk.append("†")
        return ("<sup>" + " ".join(mk) + "</sup>") if mk else ""

    def status(self, page, rid, sid, e, short=False):
        lab = self.b.STATUS_ICON[e["status"]] if short else self.b.STATUS_LABEL[e["status"]]
        return f"{lab}{self.marks(e)} · {self.method(page, rid, sid, e)}" if short else f"{lab}{self.marks(e)}"

    def eff(self, rid):
        return self.st["eff"][rid]

    def next_step(self, page):
        idx = [p for p, _ in self.flow].index(page) if page in [p for p, _ in self.flow] else None
        if idx is None:
            return ["", "---", "", f"**흐름으로 돌아가기** → [결정 트리]({self.rel(page, TREE)}) · [읽는 법]({self.rel(page, READING)})", ""]
        nxt = self.flow[idx + 1] if idx + 1 < len(self.flow) else ("README.md", "처음으로")
        prev = self.flow[idx - 1] if idx > 0 else None
        line = (f"← [{prev[1]}]({self.rel(page, prev[0])}) · " if prev else "") + f"**다음 단계** → [{nxt[1]}]({self.rel(page, nxt[0])})"
        return ["", "---", "", line, ""]

    def footer(self, page):
        m = self.d.meta
        return (f"문서 근거 기준일 {m['as_of']} · Azure 측정 {self.measure_period()} · [읽는 법]({self.rel(page, READING)}) · "
                f"[근거 출처]({self.rel(page, SOURCES)})\n")

    def measure_period(self):
        ds = [self.d.azure_runs["period"]["from"], self.d.azure_runs["period"]["to"]]
        return f"{ds[0]}~{ds[-1]}" if len(ds) > 1 else ds[0]

    def stage_of(self, page, rid):
        r = self.d.req_by_id[rid]
        g = self.d.gate_of.get(rid)
        if r["stage"] != "gate":
            return f"[3단계 규모·비용]({self.rel(page, TREE)}#sizing)"
        if g["id"].startswith("E"):
            return f"[1단계 범위 확인 {g['id']}]({self.rel(page, TREE)}#{self.b.slug(g['id'])})"
        return f"[2단계 필수 기능 {g['id']}]({self.rel(page, TREE)}#{self.b.slug(g['id'])})"

    def stage_short(self, rid):
        r = self.d.req_by_id[rid]
        g = self.d.gate_of.get(rid)
        return "규모·비용" if r["stage"] != "gate" else g["id"]

    def svc_heads(self):
        return " | ".join(s["short"] for s in self.core)

    def path_rows(self, ids):
        entry, rows, summary = self.b.select_rows(self.d, ids)
        return entry, rows, summary

    # ------------------------------------------------------------ ① 시작(README)
    def readme(self):
        page = "README.md"
        d, m, t = self.d, self.d.meta, self.d.tree
        L = self.header(m["title"])
        L += ["신규 비정형 문서 RAG에서 벡터 저장소를 고르는 가이드입니다. 비교 대상은 Azure AI Search, Azure Database for PostgreSQL Flexible Server(PG Flexible), Azure HorizonDB입니다. "
              "이 가이드로 정할 수 있는 것은 세 가지입니다. 고객에게 꼭 필요한 기능으로 어떤 서비스가 남는지, 남은 서비스가 어떤 조건을 지켜야 하는지, 그리고 고객 데이터로 무엇을 먼저 시험할지입니다. "
                "판정은 공식 문서를 기준으로 하고, 문서에 설명이 없거나 문서끼리 다른 칸은 Korea Central에서 합성 데이터로 측정해 정했습니다. 칸마다 확인 방법을 표시했습니다.", "",
                f"[사이트로 보기]({SITE_URL})", ""]
        L += ["## 결정 순서", "", "```mermaid", "flowchart LR",
              '    A["1단계<br/>범위 확인"] --> B["2단계<br/>필수 기능"] --> C["남은 후보"] --> D["3단계<br/>규모·비용"] --> E["고객 데이터<br/>PoC"]', "```", "",
              f"1. **범위 확인** — 기존 SQL Server, MongoDB 호환 DB, Cosmos DB, AWS API를 그대로 유지해야 하면 비교 범위 밖 경로로 나눕니다([1단계]({TREE}#step1)).",
              f"2. **필수 기능** — 관문 {len(t['gates'])}개에서 꼭 필요한 요건만 고릅니다. ❌ 미지원이면 탈락, ❓ 미확인과 ⏳ 추가 확인 필요는 보류, ◐ 부분 지원과 🔧 대체 구성은 조건을 받아들일 때만 남습니다([2단계]({TREE}#step2)).",
              f"3. **규모·비용** — 필수 기능을 통과한 후보끼리만 비교합니다([3단계]({TREE}#sizing)).",
              f"4. **고객 데이터 PoC** — 남은 후보를 고객 문서와 질의로 시험합니다([도입 전 확인할 항목]({BEFORE})).", ""]
        L += ["## 이런 상황이라면", "", "| 고객 상황 | 먼저 검토할 구성 | 예시 경로 |", "|---|---|---|"]
        for sc in t["scenarios"]:
            L.append(f"| {self.b.cell(sc['situation'])} | {self.b.cell(sc['start_with'])} | [결정 트리에서 보기]({TREE}#{self.b.slug(sc['id'])}) |")
        L += ["", "## 선택을 가르는 확인 결과", "", f"같은 합성 데이터로 세 서비스를 측정한 결과입니다. 주제를 누르면 결론, 조건, 고객 환경에서 확인할 점을 볼 수 있습니다. "
              + self.b.RANKING_NOTE.format(title=d.ranking["title"], href=f"{RESULTS}#ranking-method"), "",
              f"| 주제 | {self.svc_heads()} |", "|---|" + "---|" * len(self.core)]
        for tp in d.topics:
            L.append(f"| [{tp['title']}]({RESULTS}#r-{tp['id']}) | " + " | ".join(self.b.cell(tp["cells"][s["id"]]) for s in self.core) + " |")
        L += ["", "## 문서 순서", ""]
        L += [f"1. [결정 트리]({TREE}) — 범위 확인, 필수 기능 관문, 규모·비용, 상황별 예시 경로",
              f"2. [확인 결과]({RESULTS}) — 측정한 주제별 최종 결과",
              "3. 요건 상세 — " + ", ".join(f"[{c['title']}]({self.cat_page(c['id'])})" for c in d.categories),
              f"4. [AWS 벡터 서비스]({AWS_SVC}) — AWS 서비스별 기능과 서울 리전 제공 여부", f"5. [AWS에서 옮길 때]({AWS})",
              f"6. [도입 전 확인할 항목]({BEFORE}) — 고객 데이터 PoC와 제품팀 확인", f"7. [읽는 법]({READING})과 [근거 출처]({SOURCES})", "",
              f"요건 {len(d.requirements)}개의 판정을 한 표로 보려면 [요건 × 서비스 표]({MATRIX})를, 서비스별로 보려면 "
              + ", ".join(f"[{s['short']}](docs/services/{s['id']}.md)" for s in self.core) + f" 페이지를 봅니다. 비교 범위와 별도 역할은 [비교 범위]({SCOPE})에 있습니다. "
                f"같은 내용을 표와 그림으로 보는 사이트는 [{SITE_URL}]({SITE_URL})입니다.", ""]
        L += ["## 공개 전제", "", "- 판정은 공식 문서를 기준으로 하고, 문서에 설명이 없거나 문서끼리 다른 칸은 측정으로 정했습니다. 고객 데이터의 검색 품질, 성능, 가격을 보증하지 않습니다.",
              f"- 측정은 {self.measure_period()}에 Korea Central에서 합성 데이터로 했습니다. 공통 조건은 [읽는 법]({READING}#premises)에 있습니다.",
              "- 외부 평가 데이터셋의 원본은 포함하지 않으며 재배포하지 않습니다.", "",
              "측정 원본과 작성·검증 기록은 이 공개본에 넣지 않았습니다."]
        L += self.next_step(page) + [self.footer(page)]
        return page, "\n".join(L)

    # ------------------------------------------------------------ ②③④⑤ 결정 트리
    def tree(self):
        page = TREE
        d, t, b = self.d, self.d.tree, self.b
        L = self.header("결정 트리")
        L += ["필수 기능이 먼저 후보를 거르고, 규모와 비용은 남은 후보에만 적용합니다. 아래 판정 표시는 요건 데이터에서 계산합니다. "
              f"판정 옆 글자는 확인 방법입니다. `문서`는 공식 문서로 판정한 칸이고, `문서+실측`과 `실측`은 Azure 측정으로 동작을 확인한 칸입니다([읽는 법]({self.rel(page, READING)}#methods)).", ""]
        L += ["## 판단 원칙", ""] + [f"- {p}" for p in t["principles"]] + [""]
        en = t["entry"]
        L += [b.anchor("step1"), "## 1단계 · 범위 확인", "", f"가장 먼저 물을 질문은 **{t['first_question']}**입니다. 답에 따라 DB에서 바로 검색해야 하는지, 검색 사본을 둘 수 있는지가 갈립니다.", "",
              b.anchor("entry"), en["note"], "", "| 질문 | 해당하면 | 관련 요건 |", "|---|---|---|"]
        for n in en["nodes"]:
            see = f" 기능별 대응은 [AWS에서 옮길 때]({self.rel(page, AWS)})에 있습니다." if n.get("see_also") == "aws-mapping" else ""
            L.append(f"| {b.anchor(b.slug(n['id']))}**{n['id']}** {b.cell(n['question'])} | {b.cell(n['outcome'])}{see} | " + ", ".join(self.req(page, x) for x in n["requirements"]) + " |")
        L += ["", f"{COUNT_WORD.get(len(en['nodes']), len(en['nodes']))} 질문에 모두 해당하지 않으면 2단계로 갑니다.", ""]
        L += [b.anchor("step2"), "## 2단계 · 필수 기능", "",
              "관문마다 고객에게 **꼭 필요한 요건만** 고릅니다. 고른 요건 중 하나라도 ❌ 미지원이면 그 서비스는 탈락합니다. ❓ 미확인이나 ⏳ 추가 확인 필요가 있으면 확인될 때까지 보류합니다. "
              "◐ 부분 지원이나 🔧 대체 구성이 있으면 그 조건과 추가 설계를 받아들일 때만 남습니다. 남은 후보가 없으면 선택을 보류합니다.", "",
              f"요건을 체크하면 결과가 바로 보이는 선택표는 [site/index.html]({self.rel(page, 'site/index.html')})에 있습니다. 같은 규칙으로 명령줄에서도 계산할 수 있습니다: `python scripts/build.py select SEC-03 SYNC-01`.", "",
              "```mermaid", "flowchart TD", '    S(["1단계 범위 확인을 통과"])']
        gates = t["gates"]
        L.append(f'    S --> {gates[0]["id"]}')
        short = {s["id"]: s["short"] for s in d.services.values()}
        for i, g in enumerate(gates):
            ko = [f"{short[s['id']]} {sum(1 for r in g['requirements'] if self.eff(r)[s['id']]['status'] == 'not-supported')}" for s in self.core
                  if any(self.eff(r)[s["id"]]["status"] == "not-supported" for r in g["requirements"])]
            nxt = gates[i + 1]["id"] if i + 1 < len(gates) else "Z"
            label = f"{g['id']} {g['title']}<br/>" + ("미지원 요건 수: " + ", ".join(ko) if ko else "미지원 요건 없음")
            L.append(f'    {g["id"]}["{b.mm(label)}"] --> {nxt}')
        L += ['    Z(["남은 후보 → 3단계 규모·비용 → 고객 데이터 PoC"])', "```", ""]
        for g in gates:
            L += [b.anchor(b.slug(g["id"])), f"### {g['id']} · {g['title']}", "", f"**{g['question']}**", ""]
            if g.get("hint"):
                L += [f"고르는 법: {g['hint']}", ""]
            L += [
                  f"| 필수 요건 | {self.svc_heads()} |", "|---|" + "---|" * len(self.core)]
            for rid in g["requirements"]:
                L.append(f"| {self.req(page, rid, title=True)} | " + " | ".join(self.status(page, rid, s["id"], self.eff(rid)[s["id"]], short=True) for s in self.core) + " |")
            L.append("")
        rt = t["routing"]
        L += [b.anchor("routing"), "### 남은 후보가 둘 이상일 때 먼저 시험할 서비스", "", rt["note"], "", "```mermaid", "flowchart TD"]
        for n in rt["nodes"]:
            L.append(f'    {n["id"]}{{"{b.mm(n["question"])}"}}')
        for o in rt["outcomes"]:
            L.append(f'    {o["id"].replace("-", "")}["{b.mm(o["label"])}"]')
        for n in rt["nodes"]:
            for lab, key in (("예", "yes"), ("아니요", "no")):
                L.append(f'    {n["id"]} -->|{lab}| {n[key].replace("-", "")}')
        L += ["```", "", "| 질문 | 판단에 쓰는 요건 |", "|---|---|"]
        for n in rt["nodes"]:
            L.append(f"| {n['id']} {b.cell(n['question'])} | " + ", ".join(self.req(page, x) for x in n["requirements"]) + " |")
        L += [""]
        sz = t["sizing"]
        L += [b.anchor("sizing"), "## 3단계 · 규모·비용", "", "2단계를 통과한 후보에만 적용합니다.", ""] + [f"- {p}" for p in sz["principles"]]
        L += ["", f"| 요건 | {self.svc_heads()} |", "|---|" + "---|" * len(self.core)]
        for rid in sz["requirements"]:
            L.append(f"| {self.req(page, rid, title=True)} | " + " | ".join(self.status(page, rid, s["id"], self.eff(rid)[s["id"]], short=True) for s in self.core) + " |")
        L += ["", f"규모와 비용을 정한 뒤에는 남은 후보를 고객 데이터로 시험합니다([도입 전 확인할 항목]({self.rel(page, BEFORE)})).", ""]
        L += [b.anchor("paths"), "## 상황별 예시 경로", "", "상황마다 필수로 고른 요건이 결정 트리를 어떻게 지나는지 보여 줍니다. 결과는 위 규칙으로 계산했습니다.", ""]
        for sc in t["scenarios"]:
            gate_ids = [r for r in sc["requirements"] if d.req_by_id[r]["stage"] == "gate"]
            entry, rows, summary = self.path_rows(gate_ids)
            stops = []
            for g in [x for x in t["entry"]["nodes"] + gates if set(x["requirements"]) & set(sc["requirements"])]:
                stops.append(f"{g['id']} {g['title']}(" + ", ".join(self.req(page, r) for r in g["requirements"] if r in sc["requirements"]) + ")")
            sizing = [r for r in sc["requirements"] if d.req_by_id[r]["stage"] == "sizing"]
            if sizing:
                stops.append("3단계 규모·비용(" + ", ".join(self.req(page, r) for r in sizing) + ")")
            L += [b.anchor(b.slug(sc["id"])), f"### {sc['situation']}", "", f"- 먼저 검토할 구성: {sc['start_with']}", "- 지나는 단계: " + " → ".join(stops), "",
                  "| 서비스 | 2단계 결과 | 걸리는 요건 |", "|---|---|---|"]
            for row in rows:
                why = []
                for k, lab in (("eliminated_by", "미지원"), ("unverified", "미확인"), ("needs_confirmation", "추가 확인 필요"), ("partial", "부분 지원"), ("extra_setup", "대체 구성")):
                    if row[k]:
                        why.append(f"{lab} " + ", ".join(self.req(page, r) for r in row[k]))
                L.append(f"| {d.services[row['service']]['short']} | {row['result']} | {'; '.join(why) or '—'} |")
            L += ["", f"- 결과: {summary}", f"- 추천이 바뀌는 조건: {sc['changes_when']}", ""]
        L += self.next_step(page) + [self.footer(page)]
        return page, "\n".join(L)

    # ------------------------------------------------------------ ⑥ 확인 결과
    def results(self):
        page = RESULTS
        d, b = self.d, self.b
        L = self.header("확인 결과")
        L += [f"Azure에서 측정한 주제마다 최종 결과를 하나씩 정리했습니다. 각 주제는 결론, 조건, 고객 환경에서 확인할 점 순서입니다. "
              f"측정의 공통 조건(리전, 기간, 합성 데이터, 측정 위치)은 [읽는 법]({self.rel(page, READING)}#premises)에 있습니다. "
              + b.RANKING_NOTE.format(title=d.ranking["title"], href="#ranking-method"), "",
              f"| 주제 | {self.svc_heads()} |", "|---|" + "---|" * len(self.core)]
        for tp in d.topics:
            L.append(f"| [{tp['title']}](#r-{tp['id']}) | " + " | ".join(b.cell(tp["cells"][s["id"]]) for s in self.core) + " |")
        L.append("")
        rv = b.ranking_view(d)
        ko = next(c for c in d.poc["cases"] if c["id"] == "KO")
        L += [b.anchor("ranking-method"), f"## {rv['title']}", "", rv["definition"], "", rv["candidates"], ""] + self.figures(page, "ranking")
        L += [
              "| 질의 유형 | 질의 | 정답 청크 | 헷갈리기 쉬운 문서 |", "|---|---|---|---|"]
        L += [f"| {b.cell(r['type'])} | {b.cell(r['query'])} | " + "<br>".join(b.cell(x) for x in r["answer"]) + " | "
              + "<br>".join(b.cell(x) for x in r["confusable"]) + " |" for r in rv["rows"]]
        L += ["", "방식별 순위 기준은 다음과 같습니다.", ""] + [f"- **{m['name']}** {m['text']}" for m in rv["methods"]]
        L += ["", f"{rv['limit']} 고객 데이터로 확인할 항목은 [{ko['title']}]({self.rel(page, BEFORE)}#poc-{b.slug(ko['id'])})에 있습니다.", ""]
        for tp in d.topics:
            L += [b.anchor(f"r-{tp['id']}"), f"## {tp['title']}", "", f"**{tp['question']}**", "", f"**결론** {tp['conclusion']}", ""]
            L += [f"- {x}" for x in tp["details"]] + [""]
            L += [f"**조건** {tp['conditions']}", "", f"**고객 환경에서 확인할 점** {tp['check']}", ""] + self.figures(page, "topic", tp["id"])
            L += [
                  "관련 요건: " + ", ".join(self.req(page, r, title=True) for r in tp["requirements"]), ""]
            if tp.get("figure"):
                L += [f"그림과 표는 [site/index.html]({self.rel(page, 'site/index.html')}#{tp['figure']})에 있습니다.", ""]
        L += self.next_step(page) + [self.footer(page)]
        return page, "\n".join(L)

    # ------------------------------------------------------------ ⑦ 요건 상세
    def category(self, cat):
        page = self.cat_page(cat["id"])
        d, b = self.d, self.b
        reqs = [r for r in d.requirements if r["category"] == cat["id"]]
        L = self.header(f"{cat['title']} — 요건 상세")
        L += [f"> {cat['summary']}", ""]
        if cat.get("show_aws_paths"):
            L += ["## 서비스별 이전 경로", "", f"AWS에서 쓰는 기능마다 Azure에서 검토할 구성입니다. 판정의 뜻과 남는 차이, 대체를 보류할 조건은 [AWS에서 옮길 때]({self.rel(page, AWS)})에 있습니다.", "",
                  "| AWS 서비스 | 지금 쓰는 기능 | Azure 구성 | 판정 |", "|---|---|---|---|"]
            for m in d.aws_sorted:
                L.append(f"| {d.services[m['aws_service']]['short']} | [{b.cell(m['current'])}]({self.rel(page, AWS)}#{b.slug(m['id'])}) | {b.cell(m['azure_path'])} | {b.VERDICT_LABEL[m['verdict']]} |")
            L += ["", "## API, 엔진, 과금 방식을 그대로 유지해야 할 때", ""]
        L += [f"요건 {len(reqs)}개를 질문, 서비스별 판정과 확인 방법, 적용 방법과 제약, 근거 원문 순서로 정리했습니다. 기호와 확인 방법은 [읽는 법]({self.rel(page, READING)})에 있습니다.", "",
              f"| ID | 요건 | 결정 단계 | {self.svc_heads()} |", "|---|---|---|" + "---|" * len(self.core)]
        for r in reqs:
            L.append(f"| [{r['id']}](#{b.slug(r['id'])}) | {b.cell(r['title'])} | {self.stage_short(r['id'])} | "
                     + " | ".join(self.status(page, r["id"], s["id"], self.eff(r["id"])[s["id"]], short=True) for s in self.core) + " |")
        L.append("")
        L += self.figures(page, "category", cat["id"])
        for r in reqs:
            e_ = self.eff(r["id"])
            L += [b.anchor(b.slug(r["id"])), f"## {r['id']} · {r['title']}", "", f"**{r['question']}**", "", f"결정 단계: {self.stage_of(page, r['id'])}", ""]
            if r.get("note"):
                basis = " ".join(self.src(page, ev["source"]) for ev in r.get("note_evidence", []))
                L += [f"> {self.link_reqs(page, r['note'])}" + (f" 근거: {basis}" if basis else ""), ""]
            if r.get("same_purpose"):
                sp = r["same_purpose"]
                ams = ", ".join(f"[{d.aws_by_id[x]['current']}]({self.rel(page, AWS)}#{b.slug(x)})" for x in sp["mappings"])
                L += [f"**같은 목적만 필요하면** {sp['text']} AWS 대응: {ams}. 기능 요건: " + ", ".join(self.req(page, x, title=True) for x in sp["requirements"]) + ".", ""]
            L += ["| 서비스 | 판정 | 확인 방법 | 적용 방법 | 제약 |", "|---|---|---|---|---|"]
            for s in self.core:
                e = e_[s["id"]]
                cons = "<br>".join(self.link_reqs(page, b.cell(c)) for c in e.get("constraints", [])) or "—"
                L.append(f"| {s['short']} | {self.status(page, r['id'], s['id'], e)} | {self.method(page, r['id'], s['id'], e)} | {self.link_reqs(page, b.cell(e['how']))} | {cons} |")
            L += ["", "<details><summary>근거 원문</summary>", ""]
            for s in self.core:
                e = e_[s["id"]]
                for ev in e["evidence"]:
                    if ev["type"] == "poc-measured":
                        tp = b.topic_for(d, r["id"], [ev["finding"]])
                        L.append(f"- **{s['short']}** · Azure 측정 · {ev['claim']} ([확인 결과]({self.rel(page, RESULTS)}#r-{tp}))")
                        continue
                    src = ""
                    if "source" in ev:
                        src = f"{self.src(page, ev['source'])} ({d.sources[ev['source']]['date']}) "
                    L.append(f"- **{s['short']}** · {b.EVIDENCE_LABEL[ev['type']]} · {src}{ev['claim']}")
                    for q in ev.get("quotes", []):
                        L.append(f"  > “{q}”")
                v = d.verif.get((r["id"], s["id"]))
                if v:
                    tp = b.topic_for(d, r["id"], v["findings"])
                    L.append(f"- **{s['short']}** · Azure 측정으로 확인 · {v['shows']} ([확인 결과]({self.rel(page, RESULTS)}#r-{tp}))")
            L += ["", "</details>", ""]
        L += self.next_step(page) + [self.footer(page)]
        return page, "\n".join(L)


    # ------------------------------------------------------------ AWS 벡터 서비스
    def ev_src(self, page, ev):
        label = " (엔진 프로젝트 문서)" if ev.get("project") else ""
        return self.src(page, ev["source"]) + label

    def aws_services(self):
        page = AWS_SVC
        d, b = self.d, self.b
        a = d.aws_services_doc
        cols = a["glance_columns"]
        L = self.header("AWS 벡터 서비스")
        svs = a["services"]
        L += [a["intro"], "", "## 한눈에 보기", "", "| 항목 | " + " | ".join(f"[{sv['short']}](#{sv['id']})" for sv in svs) + " |", "|---|" + "---|" * len(svs)]
        for c in cols:
            L.append(f"| {c['title']} | " + " | ".join(b.cell(sv["glance"][c["key"]]) for sv in svs) + " |")
        L.append("| Azure에서 볼 요건 | " + " | ".join(", ".join(self.req(page, r) for r in sv["requirements"]) for sv in svs) + " |")
        L += ["", "표의 값은 아래 서비스별 설명과 근거 원문에서 옮겼습니다. '문서에 설명 없음'은 이 가이드가 찾은 공식 문서에 해당 설명이 없다는 뜻입니다.", ""]
        for sv in a["services"]:
            L += [b.anchor(sv["id"]), f"## {sv['name']}", "", sv["summary"], "", "| 항목 | 내용 | 근거 |", "|---|---|---|"]
            for it in sv["items"]:
                L.append(f"| {it['topic']} | {b.cell(it['text'])} | " + ", ".join(self.ev_src(page, ev) for ev in it["evidence"]) + " |")
            L += ["", "<details><summary>근거 원문</summary>", ""]
            for it in sv["items"]:
                for ev in it["evidence"]:
                    for q in ev["quotes"]:
                        L.append(f"- **{it['topic']}** · {self.ev_src(page, ev)}")
                        L.append(f"  > “{q}”")
            L += ["", "</details>", "", "Azure에서 볼 요건: " + ", ".join(self.req(page, r, title=True) for r in sv["requirements"]), ""]
        L += [b.anchor("others"), "## 그 밖의 옵션", "", "| 서비스 | 내용 | 이 가이드와의 관계 | 근거 |", "|---|---|---|---|"]
        for o in a["others"]:
            L.append(f"| {o['name']} | {b.cell(o['text'])} | {b.cell(o['relation'])} | " + ", ".join(self.ev_src(page, ev) for ev in o["evidence"]) + " |")
        L += ["", f"비교 범위와 별도 역할은 [비교 범위]({self.rel(page, SCOPE)})에 있습니다.", "", b.anchor("ask-first"), "## AWS 고객과 먼저 확인할 것", ""]
        L += [f"- {x}" for x in a["ask_first"]]
        L += ["", f"Azure로 옮길 때의 대응과 대체를 보류할 조건은 [AWS에서 옮길 때]({self.rel(page, AWS)})에 있습니다."]
        L += self.next_step(page) + [self.footer(page)]
        return page, "\n".join(L)

    # ------------------------------------------------------------ ⑧ AWS
    def aws(self):
        page = AWS
        d, b = self.d, self.b
        L = self.header("AWS에서 옮길 때")
        L += [self.b.aws_verdict_line(d), "", "같은 제품명이 아니라 **고객이 바꿀 수 없는 동작**을 기준으로 비교합니다. 판정은 지정한 API와 동작에 대한 것이며 제품 전체에 대한 판정이 아닙니다. "
              "Azure 구성은 설계안이며, 기존 AWS 환경의 요청과 응답 기록으로 같은 결과를 확인한 것은 아닙니다.", "",
              "판정: **기능 대응**(같은 목적의 기능이 있음) · **조합 필요**(별도 코드나 색인, 운영이 필요) · **직접 대응 곤란**(지정한 API와 동작을 그대로 제공한다는 공식 근거가 없음)", "",
              "## 먼저 기록할 것", ""] + [f"- {q}" for q in d.aws["intake_questions"]] + [""]
        L += ["## 대응 요약", "", "| ID | AWS | 지금 쓰는 기능과 유지할 조건 | Azure에서 검토할 구성 | 판정 |", "|---|---|---|---|---|"]
        for m in d.aws_sorted:
            L.append(f"| [{m['id']}](#{b.slug(m['id'])}) | {d.services[m['aws_service']]['short']} | {b.cell(m['current'])} | {b.cell(m['azure_path'])} | {b.VERDICT_LABEL[m['verdict']]} |")
        L.append("")
        for m in d.aws_sorted:
            L += [b.anchor(b.slug(m["id"])), f"### {m['id']} · {m['current']}", "",
                  f"- AWS: {d.services[m['aws_service']]['name']}", f"- Azure 구성: {m['azure_path']}", f"- 판정: **{b.VERDICT_LABEL[m['verdict']]}**",
                  f"- 대체를 보류할 조건: {m['hold_if']}", "- 관련 요건: " + ", ".join(self.req(page, x, title=True) for x in m["requirements"]),
                  "- 근거: " + ", ".join(self.src(page, x) for x in m["sources"]), "", "남는 차이", ""]
            L += [f"- {x}" for x in m["differences"]] + [""]
        L += ["## AWS 서비스 요약", ""]
        for s in d.aws_services:
            L += [b.anchor(b.slug(s["id"])), f"### {s['name']}", "", s["summary"], ""]
            L += [f"- {f['text']} (" + ", ".join(self.src(page, x) for x in f["sources"]) + ")" for f in s["facts"]] + [""]
        L += self.next_step(page) + [self.footer(page)]
        return page, "\n".join(L)

    # ------------------------------------------------------------ ⑨ 도입 전 확인할 항목
    def poc_items(self):
        out = []
        for c in self.d.poc["cases"]:
            out.append({"id": c["id"], "title": c["title"], "group": c["group"], "purpose": c["purpose"], "method": c["method"], "criteria": c["pass_criteria"]})
        return out

    def hold_cells(self):
        out = []
        for r in self.d.requirements:
            for s in self.core:
                e = self.eff(r["id"])[s["id"]]
                if e["status"] in self.b.HOLD or e.get("preview"):
                    out.append((r, s, e))
        return out

    def before(self):
        page = BEFORE
        d, b = self.d, self.b
        L = self.header("도입 전 확인할 항목")
        L += ["남은 후보를 정했다면 두 가지를 확인합니다. 하나는 고객 데이터로 시험할 PoC 항목이고, 다른 하나는 문서와 측정으로 정할 수 없어 제품팀에 물어야 할 항목입니다.", "",
              b.anchor("poc"), "## 고객 데이터로 확인할 PoC 항목", ""]
        for gk, glab in b.POC_GROUP_LABEL.items():
            items = [x for x in self.poc_items() if x["group"] == gk]
            if not items:
                continue
            L += [f"### {glab}", "", "| 항목 | 목적 | 방법 | 판정 기준 |", "|---|---|---|---|"]
            for x in items:
                L.append(f"| {b.anchor('poc-' + b.slug(x['id']))}{b.cell(x['title'])} | {b.cell(x['purpose'])} | {b.cell(x['method'])} | {b.cell(x['criteria'])} |")
            L.append("")
        L += [b.anchor("product-team"), "## 제품팀 확인이 필요한 항목", "", "| 항목 | 이유 | 확인할 내용 | 관련 요건 |", "|---|---|---|---|"]
        for it in d.adoption["product_team"]:
            L.append(f"| {b.cell(it['topic'])} | {b.cell(it['why'])} | {b.cell(it['ask'])} | " + ", ".join(self.req(page, x) for x in it["requirements"]) + " |")
        L += ["", "### 보류이거나 Preview 기능에 기대는 칸", "", "보류 칸은 확인 전까지 통과가 아니며, Preview 칸은 GA 이후 다시 확인합니다.", "",
              "| 요건 | 서비스 | 판정 | 적용 방법 |", "|---|---|---|---|"]
        for r, s, e in self.hold_cells():
            L.append(f"| {self.req(page, r['id'], title=True)} | {s['short']} | {self.status(page, r['id'], s['id'], e)} | {b.cell(e['how'])} |")
        L += self.next_step(page) + [self.footer(page)]
        return page, "\n".join(L)

    # ------------------------------------------------------------ ⑩ 읽는 법과 출처
    def method_counts(self):
        out = {s["id"]: {k: 0 for k in self.b.VERIFY_ORDER} for s in self.core}
        for r in self.d.requirements:
            for s in self.core:
                m, _ = self.b.verify_method(self.d, r["id"], s["id"], self.eff(r["id"])[s["id"]])
                out[s["id"]][m] += 1
        return out

    def reading(self):
        page = READING
        d, b, m = self.d, self.b, self.d.meta
        L = self.header("읽는 법")
        L += [b.anchor("status"), "## 판정 기호", "", "| 판정 | 뜻 |", "|---|---|"]
        L += [f"| {b.STATUS_LABEL[k]} | {b.cell(m['status_definitions'][k])} |" for k in b.STATUS_ORDER if k != "out-of-scope"]
        L += ["", "판정 옆의 <sup>P</sup>는 Preview 기능에 기대는 판정이고, <sup>†</sup>는 공식 사실에서 설계 해석이나 계산으로 이끌어 낸 판정입니다.", ""]
        mc = self.method_counts()
        L += [b.anchor("methods"), "## 확인 방법", "", "| 표시 | 뜻 |", "|---|---|"]
        L += [f"| {b.VERIFY_LABEL[k]} | {b.cell(m['verification_methods'][k])} |" for k in b.VERIFY_ORDER]
        L += ["", "`문서+실측`과 `실측`을 누르면 해당 확인 결과로 갑니다. 관련 측정이 있어도 판정 내용을 보여 주지 못하면 `문서`로 둡니다. 처리 위치, SLA, 가격, 한도가 그런 예입니다.", "",
              f"| 서비스 | " + " | ".join(b.VERIFY_LABEL[k] for k in b.VERIFY_ORDER) + " |", "|---|" + "---|" * len(b.VERIFY_ORDER)]
        L += [f"| {s['short']} | " + " | ".join(str(mc[s['id']][k]) for k in b.VERIFY_ORDER) + " |" for s in self.core]
        L += ["", b.anchor("premises"), "## 측정의 공통 조건", ""] + [f"- {x}" for x in m["measurement_premises"]]
        L += [f"- '정답 1위'의 뜻과 질의, 정답, 순위 기준은 [확인 결과의 {self.d.ranking['title']}]({self.rel(READING, RESULTS)}#ranking-method)에 있습니다.", ""]
        L += [b.anchor("disclaimer"), "## 공개 전제", ""] + [f"- {x['text']}" for x in m["disclaimers"] if x.get("audience") != "records"] + [""]
        L += [b.anchor("evidence"), "## 근거 유형", "", "| 근거 유형 | 뜻 |", "|---|---|"]
        L += [f"| {b.EVIDENCE_LABEL[k]} | {b.cell(v)} |" for k, v in m["evidence_type_definitions"].items()]
        L += ["", f"근거 목록은 [근거 출처]({self.rel(page, SOURCES)})에 있습니다. 측정 원본과 작성·검증 기록은 이 공개본에 넣지 않았습니다."]
        L += self.next_step(page) + [self.footer(page)]
        return page, "\n".join(L)

    def sources(self):
        page = SOURCES
        d, b = self.d, self.b
        kind = {"updated": "갱신", "published": "발표", "accessed": "조회"}
        L = self.header("근거 출처")
        L += ["기준일은 페이지 갱신일이나 발표일이며, 일자가 없는 자료는 조회일입니다. 설계를 확정하기 전에 최신 내용을 확인하십시오.", "",
              "| ID | 제목 | 유형 | 기준일 | 사용처 |", "|---|---|---|---|---|"]
        use: dict[str, set[str]] = {}
        for r in d.requirements:
            for sid, e in r["services"].items():
                for ev in e["evidence"]:
                    if "source" in ev:
                        use.setdefault(ev["source"], set()).add(r["id"])
        order = list(d.req_by_id)
        for s in d.sources_list:
            refs = ", ".join(self.req(page, x) for x in sorted(use.get(s["id"], []), key=order.index))
            note = f"<br>{b.cell(s['note'])}" if s.get("note") else ""
            L.append(f"| {b.anchor('src-' + b.slug(s['id']))}{s['id']} | [{b.cell(s['title'])}]({s['url']}){note} | {s['publisher']} | {s['date']} ({kind[s['date_kind']]}) | {refs or '—'} |")
        L += self.next_step(page) + [self.footer(page)]
        return page, "\n".join(L)

    # ------------------------------------------------------------ 참고 문서
    def matrix(self):
        page = MATRIX
        d, b = self.d, self.b
        L = self.header("요건 × 서비스 표")
        L += [f"요건 {len(d.requirements)}개의 서비스별 판정과 확인 방법입니다. 요건 ID를 누르면 상세로 갑니다. 기호와 확인 방법은 [읽는 법]({self.rel(page, READING)})에 있습니다.", ""]
        for c in d.categories:
            reqs = [r for r in d.requirements if r["category"] == c["id"]]
            L += [f"## [{c['title']}]({self.rel(page, self.cat_page(c['id']))})", "", f"| ID | 요건 | 결정 단계 | {self.svc_heads()} |", "|---|---|---|" + "---|" * len(self.core)]
            for r in reqs:
                L.append(f"| {self.req(page, r['id'])} | {b.cell(r['title'])} | {self.stage_short(r['id'])} | "
                         + " | ".join(self.status(page, r["id"], s["id"], self.eff(r["id"])[s["id"]], short=True) for s in self.core) + " |")
            L.append("")
        L += ["## 서비스별 판정 수", "", "| 서비스 | " + " | ".join(b.STATUS_LABEL[k] for k in b.STATUS_ORDER if k != "out-of-scope") + " |", "|---|" + "---|" * (len(b.STATUS_ORDER) - 1)]
        for s in self.core:
            L.append(f"| {s['short']} | " + " | ".join(str(self.st["counts"][s["id"]][k]) for k in b.STATUS_ORDER if k != "out-of-scope") + " |")
        mc = self.method_counts()
        L += ["", "## 서비스별 확인 방법 수", "", "| 서비스 | " + " | ".join(b.VERIFY_LABEL[k] for k in b.VERIFY_ORDER) + " |", "|---|" + "---|" * len(b.VERIFY_ORDER)]
        L += [f"| {s['short']} | " + " | ".join(str(mc[s['id']][k]) for k in b.VERIFY_ORDER) + " |" for s in self.core]
        L += self.next_step(page) + [self.footer(page)]
        return page, "\n".join(L)

    def service(self, s):
        page = f"docs/services/{s['id']}.md"
        d, b = self.d, self.b
        L = self.header(f"{s['name']} — 요건별 판정")
        L += [f"> {s['summary']}", "", f"- 유형: {s['kind']}", f"- 역할: {s.get('role_note', '')}", "", "## 공식 문서의 주요 조건", ""]
        L += [f"- {f['text']} (" + ", ".join(self.src(page, x) for x in f["sources"]) + ")" for f in s["facts"]]
        for k in ["not-supported", "unverified", "needs-confirmation", "workaround", "partial", "supported"]:
            rows = [r for r in d.requirements if self.eff(r["id"])[s["id"]]["status"] == k]
            if not rows:
                continue
            L += ["", f"## {b.STATUS_LABEL[k]} ({len(rows)})", "", "| 요건 | 확인 방법 | 적용 방법 | 제약 |", "|---|---|---|---|"]
            for r in rows:
                e = self.eff(r["id"])[s["id"]]
                cons = "<br>".join(b.cell(c) for c in e.get("constraints", [])) or "—"
                L.append(f"| {self.req(page, r['id'], title=True)}{self.marks(e)} | {self.method(page, r['id'], s['id'], e)} | {b.cell(e['how'])} | {cons} |")
        L += self.next_step(page) + [self.footer(page)]
        return page, "\n".join(L)

    def scope(self):
        page = SCOPE
        d, b = self.d, self.b
        L = self.header("비교 범위와 별도 역할")
        L += ["신규 비정형 문서 RAG의 비교, 결정 트리, PoC는 아래 **비교 대상** 3개 서비스로 한정합니다. 나머지 Azure 서비스는 역할만 구분합니다. "
              "이는 범위 결정이며 해당 서비스의 품질이나 적합성에 대한 판단이 아닙니다.", "", "| 구분 | 서비스 | 이 가이드에서의 역할 |", "|---|---|---|"]
        label = {"core": "비교 대상", "existing-db-exception": "기존 DB 활용 예외", "separate-role": "별도 역할"}
        for s in d.azure_all:
            L.append(f"| {label[s['role']]} | {b.anchor(b.slug(s['id']))}{s['name']} | {b.cell(s.get('role_note', ''))} |")
        L += ["", "## 기존 DB를 유지해야 할 때", "",
              f"이미 쓰는 SQL Server나 MongoDB 호환 DB의 API를 유지해야 하면 [1단계 범위 확인]({self.rel(page, TREE)}#entry)의 E1에서 기존 DB 활용 예외로 나뉩니다"
              f"({self.req(page, 'DB-03', title=True)}, {self.req(page, 'DB-02', title=True)}). 기존 Cosmos DB for NoSQL 유지({self.req(page, 'DB-01', title=True)})는 E2에서 별도 경로로 나뉩니다. "
              f"기존 PostgreSQL + pgvector SQL 유지({self.req(page, 'DB-04', title=True)})는 비교 대상 안에서 충족되므로 2단계 G1에서 판단합니다."]
        L += self.next_step(page) + [self.footer(page)]
        return page, "\n".join(L)

    def render(self):
        pages = [self.readme(), self.tree(), self.results(), self.aws_services(), self.aws(), self.before(), self.reading(), self.sources(), self.matrix(), self.scope()]
        pages += [self.category(c) for c in self.d.categories]
        pages += [self.service(s) for s in self.core]
        return pages


def render(d, st, b):
    return Guide(d, st, b).render()
