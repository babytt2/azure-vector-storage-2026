<!-- 이 파일은 scripts/build.py 가 data/ 에서 생성합니다. 직접 수정하지 말고 data/ 를 고친 뒤 다시 생성하십시오. -->

# 비정형 문서 RAG용 Azure 벡터 저장소 선택 가이드

신규 비정형 문서 RAG에서 벡터 저장소를 고르는 가이드입니다. 비교 대상은 Azure AI Search, Azure Database for PostgreSQL Flexible Server(PG Flexible), Azure HorizonDB입니다. 이 가이드로 정할 수 있는 것은 세 가지입니다. 고객에게 꼭 필요한 기능으로 어떤 서비스가 남는지, 남은 서비스가 어떤 조건을 지켜야 하는지, 그리고 고객 데이터로 무엇을 먼저 시험할지입니다. 판정은 공식 문서를 기준으로 하고, 문서에 설명이 없거나 문서끼리 다른 칸은 Korea Central에서 합성 데이터로 측정해 정했습니다. 칸마다 확인 방법을 표시했습니다.

[사이트로 보기](https://babytt2.github.io/azure-vector-storage-2026/)

## 결정 순서

```mermaid
flowchart LR
    A["1단계<br/>범위 확인"] --> B["2단계<br/>필수 기능"] --> C["남은 후보"] --> D["3단계<br/>규모·비용"] --> E["고객 데이터<br/>PoC"]
```

1. **범위 확인** — 기존 SQL Server, MongoDB 호환 DB, Cosmos DB, AWS API를 그대로 유지해야 하면 비교 범위 밖 경로로 나눕니다([1단계](docs/decision-tree.md#step1)).
2. **필수 기능** — 관문 11개에서 꼭 필요한 요건만 고릅니다. ❌ 미지원이면 탈락, ❓ 미확인과 ⏳ 추가 확인 필요는 보류, ◐ 부분 지원과 🔧 대체 구성은 조건을 받아들일 때만 남습니다([2단계](docs/decision-tree.md#step2)).
3. **규모·비용** — 필수 기능을 통과한 후보끼리만 비교합니다([3단계](docs/decision-tree.md#sizing)).
4. **고객 데이터 PoC** — 남은 후보를 고객 문서와 질의로 시험합니다([도입 전 확인할 항목](docs/before-adoption.md)).

## 이런 상황이라면

| 고객 상황 | 먼저 검토할 구성 | 예시 경로 |
|---|---|---|
| 사내 규정에서 띄어쓰기나 조사가 다른 표현과 비슷한 표현을 모두 찾아야 합니다. | AI Search에서 한국어 분석기 두 종류를 비교한 뒤 키워드 검색과 벡터 검색을 결합합니다. | [결정 트리에서 보기](docs/decision-tree.md#sc-1) |
| 매뉴얼에서 품번 'AB-123/4'나 '제12조'를 정확하게 찾아야 합니다. | 검색 엔진이나 DB에 식별자 전용 필드를 두고 값이 정확히 같은지 비교합니다. 형태소 검색과 벡터 검색은 설명문에만 적용합니다. | [결정 트리에서 보기](docs/decision-tree.md#sc-2) |
| 주문과 계약의 버전을 청크와 함께 커밋하고, 조인과 RLS를 적용해야 합니다. | PostgreSQL Flexible에 원문 참조, 권한, 임베딩을 함께 보관합니다. 정확 검색 결과를 기준으로 pgvector 인덱스를 비교합니다. | [결정 트리에서 보기](docs/decision-tree.md#sc-3) |
| PostgreSQL에서 BM25와 벡터 검색을 결합하거나, 벡터 탐색 중에 같은 테이블의 부서·기간 조건을 적용해야 합니다. | HorizonDB의 pg_textsearch와 DiskANN, 공유 스토리지 읽기 노드부터 검토합니다. | [결정 트리에서 보기](docs/decision-tree.md#sc-4) |
| 업무 DB의 최신 권한과 전문 검색을 모두 요구합니다. | DB를 원장으로, AI Search를 검색용 사본으로 둡니다. 검색 후보 ID를 원장에서 다시 인가한 뒤 본문과 인용을 반환합니다. | [결정 트리에서 보기](docs/decision-tree.md#sc-5) |
| 파일을 오래 보관하지만 조회는 드뭅니다. | 원본은 Blob이나 ADLS에 두고 검색 인덱스를 별도로 만듭니다. 작고 간헐적으로 쓰는 인덱스는 AI Search Serverless를, 큰 인덱스는 Dedicated 압축이나 PostgreSQL DiskANN을 비교합니다. | [결정 트리에서 보기](docs/decision-tree.md#sc-6) |

## 선택을 가르는 확인 결과

같은 합성 데이터로 세 서비스를 측정한 결과입니다. 주제를 누르면 결론, 조건, 고객 환경에서 확인할 점을 볼 수 있습니다. '정답 1위'는 질의마다 미리 정해 둔 정답 청크가 검색 결과 첫 번째로 나왔다는 뜻이며, 질의와 정답은 [질의와 정답, 순위를 매긴 방법](docs/results.md#ranking-method)에 있습니다.

| 주제 | AI Search | PG Flexible | HorizonDB |
|---|---|---|---|
| [한국어 키워드 검색](docs/results.md#r-korean) | 한국어 분석기에서 단어 하나만 맞아도 찾는 설정(searchMode any)으로 정답 1위. 모든 단어 일치(searchMode all)나 기본 분석기로는 0건. 벡터 검색은 질의 6개 모두 정답 1위 | 키워드 검색용 한국어 분석 설정이 없음. 공백 기준 키워드 검색은 0건, pg_trgm 글자 유사도는 정답 1위. 벡터 검색은 질의 6개 모두 정답 1위 | 키워드 검색용 한국어 분석 설정이 없음. 공백 기준 BM25는 0건, BM25에 korean 언어를 지정하면 오류. 벡터 검색은 질의 6개 모두 정답 1위 |
| [같은 주제에서 의도가 다른 문서와 재정렬](docs/results.md#r-rerank) | 키워드·하이브리드는 질의 6개 중 5개 정답 1위(1개는 의도가 다른 문서에 밀려 2위). semantic ranker를 더하면 질의 6개 모두 정답 1위 | pg_trgm과 벡터를 합친 하이브리드는 질의 6개 모두 정답 1위. 재정렬은 시험하지 않음 | BM25 단독은 질의 6개 중 4개, BM25와 벡터 하이브리드는 5개가 정답 1위. 재정렬은 시험하지 않음 |
| [사내 동의어](docs/results.md#r-synonym) | 동의어 맵 연결 뒤 검색됨. 인덱스 재생성 불필요 | DB 안에 사용자 동의어 사전 파일을 둘 수 없음. dict_xsyn 확장은 내장 예제 규칙만 사용 가능 | DB 안에 사용자 동의어 사전 파일을 둘 수 없음. dict_xsyn 확장은 허용되지 않음 |
| [품번과 조항 번호](docs/results.md#r-identifier) | 정규화 필터 필드(normalizer)의 정확 일치로 5개 모두 정답. 앞뒤 공백은 앱이 제거 | 정규화한 열의 정확 일치(=)로 5개 모두 정답. 앞부분 일치(LIKE)는 다른 품번이 섞임 | 정규화한 열의 정확 일치(=)로 5개 모두 정답. 앞부분 일치(LIKE)는 다른 품번이 섞임 |
| [권한 필터와 결과 수](docs/results.md#r-filter) | 검색 전 필터(preFilter)는 조건에 맞는 문서가 0.1%여도 10건 모두 정답. 검색 뒤 필터(postFilter)는 평균 0.2건 | 반복 탐색(iterative scan)을 끄면 조건 1%에서 평균 0.5건 미만, 켜면 10건 | 반복 탐색은 PG Flexible과 같음. DiskANN 필터 설정 기본값에서 정확 검색과 겹친 비율 0.72 |
| [DB 안의 행 수준 보안(RLS)](docs/results.md#r-rls) | 측정 대상 아님. 문서상 DB의 행 수준 보안(RLS) 기능 없음 | 앱 계정에서 권한 조건 5개 모두 정답. 테이블 소유자는 FORCE 설정 전까지 RLS가 적용되지 않음 | 앱 계정에서 권한 조건 5개 모두 정답. 테이블 소유자는 FORCE 설정 전까지 RLS가 적용되지 않음 |
| [차원과 압축](docs/results.md#r-dimension) | 3,072차원을 원래 정밀도(float32)로 인덱싱. 원본을 보관하는 기본 설정에서 압축은 벡터 인덱스만 줄임 | 3,072차원은 halfvec이나 PQ 압축으로만 인덱싱. PQ는 정확 검색과 겹친 비율 0.27 | 3,072차원은 halfvec이나 SQ 압축으로만 인덱싱. SQ 4비트는 정확 검색과 겹친 비율 1.0 |
| [동기화와 반영 시점](docs/results.md#r-sync) | 문서를 보낸 뒤 검색 반영까지 중앙값 0.85~0.87초. 늦게 온 구버전을 거르는 버전 비교는 앱이 맡음 | 트랜잭션으로 즉시 반영. 읽기 복제본도 30회 모두 새 값 | 쓰기 노드는 즉시 반영. 읽기 노드는 중앙값 0.14초 뒤 반영 |
| [표와 장문 수집](docs/results.md#r-layout) | 레이아웃 구역 단위 청크는 표와 머리글 유지. 400자로 다시 나누면 첫 청크에만 머리글 | DB에 레이아웃 추출 기능 없음. 앱이 레이아웃 모델로 추출해 적재 | DB에 레이아웃 추출 기능 없음. 앱이 레이아웃 모델로 추출해 적재 |
| [DB 안의 청킹 함수](docs/results.md#r-chunk-function) | 측정 대상 아님. 청킹은 Text Split 스킬로 함 | 문서에 없는 azure_ai.chunk 함수가 동작. 크기 단위는 단어 수에 가까움 | 문서에 없는 azure_ai.chunk 함수가 동작. 파이프라인용 ai.chunk_step은 정의만 반환 |
| [구절과 오타 검색](docs/results.md#r-phrase) | 측정 대상 아님 | 구절 검색은 단어 순서를 지켜 동작. 한 글자 오타는 pg_trgm 글자 유사도로 찾음 | 구절 검색과 pg_trgm은 PG Flexible과 같음. BM25(pg_textsearch)는 구절과 오타를 처리하지 않음 |
| [운영(업그레이드, 정지·시작, Serverless 유휴)](docs/results.md#r-operations) | Serverless에서 요청 없이 12분이 지난 뒤 첫 질의 237~250ms. 네트워크 규칙에 VNet 항목 없음 | 측정하지 않음 | 메이저 버전(17→18) 변경 요청 거부. ARM 작업으로 풀 정지와 시작 가능 |
| [임베딩 배포와 구축 설정](docs/results.md#r-setup) | Korea Central의 Standard 임베딩 배포를 만들어 호출 성공 | 업스트림 PostgreSQL과 같은 SQL 검사 20개 결과 동일. BM25 확장(pg_textsearch)은 사용 불가 | 업스트림 PostgreSQL과 같은 SQL 검사 20개 결과 동일. 파라미터 그룹을 연결해야 확장 사용 가능 |

## 문서 순서

1. [결정 트리](docs/decision-tree.md) — 범위 확인, 필수 기능 관문, 규모·비용, 상황별 예시 경로
2. [확인 결과](docs/results.md) — 측정한 주제별 최종 결과
3. 요건 상세 — [한국어 검색](docs/categories/01-korean-search.md), [식별자·정확 일치](docs/categories/02-identifier-exact-match.md), [권한·보안](docs/categories/03-access-control-security.md), [반영 지연·트랜잭션·동기화](docs/categories/04-freshness-sync.md), [키워드·하이브리드·재정렬](docs/categories/05-hybrid-ranking.md), [벡터 알고리즘·필터](docs/categories/06-vector-algorithms-filters.md), [차원·임베딩](docs/categories/07-dimensions-embeddings.md), [청킹·수집](docs/categories/08-chunking.md), [데이터 처리 리전](docs/categories/09-data-residency-region.md), [규모·용량](docs/categories/10-scale-capacity.md), [운영·DR](docs/categories/11-operations-dr.md), [기존 DB 활용 예외](docs/categories/12-existing-db-path.md), [AWS에서 이전](docs/categories/13-aws-migration.md)
4. [AWS 벡터 서비스](docs/aws-services.md) — AWS 서비스별 기능과 서울 리전 제공 여부
5. [AWS에서 옮길 때](docs/aws-mapping.md)
6. [도입 전 확인할 항목](docs/before-adoption.md) — 고객 데이터 PoC와 제품팀 확인
7. [읽는 법](docs/reading.md)과 [근거 출처](docs/sources.md)

요건 53개의 판정을 한 표로 보려면 [요건 × 서비스 표](docs/matrix.md)를, 서비스별로 보려면 [AI Search](docs/services/ai-search.md), [PG Flexible](docs/services/postgresql-flexible.md), [HorizonDB](docs/services/horizondb.md) 페이지를 봅니다. 비교 범위와 별도 역할은 [비교 범위](docs/scope.md)에 있습니다. 같은 내용을 표와 그림으로 보는 사이트는 [https://babytt2.github.io/azure-vector-storage-2026/](https://babytt2.github.io/azure-vector-storage-2026/)입니다.

## 공개 전제

- 판정은 공식 문서를 기준으로 하고, 문서에 설명이 없거나 문서끼리 다른 칸은 측정으로 정했습니다. 고객 데이터의 검색 품질, 성능, 가격을 보증하지 않습니다.
- 측정은 2026-12-18~2026-12-20에 Korea Central에서 합성 데이터로 했습니다. 공통 조건은 [읽는 법](docs/reading.md#premises)에 있습니다.
- 외부 평가 데이터셋의 원본은 포함하지 않으며 재배포하지 않습니다.

측정 원본과 작성·검증 기록은 이 공개본에 넣지 않았습니다.

---

**다음 단계** → [결정 트리](docs/decision-tree.md)

문서 근거 기준일 2026-12-17 · Azure 측정 2026-12-18~2026-12-20 · [읽는 법](docs/reading.md) · [근거 출처](docs/sources.md)
