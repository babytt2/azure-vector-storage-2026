"""요건 YAML을 일정한 형식으로 다시 씁니다(데이터 손실 없음 확인용 왕복 포함)."""
from __future__ import annotations

import json


def q(s: str) -> str:
    return json.dumps(s, ensure_ascii=False)


def flow_list(xs) -> str:
    return "[" + ", ".join(q(x) if not _plain(x) else x for x in xs) + "]"


def _plain(x: str) -> bool:
    import re
    return bool(re.fullmatch(r"[A-Za-z0-9가-힣_.\-]+", x)) and not re.fullmatch(r"[0-9.]+|true|false|null|yes|no|on|off", x, re.I)


def dump_requirements(doc: dict) -> str:
    L = [f"category: {doc['category']}", "requirements:"]
    for r in doc["requirements"]:
        L.append(f"  - id: {r['id']}")
        for k in ("title", "question"):
            L.append(f"    {k}: {q(r[k])}")
        L.append(f"    stage: {r['stage']}")
        L.append(f"    tags: {flow_list(r['tags'])}")
        L.append(f"    poc: {flow_list(r['poc'])}")
        if r.get("note"):
            L.append(f"    note: {q(r['note'])}")
        L.append("    services:")
        for sid, e in r["services"].items():
            L.append(f"      {sid}:")
            L.append(f"        status: {e['status']}")
            if e.get("preview"):
                L.append("        preview: true")
            L.append(f"        how: {q(e['how'])}")
            if e.get("constraints"):
                L.append("        constraints:")
                L += [f"          - {q(c)}" for c in e["constraints"]]
            if not e.get("evidence"):
                L.append("        evidence: []")
                continue
            L.append("        evidence:")
            for ev in e["evidence"]:
                first = True
                for k in ("source", "type", "claim"):
                    if k in ev:
                        L.append(f"          {'- ' if first else '  '}{k}: {ev[k] if k != 'claim' else q(ev[k])}")
                        first = False
                if ev.get("quotes"):
                    L.append("            quotes:")
                    L += [f"              - {q(x)}" for x in ev["quotes"]]
    return "\n".join(L) + "\n"
