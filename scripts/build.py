#!/usr/bin/env python3
"""data/ 를 단일 원천으로 검증하고 docs/·README.md 를 생성합니다.

사용법:
  python scripts/build.py validate          # 스키마·상호 참조·PoC 사전 정답 검산
  python scripts/build.py build             # 검증 후 문서 생성
  python scripts/build.py check             # 검증 + 생성물이 data/ 와 일치하는지, 내부 링크가 깨지지 않았는지 확인(CI용)
  python scripts/build.py select KO-01 SEC-03 [--json]   # 필수 요건으로 후보 탈락·주의 계산
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

sys.path.insert(0, str(Path(__file__).resolve().parent))

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
SCHEMAS = ROOT / "schemas"
POC_DIR = ROOT / "poc"

GENERATED_NOTE = "<!-- 이 파일은 scripts/build.py 가 data/ 에서 생성합니다. 직접 수정하지 말고 data/ 를 고친 뒤 다시 생성하십시오. -->"
STATUS_ORDER = ["supported", "partial", "workaround", "not-supported", "unverified", "needs-confirmation", "out-of-scope"]
# 통과가 아니며 확인될 때까지 후보에서 보류하는 상태
HOLD = {"unverified", "needs-confirmation"}
JUDGED = {"supported", "partial", "workaround", "not-supported"}
SOURCED = {"official-doc", "public-measurement", "vendor-claim", "community-unofficial"}
STATUS_LABEL = {
    "supported": "✅ 지원",
    "partial": "◐ 부분 지원",
    "workaround": "🔧 대체 구성",
    "not-supported": "❌ 미지원",
    "unverified": "❓ 미확인",
    "needs-confirmation": "⏳ 추가 확인 필요",
    "out-of-scope": "⊘ 범위 밖",
}
STATUS_ICON = {k: v.split(" ")[0] for k, v in STATUS_LABEL.items()}
EVIDENCE_LABEL = {
    "official-doc": "공식 문서",
    "public-measurement": "공개 측정",
    "vendor-claim": "공급자 발표",
    "poc-measured": "Azure 측정",
    "project-calculation": "계산",
    "design-interpretation": "설계 해석",
    "community-unofficial": "비공식 사례",
}
INTERPRETIVE = {"design-interpretation", "project-calculation"}
# 칸별 확인 방법(문서, 문서+실측, 실측). 정의는 data/meta.yaml verification_methods.
VERIFY_ORDER = ["doc", "doc+measured", "measured"]
VERIFY_LABEL = {"doc": "문서", "doc+measured": "문서+실측", "measured": "실측"}
RECORDS = "docs/records"
# 고객 문서(README, docs/ 중 기록 폴더 밖, site/)에 나오면 안 되는 표현: 측정 차수와 과정, 검토 이력, 운영 기록, 내부 ID
from public_guard import CUSTOMER_BANNED  # noqa: E402
VERDICT_LABEL = {
    "functional-match": "기능 대응",
    "composition-required": "조합 필요",
    "hard-to-replace": "직접 대응 곤란",
}
POC_GROUP_LABEL = {"smoke": "리전·모델·버전 확인", "functional": "기능·보안·데이터 무결성", "scale": "규모·운영 비용"}
IMPLICIT_HOW = "검증 자료에 이 서비스에 대한 근거가 없어 미확인으로 둡니다(데이터 미기재)."
OOS_HOW = "주 검토 대상이 아닌 기존 DB 경로 서비스이며 이 칸은 조사하지 않았습니다(범위 밖)."


# ---------------------------------------------------------------- 로딩
def load_yaml(path: Path):
    with path.open(encoding="utf-8") as f:
        return yaml.safe_load(f)


class Data:
    def __init__(self) -> None:
        self.files: dict[str, object] = {}
        self.meta = self._load("data/meta.yaml")
        self.categories = sorted(self._load("data/categories.yaml")["categories"], key=lambda c: c["order"])
        self.cat_by_id = {c["id"]: c for c in self.categories}
        self.sources_list = self._load("data/sources.yaml")["sources"]
        self.sources = {s["id"]: s for s in self.sources_list}
        self.service_files = sorted((DATA / "services").glob("*.yaml"))
        svc = [self._load(p.relative_to(ROOT).as_posix()) for p in self.service_files]
        self.services = {s["id"]: s for s in sorted(svc, key=lambda s: s["order"])}
        self.azure_all = [s for s in self.services.values() if s["vendor"] == "azure"]
        self.azure = [s for s in self.azure_all if s["role"] == "core"]
        self.aws_services = [s for s in self.services.values() if s["vendor"] == "aws"]
        self.req_files = sorted((DATA / "requirements").glob("*.yaml"))
        self.req_docs = [(p, self._load(p.relative_to(ROOT).as_posix())) for p in self.req_files]
        self.requirements = []
        for _, doc in self.req_docs:
            for r in doc["requirements"]:
                r = dict(r)
                r["category"] = doc["category"]
                self.requirements.append(r)
        cat_order = {c["id"]: c["order"] for c in self.categories}
        self.requirements.sort(key=lambda r: (cat_order.get(r["category"], 999), r["id"]))
        self.req_by_id = {r["id"]: r for r in self.requirements}
        self.tree = self._load("data/decision-tree.yaml")
        self.aws = self._load("data/aws-mapping.yaml")
        # 범주 설명의 {aws_...} 자리는 aws-mapping 판정 수와 AWS 범주 요건 수로 채웁니다.
        vc = {k: sum(1 for m in self.aws["mappings"] if m["verdict"] == k) for k in VERDICT_LABEL}
        self.aws_counts = {"aws_total": len(self.aws["mappings"]), "aws_requirements": sum(1 for r in self.requirements if r["category"] == "aws-migration"),
                           **{"aws_" + k.replace("-", "_"): v for k, v in vc.items()}}
        self.categories = [dict(c, summary=c["summary"].format(**self.aws_counts)) if "{aws_" in c["summary"] else c for c in self.categories]
        self.cat_by_id = {c["id"]: c for c in self.categories}
        self.aws_by_id = {m["id"]: m for m in self.aws["mappings"]}
        self.aws_sorted = sorted(self.aws["mappings"], key=lambda m: (list(VERDICT_LABEL).index(m["verdict"]), int(m["id"].split("-")[1])))
        self.azure_runs = self._load("data/azure-runs.yaml")
        self.az_findings = self.azure_runs["findings"]
        self.az_by_id = {f["id"]: f for f in self.az_findings}
        self.poc = self._load("poc/cases.yaml")
        self.poc_by_id = {c["id"]: c for c in self.poc["cases"]}
        with (ROOT / self.poc["fixture"]).open(encoding="utf-8") as f:
            self.fixtures = json.load(f)
        self.gate_of = {rid: g for g in self.tree["entry"]["nodes"] + self.tree["gates"] for rid in g["requirements"]}
        self.verification = self._load("data/verification.yaml")
        self.verif = {(c["requirement"], c["service"]): c for c in self.verification["cells"]}
        self.doc_notes = {(c["requirement"], c["service"]): c["note"] for c in self.verification["doc_notes"]}
        _res = self._load("data/results.yaml")
        self.topics = _res["topics"]
        self.ranking = _res["ranking_method"]
        self.topic_by_id = {t["id"]: t for t in self.topics}
        self.adoption = self._load("data/adoption-checks.yaml")
        self.diagrams = self._load("data/diagrams.yaml")["diagrams"]
        self.aws_services_doc = self._load("data/aws-services.yaml")
        qv = ROOT / "data" / "quote-verification.json"
        self.quote_records = json.loads(qv.read_text(encoding="utf-8"))["records"] if qv.exists() else {}

    def _load(self, rel: str):
        obj = load_yaml(ROOT / rel)
        self.files[rel] = obj
        return obj

    def effective(self, req: dict) -> dict[str, dict]:
        """요건 × Azure 서비스 판정. 기재되지 않은 서비스는 근거 없음으로 unverified 처리합니다."""
        out = {}
        for s in self.azure:
            e = req["services"].get(s["id"])
            core = s["role"] == "core"
            if e is None:
                out[s["id"]] = {"status": "unverified" if core else "out-of-scope", "how": IMPLICIT_HOW if core else OOS_HOW,
                                "evidence": [], "implicit": True}
            else:
                out[s["id"]] = e
        return out


def measured_basis(entry: dict) -> list[str]:
    """이 칸의 판정 근거로 쓴 Azure 실측 관측 ID(공식 문서에 설명이 없거나 충돌해 실측으로 정한 칸)."""
    return [ev["finding"] for ev in entry.get("evidence", []) if ev["type"] == "poc-measured"]


def superseded(d: "Data", fid: str) -> bool:
    return bool(d.az_by_id.get(fid, {}).get("superseded_by"))


def verify_method(d: "Data", rid: str, sid: str, e: dict) -> tuple[str, list[str]]:
    """칸의 확인 방법과 근거 관측. 실측으로 판정한 칸 → measured, 문서 판정을 실측이 보여 준 칸 → doc+measured, 나머지 → doc."""
    mb = measured_basis(e)
    if mb:
        return "measured", mb
    v = d.verif.get((rid, sid))
    if v:
        return "doc+measured", v["findings"]
    return "doc", []


def verify_line(d: "Data", rid: str, sid: str, e: dict) -> str:
    m, _ = verify_method(d, rid, sid, e)
    if m == "measured":
        return " ".join(ev["claim"] for ev in e["evidence"] if ev["type"] == "poc-measured")
    if m == "doc+measured":
        return d.verif[(rid, sid)]["shows"]
    note = d.doc_notes.get((rid, sid))
    first = next((ev["claim"] for ev in e.get("evidence", []) if ev["type"] != "poc-measured"), "근거 없음")
    return f"공식 문서: {first}" + (f" ({note})" if note else "")


def aws_verdict_line(d: "Data") -> str:
    c = d.aws_counts
    return (f"AWS 벡터 기능 {c['aws_total']}개의 Azure 대응은 {VERDICT_LABEL['functional-match']} {c['aws_functional_match']}개, "
            f"{VERDICT_LABEL['composition-required']} {c['aws_composition_required']}개, {VERDICT_LABEL['hard-to-replace']} {c['aws_hard_to_replace']}개입니다. "
            f"{VERDICT_LABEL['hard-to-replace']}은 지정한 API·동작을 그대로 제공한다는 근거가 없다는 뜻이며, 이전 자체가 안 된다는 뜻이 아닙니다.")


def ranking_view(d: "Data") -> dict:
    """확인 결과의 '질의와 정답, 순위를 매긴 방법' 절. 질의 표는 픽스처에서 직접 만듭니다."""
    rm = d.ranking
    sec = d.fixtures[rm["fixture_section"]]
    body = {c["chunk_id"]: c["body"] for c in sec["chunks"]}
    total, visible = len(sec["chunks"]), len(sec["chunks"]) - len(sec["forbidden_ids_for_principal"])
    fmt = lambda x: x.format(total=total, visible=visible)
    rows = [{"type": q["type"], "query": q["query"], "answer": [body[i] for i in q["relevant_ids"]],
             "confusable": [body[i] for i in q["hard_negative_ids"]]} for q in sec["relevance_queries"]]
    return {"title": rm["title"], "definition": rm["definition"], "candidates": fmt(rm["candidates"]),
            "methods": rm["methods"], "limit": fmt(rm["limit"]), "rows": rows}


RANKING_NOTE = "'정답 1위'는 질의마다 미리 정해 둔 정답 청크가 검색 결과 첫 번째로 나왔다는 뜻이며, 질의와 정답은 [{title}]({href})에 있습니다."


def topic_for(d: "Data", rid: str, findings: list[str]) -> str | None:
    """실측이 들어간 칸이 연결될 '확인 결과' 주제. 요건과 관측이 모두 맞는 주제 → 요건이 맞는 주제 → 관측이 맞는 주제 순."""
    fs = set(findings)
    for t in d.topics:
        if rid in t["requirements"] and fs & set(t["findings"]):
            return t["id"]
    for t in d.topics:
        if rid in t["requirements"]:
            return t["id"]
    for t in d.topics:
        if fs & set(t["findings"]):
            return t["id"]
    return None


def interpretive_only(entry: dict) -> bool:
    """판정이 인용된 사실에서 설계 해석·계산으로 도출되었는지(†)."""
    ev = entry.get("evidence") or []
    return entry["status"] in JUDGED and any(e["type"] in INTERPRETIVE for e in ev)


def quote_key(source: str, quote: str) -> str:
    from quotes import quote_key as qk
    return qk(source, quote)


# ---------------------------------------------------------------- 검증
def validate(d: Data) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    def schema_check(schema_name: str, obj, label: str):
        schema = json.loads((SCHEMAS / schema_name).read_text(encoding="utf-8"))
        for err in sorted(Draft202012Validator(schema).iter_errors(obj), key=lambda e: list(e.path)):
            path = "/".join(str(p) for p in err.path)
            errors.append(f"[schema] {label}: {path}: {err.message}")

    schema_check("meta.schema.json", d.meta, "data/meta.yaml")
    schema_check("categories.schema.json", d.files["data/categories.yaml"], "data/categories.yaml")
    schema_check("sources.schema.json", d.files["data/sources.yaml"], "data/sources.yaml")
    for p in d.service_files:
        rel = p.relative_to(ROOT).as_posix()
        schema_check("service.schema.json", d.files[rel], rel)
        if d.files[rel]["id"] != p.stem:
            errors.append(f"{rel}: id 와 파일명이 다릅니다")
    for p, doc in d.req_docs:
        schema_check("requirements.schema.json", doc, p.relative_to(ROOT).as_posix())
    schema_check("decision-tree.schema.json", d.tree, "data/decision-tree.yaml")
    schema_check("aws-mapping.schema.json", d.aws, "data/aws-mapping.yaml")
    schema_check("poc-cases.schema.json", d.poc, "poc/cases.yaml")
    schema_check("poc-fixtures.schema.json", d.fixtures, d.poc["fixture"])
    schema_check("azure-runs.schema.json", d.azure_runs, "data/azure-runs.yaml")
    schema_check("verification.schema.json", d.verification, "data/verification.yaml")
    schema_check("results.schema.json", d.files["data/results.yaml"], "data/results.yaml")
    schema_check("adoption-checks.schema.json", d.adoption, "data/adoption-checks.yaml")
    schema_check("diagrams.schema.json", d.files["data/diagrams.yaml"], "data/diagrams.yaml")
    schema_check("aws-services.schema.json", d.aws_services_doc, "data/aws-services.yaml")
    if errors:
        return errors, warnings

    def dup(ids, label):
        seen = set()
        for i in ids:
            if i in seen:
                errors.append(f"중복 ID ({label}): {i}")
            seen.add(i)

    dup([c["id"] for c in d.categories], "category")
    dup([c["prefix"] for c in d.categories], "category prefix")
    dup([s["id"] for s in d.sources_list], "source")
    dup([r["id"] for r in d.requirements], "requirement")
    dup([c["id"] for c in d.poc["cases"]], "poc")

    used_sources: set[str] = set()

    def need_src(sid, where):
        used_sources.add(sid)
        if sid not in d.sources:
            errors.append(f"{where}: 알 수 없는 출처 {sid}")

    def need_req(rid, where):
        if rid not in d.req_by_id:
            errors.append(f"{where}: 알 수 없는 요건 {rid}")

    def need_poc(pid, where):
        if pid not in d.poc_by_id:
            errors.append(f"{where}: 알 수 없는 PoC {pid}")

    for s in d.services.values():
        for f in s["facts"]:
            for sid in f["sources"]:
                need_src(sid, f"services/{s['id']}")

    doc_only = set(d.meta["measurement_policy"]["doc_only_requirements"])
    vf = ROOT / "data" / "quote-verification.json"
    verified = json.loads(vf.read_text(encoding="utf-8"))["records"] if vf.exists() else {}
    for p, doc in d.req_docs:
        rel = p.relative_to(ROOT).as_posix()
        cat = d.cat_by_id.get(doc["category"])
        if not cat:
            errors.append(f"{rel}: 알 수 없는 카테고리 {doc['category']}")
            continue
        if p.stem != f"{cat['order']:02d}-{cat['id']}":
            errors.append(f"{rel}: 파일명은 {cat['order']:02d}-{cat['id']}.yaml 이어야 합니다")
        for r in doc["requirements"]:
            where = f"{rel}:{r['id']}"
            if not r["id"].startswith(cat["prefix"] + "-"):
                errors.append(f"{where}: ID 접두어가 카테고리({cat['prefix']})와 다릅니다")
            for pid in r["poc"]:
                need_poc(pid, where)
            for sid, e in r["services"].items():
                svc = d.services.get(sid)
                if not svc or svc["vendor"] != "azure":
                    errors.append(f"{where}: 서비스 {sid} 는 Azure 서비스 정의에 없습니다")
                for ev in e["evidence"]:
                    if "source" in ev:
                        need_src(ev["source"], f"{where}/{sid}")
                    if ev["type"] == "poc-measured":
                        f_ = d.az_by_id.get(ev.get("finding"))
                        if not f_:
                            errors.append(f"{where}/{sid}: 실측 근거가 존재하지 않는 관측 {ev.get('finding')}을 가리킵니다")
                        else:
                            if sid not in f_["services"]:
                                errors.append(f"{where}/{sid}: 실측 근거 {f_['id']}는 이 서비스를 측정하지 않았습니다")
                            if r["id"] not in f_["requirements"]:
                                errors.append(f"{where}/{sid}: 실측 근거 {f_['id']}의 관련 요건에 {r['id']}가 없습니다")
                        if r["id"] in doc_only:
                            errors.append(f"{where}/{sid}: {r['id']}는 문서로만 판정하는 요건이라 실측을 판정 근거로 쓸 수 없습니다")
                    if ev.get("quotes") and ev["type"] in INTERPRETIVE:
                        errors.append(f"{where}/{sid}: 해석·계산 근거에는 원문 인용(quotes)을 둘 수 없습니다")
                    if ev["type"] in SOURCED:
                        for q in ev.get("quotes", []):
                            rec = verified.get(quote_key(ev.get("source", ""), q))
                            if not rec:
                                errors.append(f"{where}/{sid}: 원문 대조 기록이 없는 인용({ev.get('source')}): {q[:60]}")
                svc_core = svc and svc["role"] == "core"
                if e["status"] == "out-of-scope" and svc_core:
                    errors.append(f"{where}/{sid}: 주 검토 서비스에는 out-of-scope 를 쓸 수 없습니다")
                if e["status"] == "unverified" and svc and not svc_core:
                    errors.append(f"{where}/{sid}: 주 검토 대상이 아닌 서비스의 미확인은 out-of-scope 로 표기합니다")
                if e["status"] in JUDGED and not any((ev["type"] in SOURCED and ev.get("quotes")) or ev["type"] == "poc-measured" for ev in e["evidence"]):
                    errors.append(f"{where}/{sid}: {e['status']} 판정에 원문 인용이 확인된 근거나 실측 근거가 없습니다(없으면 unverified)")
                if e["status"] == "needs-confirmation" and not (svc and svc.get("recent_ga")):
                    errors.append(f"{where}/{sid}: '추가 확인 필요'는 GA 직후 서비스(recent_ga)의 문서 공백에만 씁니다")
                if e["status"] in HOLD and measured_basis(e):
                    errors.append(f"{where}/{sid}: 실측으로 정한 칸은 미확인이나 추가 확인 필요로 둘 수 없습니다")
                if e["status"] == "unverified" and any(ev["type"] in INTERPRETIVE for ev in e["evidence"]):
                    warnings.append(f"{where}/{sid}: 미확인 판정에 해석 근거가 있습니다")
                for fid in measured_basis(e):
                    if superseded(d, fid):
                        errors.append(f"{where}/{sid}: 실측 근거 {fid}는 나중 관측({', '.join(d.az_by_id[fid]['superseded_by'])})으로 대체됐습니다")

    # 칸별 확인 방법(문서+실측): 같은 서비스와 요건을 실제로 측정한 최종 관측만 허용합니다.
    unmeasurable = set(d.meta["measurement_policy"].get("unmeasurable_requirements", []))
    core_ids = {s_["id"] for s_ in d.azure}
    seen_v: set = set()
    for c in d.verification["cells"]:
        rid, sid = c["requirement"], c["service"]
        w = f"data/verification.yaml {rid}/{sid}"
        if (rid, sid) in seen_v:
            errors.append(f"{w}: 같은 칸이 두 번 있습니다")
        seen_v.add((rid, sid))
        if rid not in d.req_by_id or sid not in core_ids:
            errors.append(f"{w}: 알 수 없는 요건이나 비교 대상이 아닌 서비스입니다")
            continue
        e = d.effective(d.req_by_id[rid])[sid]
        if measured_basis(e):
            errors.append(f"{w}: 실측으로 판정한 칸이므로 문서+실측으로 둘 수 없습니다")
        if e["status"] in HOLD or e["status"] == "out-of-scope":
            errors.append(f"{w}: {e['status']} 칸은 실측으로 확인했다고 표시할 수 없습니다")
        if rid in unmeasurable:
            errors.append(f"{w}: {rid}는 측정으로 판정 내용을 보일 수 없는 요건(처리 위치·보장·SLA)이라 '문서'로만 둡니다")
        for fid in c["findings"]:
            f_ = d.az_by_id.get(fid)
            if not f_:
                errors.append(f"{w}: 알 수 없는 관측 {fid}")
                continue
            if superseded(d, fid):
                errors.append(f"{w}: {fid}는 나중 관측({', '.join(f_['superseded_by'])})으로 대체돼 근거로 쓸 수 없습니다")
            if sid not in f_["services"]:
                errors.append(f"{w}: {fid}는 이 서비스를 측정하지 않았습니다")
            if rid not in f_["requirements"]:
                errors.append(f"{w}: {fid}의 관련 요건에 {rid}가 없습니다(실제로 실행한 경우에만 연결합니다)")
        if not topic_for(d, rid, c["findings"]):
            errors.append(f"{w}: 연결할 확인 결과 주제(data/results.yaml)가 없습니다")
    for (rid, sid) in d.doc_notes:
        if (rid, sid) in d.verif or (rid in d.req_by_id and sid in core_ids and measured_basis(d.effective(d.req_by_id[rid])[sid])):
            errors.append(f"data/verification.yaml doc_notes {rid}/{sid}: 문서 칸에만 사유를 둡니다")
    for r in d.requirements:
        for sid in core_ids:
            mb = measured_basis(d.effective(r)[sid])
            if mb and not topic_for(d, r["id"], mb):
                errors.append(f"{r['id']}/{sid}: 실측 근거를 연결할 확인 결과 주제가 없습니다")
    dup([t["id"] for t in d.topics], "results topic")
    for t in d.topics:
        w = f"data/results.yaml {t['id']}"
        for fid in t["findings"]:
            if fid not in d.az_by_id:
                errors.append(f"{w}: 알 수 없는 관측 {fid}")
            elif superseded(d, fid):
                errors.append(f"{w}: {fid}는 대체된 관측이라 최종 결과에 쓸 수 없습니다")
        for rid in t["requirements"]:
            need_req(rid, w)
    # AWS 벡터 서비스: 공식 문서만, 모든 인용은 원문 대조 기록이 있어야 합니다(판정은 매기지 않음).
    aws_doc = d.aws_services_doc
    dup([s_["id"] for s_ in aws_doc["services"]], "aws service page")
    aws_pubs = {"aws-docs", "aws-announcement", "aws-blog"}
    for s_ in aws_doc["services"]:
        for rid in s_["requirements"]:
            need_req(rid, f"data/aws-services.yaml {s_['id']}")
        if not any(it["topic"] == "서울 리전" for it in s_["items"]):
            errors.append(f"data/aws-services.yaml {s_['id']}: 서울 리전 항목이 없습니다")
    for where, evs in ([(f"{s_['id']}/{it['topic']}", it["evidence"]) for s_ in aws_doc["services"] for it in s_["items"]]
                       + [(o["name"], o["evidence"]) for o in aws_doc["others"]]):
        for ev in evs:
            need_src(ev["source"], f"data/aws-services.yaml {where}")
            pub = d.sources.get(ev["source"], {}).get("publisher")
            if ev.get("project"):
                if pub != "upstream":
                    errors.append(f"data/aws-services.yaml {where}: project 근거 {ev['source']}는 엔진 프로젝트 문서(upstream)여야 합니다")
            elif pub not in aws_pubs:
                errors.append(f"data/aws-services.yaml {where}: AWS 근거 {ev['source']}는 AWS 공식 문서여야 합니다(publisher {pub})")
            for q in ev["quotes"]:
                if not verified.get(quote_key(ev["source"], q)):
                    errors.append(f"data/aws-services.yaml {where}: 원문 대조 기록이 없는 인용({ev['source']}): {q[:60]}")
    for it in d.adoption["product_team"]:
        for rid in it["requirements"]:
            need_req(rid, f"data/adoption-checks.yaml {it['id']}")
    # 개념도: 요건, 출처, 확인 결과 주제, 자리, 숫자의 출처, 글자가 상자 안에 들어가는지 확인합니다.
    import diagrams
    errors += diagrams.validate(d) + diagrams.fit_errors(d, sys.modules[__name__])
    for g in d.diagrams:
        for sid in g["sources"]:
            used_sources.add(sid)

    # 결정 트리
    gate_reqs = [rid for g in d.tree["entry"]["nodes"] + d.tree["gates"] for rid in g["requirements"]]
    dup(gate_reqs, "gate requirement")
    dup([g["id"] for g in d.tree["entry"]["nodes"] + d.tree["gates"]], "gate")
    for en in d.tree["entry"]["nodes"]:
        for sid in en["services"]:
            if sid not in d.services:
                errors.append(f"decision-tree {en['id']}: 알 수 없는 서비스 {sid}")
    for g in d.tree["entry"]["nodes"] + d.tree["gates"]:
        for rid in g["requirements"]:
            need_req(rid, f"decision-tree {g['id']}")
            if rid in d.req_by_id and d.req_by_id[rid]["stage"] != "gate":
                errors.append(f"decision-tree {g['id']}: {rid} 는 stage=sizing 이므로 기능 분기에 둘 수 없습니다")
    # 비교 3개 서비스 모두 미지원인 요건이 관문에 있으면 그 관문 뒤의 경로에 도달할 수 없으므로 진입 질문에 둡니다.
    for g in d.tree["gates"]:
        for rid in g["requirements"]:
            if rid in d.req_by_id and all(d.effective(d.req_by_id[rid])[sv["id"]]["status"] == "not-supported" for sv in d.azure):
                errors.append(f"decision-tree {g['id']}: {rid} 는 비교 3개 서비스 모두 미지원이라 관문이 아니라 진입 질문(entry)에 둬야 합니다")
    entry_reqs = {rid for en in d.tree["entry"]["nodes"] for rid in en["requirements"]}
    for n in d.tree["routing"]["nodes"]:
        for rid in n["requirements"]:
            if rid in entry_reqs:
                errors.append(f"routing {n['id']}: {rid} 는 진입 질문에서 이미 나뉘어 이 경로에 도달할 수 없습니다")
    for rid in d.tree["sizing"]["requirements"]:
        need_req(rid, "decision-tree sizing")
        if rid in d.req_by_id and d.req_by_id[rid]["stage"] != "sizing":
            errors.append(f"decision-tree sizing: {rid} 는 stage=gate 입니다")
    for r in d.requirements:
        if r["stage"] == "gate" and r["id"] not in gate_reqs:
            errors.append(f"{r['id']}: 기능 분기(gates) 어디에도 연결되지 않았습니다")
        if r["stage"] == "sizing" and r["id"] not in d.tree["sizing"]["requirements"]:
            errors.append(f"{r['id']}: sizing 단계에 연결되지 않았습니다")
    routing = d.tree["routing"]
    node_ids = {n["id"] for n in routing["nodes"]}
    out_ids = {o["id"] for o in routing["outcomes"]}
    dup([n["id"] for n in routing["nodes"]] + [o["id"] for o in routing["outcomes"]], "routing")
    if routing["start"] not in node_ids:
        errors.append("routing.start 가 노드에 없습니다")
    for n in routing["nodes"]:
        for rid in n["requirements"]:
            need_req(rid, f"routing {n['id']}")
        for t in (n["yes"], n["no"]):
            if t not in node_ids | out_ids:
                errors.append(f"routing {n['id']}: 대상 {t} 없음")
    reach, stack = set(), [routing["start"]]
    nodes = {n["id"]: n for n in routing["nodes"]}
    while stack:
        x = stack.pop()
        if x in reach:
            continue
        reach.add(x)
        if x in nodes:
            stack += [nodes[x]["yes"], nodes[x]["no"]]
    for x in (node_ids | out_ids) - reach:
        errors.append(f"routing: {x} 에 도달할 수 없습니다")
    for o in routing["outcomes"]:
        for sid in o["services"]:
            if sid not in d.services:
                errors.append(f"routing {o['id']}: 알 수 없는 서비스 {sid}")
        for pid in o["poc"]:
            need_poc(pid, f"routing {o['id']}")
    for sc in d.tree["scenarios"]:
        for rid in sc["requirements"]:
            need_req(rid, f"scenario {sc['id']}")
        for pid in sc["poc"]:
            need_poc(pid, f"scenario {sc['id']}")

    am_ids = {m["id"] for m in d.aws["mappings"]}
    for r in d.requirements:
        sp = r.get("same_purpose")
        if sp:
            for x in sp["mappings"]:
                if x not in am_ids:
                    errors.append(f"{r['id']} same_purpose: 알 수 없는 AWS 대응 {x}")
            for rid in sp["requirements"]:
                need_req(rid, f"{r['id']} same_purpose")
    for c in d.categories:
        if "{" in c["summary"]:
            errors.append(f"category {c['id']}: 채우지 못한 자리 표시가 summary에 남았습니다")

    for m in d.aws["mappings"]:
        w = f"aws-mapping {m['id']}"
        if d.services.get(m["aws_service"], {}).get("vendor") != "aws":
            errors.append(f"{w}: aws_service {m['aws_service']} 가 AWS 서비스 정의에 없습니다")
        for rid in m["requirements"]:
            need_req(rid, w)
        for pid in m["poc"]:
            need_poc(pid, w)
        for sid in m["sources"]:
            need_src(sid, w)

    for sid in d.poc["datasets"]:
        need_src(sid, "poc/cases.yaml datasets")
        if d.sources.get(sid, {}).get("publisher") != "dataset":
            errors.append(f"poc/cases.yaml datasets: {sid} 는 publisher=dataset 이 아닙니다")
    for c in d.poc["cases"]:
        sec = c.get("fixture_section")
        if sec:
            node = d.fixtures
            for part in sec.split("."):
                if not isinstance(node, dict) or part not in node:
                    errors.append(f"poc {c['id']}: fixture_section {sec} 가 픽스처에 없습니다")
                    break
                node = node[part]
    dup([f["id"] for f in d.az_findings], "azure finding")
    for f in d.az_findings:
        w = f"data/azure-runs.yaml {f['id']}"
        for sid in f["services"]:
            if sid not in d.meta["core_services"]:
                errors.append(f"{w}: 비교 대상이 아닌 서비스 {sid}")
        for rid in f["requirements"]:
            need_req(rid, w)
    for s in d.azure_all:
        if s["role"] == "core" and s["id"] not in d.meta["core_services"]:
            errors.append(f"services/{s['id']}: role=core 이지만 meta.core_services 에 없습니다")
    if sorted(s["id"] for s in d.azure) != sorted(d.meta["core_services"]):
        errors.append("meta.core_services 와 role=core 서비스가 다릅니다")
    errors += check_fixture_answers(d.fixtures)

    for sid in d.sources:
        if sid not in used_sources:
            warnings.append(f"사용되지 않은 출처: {sid}")
    return errors, warnings


def file_sha(p: Path) -> str:
    import hashlib
    return hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def check_fixture_answers(fx: dict) -> list[str]:
    """합성 데이터의 사전 정답을 접근 규칙과 코사인 유사도로 다시 계산해 일치 여부를 확인합니다."""
    errs: list[str] = []

    def allowed(c, tenant, groups):
        return c.get("tenant_id") == tenant and c.get("active") is True and bool(set(c.get("acl") or []) & set(groups or []))

    def cos(a, b):
        return sum(x * y for x, y in zip(a, b)) / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))

    fn = fx["filtered_neighbors"]
    q, k, rows = fn["query_vector"], fn["k"], fn["rows"]
    top = [r["chunk_id"] for r in sorted(rows, key=lambda r: -cos(q, r["vector"]))[:k]]
    if top != fn["expected_global_top_k_without_filter_for_analysis_only"]:
        errs.append(f"[fixture] 필터 없는 전체 top-k 불일치: 계산 {top}")
    for qq in fn["queries"]:
        elig = [r for r in rows if allowed(r, qq["tenant_id"], qq["groups"])]
        if len(elig) != qq["eligible_count"]:
            errs.append(f"[fixture] {qq['id']} 허용 수 불일치: 계산 {len(elig)}")
        ranked = sorted(elig, key=lambda r: -cos(q, r["vector"]))[:k]
        ids = [r["chunk_id"] for r in ranked]
        if ids != qq["expected_exact_ids"]:
            errs.append(f"[fixture] {qq['id']} 정확 검색 정답 불일치: 계산 {ids}")
        sims = [round(cos(q, r["vector"]), 6) for r in ranked]
        if any(abs(a - b) > 1e-6 for a, b in zip(sims, qq["expected_cosine"])) or len(sims) != len(qq["expected_cosine"]):
            errs.append(f"[fixture] {qq['id']} 코사인 불일치: 계산 {sims}")

    ks = fx["korean_search"]
    pr = ks["principal"]
    for cid in ks["forbidden_ids_for_principal"]:
        c = next((c for c in ks["chunks"] if c["chunk_id"] == cid), None)
        if c is None or allowed(c, pr["tenant_id"], pr["groups"]):
            errs.append(f"[fixture] 금지 ID {cid} 가 요청자에게 허용됩니다")
    for iq in ks["identifier_queries"]:
        key = iq["raw"].strip().upper()
        got = [c["chunk_id"] for c in ks["chunks"] if c["id_key"] and c["id_key"].upper() == key and allowed(c, pr["tenant_id"], pr["groups"])]
        if sorted(got) != sorted(iq["expected_ids"]):
            errs.append(f"[fixture] {iq['id']} 식별자 정답 불일치: 계산 {got}")
    for rq in ks["relevance_queries"]:
        for cid in rq["relevant_ids"]:
            c = next((c for c in ks["chunks"] if c["chunk_id"] == cid), None)
            if c is None or not allowed(c, pr["tenant_id"], pr["groups"]):
                errs.append(f"[fixture] {rq['id']} 정답 {cid} 가 요청자에게 허용되지 않습니다")

    sr = fx["sync_replay"]
    by_step = {e["step"]: e for e in sr["events"]}
    version, active = 0, {}
    for e in sr["events"]:
        src = by_step[e["replay_step"]] if e["action"] == "replay" else e
        if e["action"] == "replay" and e["version"] != src["version"]:
            errs.append(f"[fixture] sync step {e['step']} 재전송 버전이 원본과 다릅니다")
        if src["version"] > version:
            version = src["version"]
            if src["action"] == "replace":
                active = {c["chunk_id"]: list(src["acl"]) for c in src["chunks"]}
            elif src["action"] == "delete":
                active = {}
        for grp, key in (("staff", "expected_staff"), ("hr", "expected_hr")):
            got = sorted(cid for cid, acl in active.items() if grp in acl)
            if got != sorted(e[key]):
                errs.append(f"[fixture] sync step {e['step']} {key} 불일치: 계산 {got}")
    return errs


# ---------------------------------------------------------------- 렌더링 도우미
def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def rel(from_page: str, to_page: str) -> str:
    return Path(os.path.relpath(to_page, start=str(Path(from_page).parent))).as_posix()


def cell(s: str) -> str:
    return str(s).replace("|", "\\|").replace("\n", " ").replace("[", "\\[").replace("]", "\\]").strip()


def md(s: str) -> str:
    return str(s).replace("[", "\\[").replace("]", "\\]")




def anchor(i: str) -> str:
    return f'<a id="{i}"></a>'


class R:
    """페이지 경로를 알고 내부 링크를 만드는 렌더러."""

    def __init__(self, d: Data):
        self.d = d

    def cat_page(self, cid: str) -> str:
        c = self.d.cat_by_id[cid]
        return f"docs/categories/{c['order']:02d}-{c['id']}.md"

    def req(self, page: str, rid: str, title: bool = False) -> str:
        r = self.d.req_by_id[rid]
        text = f"{rid} {r['title']}" if title else rid
        return f"[{text}]({rel(page, self.cat_page(r['category']))}#{slug(rid)})"

    def src(self, page: str, sid: str) -> str:
        return f"[{sid}]({rel(page, 'docs/sources.md')}#src-{slug(sid)})"

    def svc(self, page: str, sid: str) -> str:
        s = self.d.services[sid]
        if s["vendor"] == "azure" and s["role"] == "core":
            return f"[{s['short']}]({rel(page, f'docs/services/{sid}.md')})"
        if s["vendor"] == "azure":
            return f"[{s['short']}]({rel(page, 'docs/scope.md')}#{slug(sid)})"
        return f"[{s['short']}]({rel(page, 'docs/aws-mapping.md')}#{slug(sid)})"

    def gate(self, page: str, gid: str) -> str:
        return f"[{gid}]({rel(page, 'docs/decision-tree.md')}#{slug(gid)})"

    def status(self, e: dict, short: bool = False) -> str:
        s = STATUS_ICON[e["status"]] if short else STATUS_LABEL[e["status"]]
        if e.get("implicit"):
            if e["status"] == "out-of-scope":
                return s
            return "·" if short else s + " (근거 없음)"
        marks = []
        if e.get("preview"):
            marks.append("P")
        if interpretive_only(e):
            marks.append("†")
        if measured_basis(e):
            marks.append(" 실측")
        return s + ((" " + "".join(marks)) if marks else "")

    def header(self, title: str) -> list[str]:
        return [GENERATED_NOTE, "", f"# {title}", ""]


# ---------------------------------------------------------------- 페이지 생성
def stats(d: Data) -> dict:
    eff = {r["id"]: d.effective(r) for r in d.requirements}
    counts = {s["id"]: {k: 0 for k in STATUS_ORDER} for s in d.azure}
    unverified_explicit = unverified_implicit = interp = oos = 0
    for rid, row in eff.items():
        for sid, e in row.items():
            counts[sid][e["status"]] += 1
            if e["status"] == "out-of-scope":
                oos += 1
            if e["status"] == "unverified":
                if e.get("implicit"):
                    unverified_implicit += 1
                else:
                    unverified_explicit += 1
            if interpretive_only(e):
                interp += 1
    core = [s["id"] for s in d.azure if s["role"] == "core"]
    core_unverified = sum(1 for row in eff.values() for sid in core if row[sid]["status"] == "unverified")
    core_needs = sum(1 for row in eff.values() for sid in core if row[sid]["status"] == "needs-confirmation")
    core_measured = sum(1 for row in eff.values() for sid in core if measured_basis(row[sid]))
    evidence = [ev for r in d.requirements for e in r["services"].values() for ev in e["evidence"]]
    return {
        "eff": eff,
        "counts": counts,
        "unverified_explicit": unverified_explicit,
        "unverified_implicit": unverified_implicit,
        "unverified_total": unverified_explicit + unverified_implicit,
        "core_unverified": core_unverified,
        "core_needs_confirmation": core_needs,
        "core_measured": core_measured,
        "core_cells": len(d.requirements) * len(core),
        "cells": len(d.requirements) * len(d.azure),
        "interpretive_only": interp,
        "evidence_total": len(evidence),
        "evidence_with_quote": sum(1 for ev in evidence if ev.get("quotes")),
        "evidence_sourced": sum(1 for ev in evidence if ev["type"] in SOURCED),
        "evidence_interpretive": sum(1 for ev in evidence if ev["type"] in INTERPRETIVE),
        "quotes_total": sum(len(ev.get("quotes", [])) for ev in evidence),
        "out_of_scope": oos,
        "excluded_preserved": sum(1 for r in d.requirements for sid in r["services"] if d.services[sid]["role"] != "core"),
    }


def gate_effect(d: Data, gate: dict) -> dict[str, dict[str, list[str]]]:
    out = {s["id"]: {k: [] for k in STATUS_ORDER} for s in d.azure}
    for rid in gate["requirements"]:
        for sid, e in d.effective(d.req_by_id[rid]).items():
            out[sid][e["status"]].append(rid)
    return out


def mm(s: str) -> str:
    return s.replace('"', "'")


def catalog(d: Data, st: dict) -> str:
    out = {
        "title": d.meta["title"],
        "as_of": d.meta["as_of"],
        "azure_measurement": {"findings": len(d.az_findings)},
        "categories": [{k: c[k] for k in ("id", "title", "title_en", "tags")} for c in d.categories],
        "comparison_services": [s["id"] for s in d.azure],
        "services": [{k: s.get(k) for k in ("id", "name", "vendor", "role", "role_note")} for s in d.services.values()],
        "requirements": [
            {
                "id": r["id"], "category": r["category"], "title": r["title"], "question": r["question"], "stage": r["stage"],
                "gate": d.gate_of[r["id"]]["id"] if r["stage"] == "gate" else None, "tags": r["tags"], "poc": r["poc"],
                "status": {sid: {"status": e["status"], "implicit": bool(e.get("implicit")), "preview": bool(e.get("preview")),
                                 "interpretation": interpretive_only(e),
                                 "verification": VERIFY_LABEL[verify_method(d, r["id"], sid, e)[0]] if sid in {x["id"] for x in d.azure} else None,
                                 "quotes": sum(len(ev.get("quotes", [])) for ev in e["evidence"]),
                                 "sources": sorted({ev["source"] for ev in e["evidence"] if "source" in ev})}
                           for sid, e in st["eff"][r["id"]].items()},
            }
            for r in d.requirements
        ],
    }
    return json.dumps(out, ensure_ascii=False, indent=2) + "\n"


def generate(d: Data) -> dict[str, str]:
    rr = R(d)
    st = stats(d)
    import guide  # 고객용 Markdown(README, docs/ 중 기록 폴더 밖)
    pages = guide.render(d, st, sys.modules[__name__])
    out = {p: c.rstrip() + "\n" for p, c in pages}
    out["docs/catalog.json"] = catalog(d, st)
    import diagrams  # 개념도 SVG(문서용). 사이트에는 같은 정의로 인라인 SVG를 넣습니다
    out.update(diagrams.files(d, sys.modules[__name__]))
    import sitegen  # 고객용 정적 가이드(site/index.html), 같은 원천에서 생성
    out.update(sitegen.render(d, st, sys.modules[__name__]))
    return out


def customer_files(files: dict[str, str]) -> dict[str, str]:
    return {p: c for p, c in files.items() if (p == "README.md" or p.startswith("site/") or (p.startswith("docs/") and not p.startswith(RECORDS + "/"))) and not p.endswith(".json")}


def customer_guard(files: dict[str, str]) -> list[str]:
    """고객 문서에 측정 차수와 과정, 검토 이력, 운영 기록, 내부 ID가 들어가지 않았는지 확인합니다."""
    errs = []
    for path, text in customer_files(files).items():
        if path.endswith(".html"):
            text = re.sub(r"<script\b.*?</script>", " ", text, flags=re.S)
        for pat in CUSTOMER_BANNED:
            hits = re.findall(pat, text)
            if hits:
                i = re.search(pat, text).start()
                errs.append(f"[customer] {path}: 고객 문서 금지어 '{pat}' {len(hits)}회 (예: …{text[max(0, i - 30):i + 30]}…)".replace("\n", " "))
    return errs


def site_checks(files: dict[str, str]) -> list[str]:
    import sitegen
    page = files.get(sitegen.SITE_PAGE, "")
    errs, warns = sitegen.style_check(page)
    for w in warns:
        print("경고:", w)
    return sitegen.check_html(page) + errs


# ---------------------------------------------------------------- 링크 확인
LINK_RE = re.compile(r"\]\(([^)\s]+)\)")
ID_RE = re.compile(r'id="([^"]+)"')


def check_links(files: dict[str, str]) -> list[str]:
    errs = []
    ids_cache: dict[str, set[str]] = {}

    def ids_of(path: str) -> set[str]:
        if path not in ids_cache:
            text = files.get(path)
            if text is None and (ROOT / path).is_file():
                text = (ROOT / path).read_text(encoding="utf-8")
            ids_cache[path] = set(ID_RE.findall(text or ""))
        return ids_cache[path]

    for page, text in files.items():
        if not page.endswith(".md"):
            continue
        for target in LINK_RE.findall(text):
            if re.match(r"^[a-z]+:", target):
                continue
            path, _, frag = target.partition("#")
            dest = page if not path else os.path.normpath(os.path.join(os.path.dirname(page), path)).replace("\\", "/")
            if dest not in files and not (ROOT / dest).exists():
                errs.append(f"[link] {page}: 대상 없음 {target}")
                continue
            if frag and frag not in ids_of(dest):
                errs.append(f"[link] {page}: 앵커 없음 {target}")
    return errs


# ---------------------------------------------------------------- 명령
# 이전 검토에서 고친 표현이 생성물에 다시 나타나지 않는지 확인합니다(고정 문구 역행 방지).
STALE_PHRASES: list[str] = []
def style_guard(files: dict[str, str]) -> list[str]:
    errs = []
    for path, text in files.items():
        for ph in STALE_PHRASES:
            if ph in text:
                errs.append(f"{path}: 고친 표현이 다시 나타남 '{ph}'")
    readme_req_rows = sum(1 for line in files.get("README.md", "").split("\n") if line.startswith("| ") and "docs/categories/" in line and line.count("](") >= 2 and "<br>" not in line)
    if readme_req_rows > 20:
        errs.append(f"README.md: 요건 표가 {readme_req_rows}행입니다. 전체 요건 표는 docs/matrix.md 에만 둡니다")
    return errs


def cmd_validate(d: Data) -> int:
    errors, warnings = validate(d)
    for w in warnings:
        print(f"경고: {w}")
    for e in errors:
        print(f"오류: {e}")
    if errors:
        print(f"검증 실패: 오류 {len(errors)}건")
        return 1
    print(f"검증 통과: 카테고리 {len(d.categories)}, 요건 {len(d.requirements)}, 서비스 {len(d.services)}, 출처 {len(d.sources)}, "
          f"PoC {len(d.poc['cases'])}, 경고 {len(warnings)}건, 사전 정답 검산 통과")
    return 0


def cmd_build(d: Data) -> int:
    if cmd_validate(d):
        return 1
    files = generate(d)
    errs = check_links(files) + style_guard(files) + site_checks(files) + customer_guard(files)
    if errs:
        print("\n".join(errs))
        return 1
    for p, c in files.items():
        dest = ROOT / p
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(c, encoding="utf-8", newline="\n")
    for stale in stale_files(files):
        (ROOT / stale).unlink()
        print(f"삭제: {stale}")
    print(f"생성 완료: {len(files)}개 파일, 내부 링크 확인 통과")
    return 0


def stale_files(files: dict[str, str]) -> list[str]:
    docs = ROOT / "docs"
    found = [p.relative_to(ROOT).as_posix() for p in docs.rglob("*") if p.is_file() and p.suffix in (".md", ".json", ".svg")] if docs.exists() else []
    site = ROOT / "site"
    found += [p.relative_to(ROOT).as_posix() for p in site.rglob("*") if p.is_file()] if site.exists() else []
    return sorted(set(found) - set(files))


def cmd_check(d: Data) -> int:
    if cmd_validate(d):
        return 1
    files = generate(d)
    problems = check_links(files) + style_guard(files) + site_checks(files) + customer_guard(files)
    for p, c in files.items():
        dest = ROOT / p
        if not dest.exists():
            problems.append(f"[sync] 생성물이 없습니다: {p}")
        elif dest.read_text(encoding="utf-8") != c:
            problems.append(f"[sync] data/ 와 다릅니다(재생성 필요): {p}")
    problems += [f"[sync] data/ 에서 생성되지 않는 파일: {p}" for p in stale_files(files)]
    import public_guard
    problems += public_guard.scan(ROOT)
    if problems:
        print("\n".join(problems))
        print("확인 실패: python scripts/build.py build 를 실행하고 결과를 커밋하십시오.")
        return 1
    print(f"확인 통과: 생성물 {len(files)}개가 data/ 와 일치하고 내부 링크가 모두 유효합니다")
    return 0


SELECT_RESULT = {"eliminated": "탈락", "hold": "보류", "conditional": "조건부", "pass": "통과"}


def select_rows(d: Data, ids: list[str]) -> tuple[list[dict], list[dict], str]:
    """필수 요건으로 서비스별 결과를 계산합니다. site/index.html 선택표의 스크립트도 같은 규칙을 씁니다.
    미지원이 하나라도 있으면 탈락, 아니면 미확인·추가 확인 필요가 있으면 보류, 아니면 부분 지원·대체 구성이 있으면 조건부, 모두 지원이면 통과입니다."""
    entry = [n for n in d.tree["entry"]["nodes"] if set(n["requirements"]) & set(ids)]
    result = []
    for s in d.azure:
        row = {"service": s["id"], "name": s["name"], "eliminated_by": [], "unverified": [], "needs_confirmation": [], "extra_setup": [], "partial": [], "preview": []}
        for rid in ids:
            e = d.effective(d.req_by_id[rid])[s["id"]]
            if d.req_by_id[rid]["stage"] == "sizing":
                row.setdefault("sizing", []).append(f"{rid}={e['status']}")
                continue
            key = {"not-supported": "eliminated_by", "unverified": "unverified", "needs-confirmation": "needs_confirmation", "workaround": "extra_setup", "partial": "partial"}.get(e["status"])
            if key:
                row[key].append(rid)
            if e.get("preview"):
                row["preview"].append(rid)
        row["result_key"] = ("eliminated" if row["eliminated_by"] else "hold" if (row["unverified"] or row["needs_confirmation"])
                             else "conditional" if (row["extra_setup"] or row["partial"]) else "pass")
        row["result"] = SELECT_RESULT[row["result_key"]]
        result.append(row)
    full = [r["name"] for r in result if r["result_key"] == "pass"]
    cond = [r["name"] for r in result if r["result_key"] == "conditional"]
    summary = ("범위 밖: 1단계 범위 확인의 " + ", ".join(n["id"] for n in entry) + "에 해당해 이 가이드의 비교 범위 밖 경로입니다." if entry else
               "규모·비용 비교 대상: " + ", ".join(full) + (f" (조건을 받아들이면 추가: {', '.join(cond)})" if cond else "") + "." if full else
               f"모든 필수 기능을 그대로 충족한 후보가 없습니다. 조건을 받아들이면 남는 후보: {', '.join(cond)}." if cond else
               "선택 보류: 통과하거나 조건부로 남는 후보가 없습니다. 요건을 조정하거나 보류 항목을 먼저 확인합니다.")
    return entry, result, summary


def cmd_select(d: Data, ids: list[str], as_json: bool) -> int:
    unknown = [i for i in ids if i not in d.req_by_id]
    if unknown:
        print("알 수 없는 요건: " + ", ".join(unknown))
        return 2
    entry, result, summary = select_rows(d, ids)
    if as_json:
        print(json.dumps({"entry": [n["id"] for n in entry], "services": result, "summary": summary}, ensure_ascii=False, indent=2))
        return 0
    sizing = [i for i in ids if d.req_by_id[i]["stage"] == "sizing"]
    if sizing:
        print("주의: 규모·비용 요건(" + ", ".join(sizing) + ")은 필수 기능을 통과한 후보에만 적용하십시오.")
    for n in entry:
        print(f"범위 확인 {n['id']}: {n['outcome']}")
    for row in result:
        parts = [f"{row['name']}: {row['result']}"]
        for k, lab in (("eliminated_by", "미지원"), ("unverified", "미확인"), ("needs_confirmation", "추가 확인 필요"), ("extra_setup", "대체 구성"), ("partial", "부분 지원"), ("preview", "Preview"), ("sizing", "규모·비용")):
            if row.get(k):
                parts.append(f"{lab} {', '.join(row[k])}")
        print(" | ".join(parts))
    print(summary)
    return 0


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("validate")
    sub.add_parser("build")
    sub.add_parser("check")
    sp = sub.add_parser("select")
    sp.add_argument("ids", nargs="+")
    sp.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    d = Data()
    if a.cmd == "validate":
        return cmd_validate(d)
    if a.cmd == "build":
        return cmd_build(d)
    if a.cmd == "check":
        return cmd_check(d)
    return cmd_select(d, a.ids, a.json)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
