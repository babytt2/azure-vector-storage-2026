#!/usr/bin/env python3
"""원문 인용 수집·대조 도구.

  python scripts/quotes.py fetch [SOURCE_ID ...]   # 출처 원문을 받아 .cache/sources/<ID>.txt 로 저장(텍스트화)
  python scripts/quotes.py fetch-url URL --as KEY   # 아직 sources.yaml 에 없는 페이지를 임시 키로 저장
  python scripts/quotes.py check KEY "quote"         # 저장된 원문에 인용문이 그대로 있는지 확인
  python scripts/quotes.py verify                    # data/ 의 모든 인용을 원문과 대조해 data/quote-verification.json 기록
  python scripts/quotes.py worklist OUT.json         # 인용 수집 작업 목록 출력

대조는 공백·따옴표·대시·표 구분자만 정규화한 뒤 부분 문자열 일치로 판정합니다(의역·요약 불가).
.cache/ 는 원문 사본이므로 커밋하지 않습니다.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import html
import json
import re
import sys
import time
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / ".cache" / "sources"
VERIFY_FILE = ROOT / "data" / "quote-verification.json"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"
BLOCK = {"p", "div", "li", "ul", "ol", "h1", "h2", "h3", "h4", "h5", "h6", "pre", "br", "section", "article", "table", "blockquote", "dt", "dd", "summary", "details", "header", "footer"}
SKIP = {"script", "style", "noscript", "svg", "template"}
SOURCE_TYPES = {"official-doc", "public-measurement", "vendor-claim", "community-unofficial", "poc-measured"}


class _Text(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.out: list[str] = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in SKIP:
            self.skip += 1
        elif tag in BLOCK or tag == "tr":
            self.out.append("\n")

    def handle_endtag(self, tag):
        if tag in SKIP:
            self.skip = max(0, self.skip - 1)
        elif tag in ("td", "th"):
            self.out.append(" | ")
        elif tag in BLOCK or tag == "tr":
            self.out.append("\n")

    def handle_data(self, data):
        if not self.skip:
            self.out.append(data)


def html_to_text(raw: str) -> str:
    p = _Text()
    p.feed(raw)
    text = "".join(p.out)
    lines = [re.sub(r"[ \t\u00a0]+", " ", ln).strip() for ln in text.split("\n")]
    out, blank = [], False
    for ln in lines:
        if ln:
            out.append(ln)
            blank = False
        elif not blank:
            out.append("")
            blank = True
    return "\n".join(out)


TRANS = str.maketrans({"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"', "\u2013": "-", "\u2014": "-", "\u2011": "-",
                       "\u00a0": " ", "\u200b": "", "\u2009": " ", "\u202f": " ", "|": " ", "`": "", "*": ""})


def norm(s: str) -> str:
    s = html.unescape(s).translate(TRANS)
    return re.sub(r"\s+", " ", s).strip()


DATE_RES = [r'<meta name="ms\.date" content="([^"]+)"', r'"datePublished"\s*:\s*"([^"]+)"', r'<meta property="article:modified_time" content="([^"]+)"']


def page_date(raw: str) -> str | None:
    for rx in DATE_RES:
        m = re.search(rx, raw)
        if m:
            v = m.group(1)
            m2 = re.match(r"(\d{4})-(\d{2})-(\d{2})", v) or re.match(r"(\d{2})/(\d{2})/(\d{4})", v)
            if m2 and "/" in v:
                return f"{m2.group(3)}-{m2.group(1)}-{m2.group(2)}"
            if m2:
                return m2.group(0)
    return None


LAST_DATE: dict[str, str | None] = {}


def fetch(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                body = r.read().decode(r.headers.get_content_charset() or "utf-8", errors="replace")
                ctype = r.headers.get("Content-Type", "")
            LAST_DATE[url] = page_date(body)
            if "html" in ctype or body.lstrip()[:15].lower().startswith(("<!doctype", "<html")):
                return html_to_text(body)
            return body
        except Exception as e:  # noqa: BLE001
            err = e
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"{url}: {err}")


def sources() -> dict:
    return {s["id"]: s for s in yaml.safe_load((ROOT / "data" / "sources.yaml").read_text(encoding="utf-8"))["sources"]}


def urls_of(s: dict) -> list[str]:
    return s.get("fetch_urls") or [s["url"]]


def save(key: str, parts: list[tuple[str, str]]) -> Path:
    CACHE.mkdir(parents=True, exist_ok=True)
    p = CACHE / f"{key}.txt"
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    body = [f"### FETCHED {stamp}"]
    for url, text in parts:
        body += [f"### URL {url}", f"### PAGE-DATE {LAST_DATE.get(url) or 'unknown'}", text]
    p.write_text("\n".join(body) + "\n", encoding="utf-8")
    return p


def cached(key: str) -> list[tuple[str, str]]:
    p = CACHE / f"{key}.txt"
    if not p.exists():
        return []
    segs, url, buf = [], None, []
    for ln in p.read_text(encoding="utf-8").split("\n"):
        if ln.startswith("### URL "):
            if url:
                segs.append((url, "\n".join(buf)))
            url, buf = ln[8:], []
        elif not ln.startswith(("### FETCHED", "### PAGE-DATE")):
            buf.append(ln)
    if url:
        segs.append((url, "\n".join(buf)))
    return segs


def fetched_at(key: str) -> str | None:
    p = CACHE / f"{key}.txt"
    if p.exists():
        first = p.read_text(encoding="utf-8").split("\n", 1)[0]
        return first.replace("### FETCHED ", "")
    return None


def find(key: str, quote: str) -> str | None:
    q = norm(quote)
    for url, text in cached(key):
        if q and q in norm(text):
            return url
    return None


def cmd_fetch(ids: list[str]) -> int:
    src = sources()
    bad = 0
    for sid in ids or list(src):
        parts = []
        for u in urls_of(src[sid]):
            try:
                parts.append((u, fetch(u)))
            except Exception as e:  # noqa: BLE001
                print(f"실패 {sid}: {e}")
                bad += 1
        if parts:
            p = save(sid, parts)
            print(f"{sid}: {sum(len(t) for _, t in parts):>8} chars -> {p.relative_to(ROOT)}")
    return 1 if bad else 0


def evidence_items(sources_only: bool = True):
    for f in sorted((ROOT / "data" / "requirements").glob("*.yaml")):
        doc = yaml.safe_load(f.read_text(encoding="utf-8"))
        for r in doc["requirements"]:
            for sid, e in r["services"].items():
                for i, ev in enumerate(e.get("evidence", [])):
                    if sources_only and "source" not in ev:
                        continue
                    yield f, r, sid, e, i, ev


def quote_key(source: str, quote: str) -> str:
    return hashlib.sha256(f"{source}\n{norm(quote)}".encode("utf-8")).hexdigest()[:16]


def all_quotes():
    """data/ 전체에서 (위치, source, quote) 를 모읍니다."""
    for f, r, sid, e, i, ev in evidence_items():
        for q in ev.get("quotes", []):
            yield f"{r['id']}/{sid}/{i}", ev["source"], q
    for f in sorted((ROOT / "data" / "requirements").glob("*.yaml")):
        for r in yaml.safe_load(f.read_text(encoding="utf-8"))["requirements"]:
            for i, ev in enumerate(r.get("note_evidence", [])):
                for q in ev.get("quotes", []):
                    yield f"{r['id']}/note/{i}", ev["source"], q
    aws = ROOT / "data" / "aws-services.yaml"
    if aws.exists():
        doc = yaml.safe_load(aws.read_text(encoding="utf-8"))
        for s in doc["services"]:
            for it in s["items"]:
                for ev in it["evidence"]:
                    for q in ev["quotes"]:
                        yield f"aws-services/{s['id']}/{it['topic']}", ev["source"], q
        for o in doc["others"]:
            for ev in o["evidence"]:
                for q in ev["quotes"]:
                    yield f"aws-services/{o['name']}", ev["source"], q


def cmd_verify() -> int:
    src = sources()
    records, missing = {}, []
    for where, sid, q in all_quotes():
        if sid not in src:
            missing.append(f"{where}: 알 수 없는 출처 {sid}")
            continue
        url = find(sid, q)
        if not cached(sid):
            missing.append(f"{where}: {sid} 원문 캐시 없음(fetch 필요)")
            continue
        if not url:
            missing.append(f"{where}: {sid} 원문에서 찾지 못함: {q[:80]}")
            continue
        records[quote_key(sid, q)] = {"source": sid, "url": url, "checked_at": fetched_at(sid), "quote": norm(q)}
    for m in missing:
        print(m)
    data = {"method": "원문 페이지를 받아 텍스트화한 뒤 공백·따옴표·대시·표 구분자만 정규화하고 부분 문자열 일치로 확인",
            "records": dict(sorted(records.items()))}
    VERIFY_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"확인 {len(records)}건, 실패 {len(missing)}건 -> {VERIFY_FILE.relative_to(ROOT)}")
    return 1 if missing else 0


def main(a: list[str]) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if not a:
        print(__doc__)
        return 2
    c = a[0]
    if c == "fetch":
        return cmd_fetch(a[1:])
    if c == "fetch-url":
        key = a[a.index("--as") + 1]
        if key in sources():
            print(f"{key} 는 sources.yaml 에 이미 있는 ID 입니다. 새 키를 쓰십시오.")
            return 2
        p = save(key, [(a[1], fetch(a[1]))])
        print(f"{key}: {p.stat().st_size} bytes, page-date {LAST_DATE.get(a[1])} -> {p.relative_to(ROOT)}")
        return 0
    if c == "check":
        url = find(a[1], a[2])
        print(f"FOUND {url}" if url else ("NO CACHE" if not cached(a[1]) else "NOT FOUND"))
        return 0 if url else 1
    if c == "verify":
        return cmd_verify()
    if c == "worklist":
        items = []
        for f, r, sid, e, i, ev in evidence_items(False):
            items.append({"key": f"{r['id']}/{sid}/{i}", "requirement": r["id"], "title": r["title"], "service": sid,
                          "status": e["status"], "how": e["how"], "source": ev.get("source"), "type": ev["type"], "claim": ev["claim"],
                          "quotes": ev.get("quotes", [])})
        Path(a[1]).write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"{len(items)} items")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
