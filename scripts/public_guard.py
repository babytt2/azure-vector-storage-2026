"""공개본 금지어 검사. `python scripts/build.py check`가 호출합니다.

이 공개본은 Azure 서비스 비교만 담습니다. 다른 클라우드 서비스 내용, 측정 운영 기록, 내부 ID, 식별 정보가
다시 들어오지 않도록 저장소 전체(생성물, 데이터, 스크립트, 스키마, 워크플로)를 검사합니다.
이 파일은 금지어 목록 자체이므로 검사에서 제외합니다.
"""
from __future__ import annotations

import re
from pathlib import Path

# 고객 문서(README, docs/, site/)에 나오면 안 되는 표현: 측정 차수와 과정, 검토 이력, 운영 기록, 내부 ID
CUSTOMER_BANNED = [r"[1-5]차(?!원)", "재측정", "첫 측정", "환각", "사실 대조", "기각", "경량 모델", r"(?<![가-힣])별 수", "승인 범위", "로컬 기준선",
                   r"\bAZ-\d", r"\bOI-\d", r"\bOBS-\d", "이 저장소", "이 프로젝트", "AZ-RUN"]

# 저장소 전체에 나오면 안 되는 표현
TREE_BANNED = {
    "다른 클라우드": [r"\bAWS\b", r"(?i)\baws\b", r"Amazon", r"Aurora", r"OpenSearch", r"Elastic", r"S3 Vectors", r"Bedrock", r"Kendra",
                  r"MemoryDB", r"ElastiCache", r"Neptune", r"\bRDS\b", r"\bAM-\d"],
    "내부 정보": [r"승인", r"비용 추정", r"청구", r"회차", r"(?<![0-9.])[1-9]차(?!원|원|이)", r"재측정", r"환각", r"경량 모델", r"교차 검토",
              r"리소스 그룹", r"구독", r"(?i)cleanup", r"이 프로젝트", r"로컬 기준선", r"\bAZ-\d", r"\bOI-\d", r"AZ-RUN"],
    "식별 정보": [r"(?i)\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b",
              r"\b(?!127\.0\.0\.1\b)(?!0\.0\.0\.0\b)(?:\d{1,3}\.){3}\d{1,3}\b",
              r"[A-Za-z0-9._%+-]+@(?!users\.noreply\.github\.com)[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
              r"(?i)[a-z0-9-]+\.(?:search\.windows\.net|postgres\.database\.azure\.com|horizondb\.azure\.com|openai\.azure\.com|cognitiveservices\.azure\.com|blob\.core\.windows\.net)",
              r"/subscriptions/", r"(?i)\b[A-Z]:\\Users\\[^\\\s]+", r"/home/[a-z][\w.-]*/", r"(?i)(?:AccountKey|api[-_]?key|secret|password)\s*[=:]\s*\S{8,}", r"\bBearer\s+[A-Za-z0-9._-]{20,}"],
}

# 판정 근거인 공식 문서 인용처럼 정당한 예외. (파일, 정확한 부분 문자열, 사유)
# 파일을 "*"로 두면 모든 파일에 적용합니다(같은 인용이 데이터, 대조 기록, 생성 문서에 함께 나오기 때문입니다).
ALLOW = [
    ("*", "does not support custom analyzers like Elasticsearch", "KO-02 판정 근거인 Microsoft 문서 인용"),
    ("*", "Physical cleanup and retrieval", "SYNC 판정 근거인 Microsoft 문서 인용(삭제 문서의 물리 정리)"),
    ("*", "737FC9B5-BC66-4953-B7DB-B79A72A592A5", "Microsoft 문서 표의 한국어 단어 분리기 CLSID(공개 값)"),
    ("*", "사전 승인 기한", "합성 사규 문서의 업무 문장"),
    ("*", "승인은 서면으로", "합성 사규 문서의 업무 문장"),
    ("*", "신청과 승인은", "합성 사규 문서의 업무 문장"),
    ("*", "연결 승인", "공유 사설 링크의 연결 승인(Azure 기능)"),
    ("*", "고객 구독", "고객의 Azure 구독(제품 개념)"),
]

SKIP_DIRS = {".git", ".cache", "__pycache__", ".venv", "node_modules"}
TEXT_SUFFIX = {".md", ".py", ".yaml", ".yml", ".json", ".html", ".svg", ".txt", ".css", ".js", ".gitignore", ".gitattributes", ""}
GUARD_MARK = "guard-list"


def _files(root: Path):
    for p in sorted(root.rglob("*")):
        if p.is_file() and not (set(p.relative_to(root).parts) & SKIP_DIRS) and p.suffix in TEXT_SUFFIX and p.name != Path(__file__).name:
            yield p


def scan(root: Path) -> list[str]:
    errs = []
    for p in _files(root):
        rel = p.relative_to(root).as_posix()
        try:
            lines = p.read_text(encoding="utf-8").split("\n")
        except UnicodeDecodeError:
            continue
        allow = [a[1] for a in ALLOW if a[0] in (rel, "*")]
        for n, line in enumerate(lines, 1):
            if GUARD_MARK in line:
                continue
            text = line
            for a in allow:
                text = text.replace(a, " ")
            for kind, pats in TREE_BANNED.items():
                for pat in pats:
                    m = re.search(pat, text)
                    if m:
                        i = m.start()
                        errs.append(f"[public] {rel}:{n}: {kind} '{m.group(0)}' (…{text[max(0, i - 25):i + 25]}…)")
    return errs


if __name__ == "__main__":
    import sys
    found = scan(Path(__file__).resolve().parent.parent)
    print("\n".join(found) or "공개본 금지어 검사 통과")
    sys.exit(1 if found else 0)
