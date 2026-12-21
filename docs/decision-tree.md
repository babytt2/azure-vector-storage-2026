<!-- 이 파일은 scripts/build.py 가 data/ 에서 생성합니다. 직접 수정하지 말고 data/ 를 고친 뒤 다시 생성하십시오. -->

# 결정 트리

필수 기능이 먼저 후보를 거르고, 규모와 비용은 남은 후보에만 적용합니다. 아래 판정 표시는 요건 데이터에서 계산합니다. 판정 옆 글자는 확인 방법입니다. `문서`는 공식 문서로 판정한 칸이고, `문서+실측`과 `실측`은 Azure 측정으로 동작을 확인한 칸입니다([읽는 법](reading.md#methods)).

## 판단 원칙

- 비교 대상은 Azure AI Search, Azure Database for PostgreSQL Flexible Server, Azure HorizonDB 3개입니다. 이미 쓰는 SQL Server나 MongoDB 호환 DB, Cosmos DB, AWS 서비스의 API를 그대로 유지해야 하면 필수 기능을 고르기 전에 1단계 범위 확인에서 경로를 나눕니다.
- 필수 API, 리전, 권한, 반영 시점, 알고리즘, 차원 같은 기능 요건을 먼저 확인합니다. 필수 기능을 모두 충족한 후보만 가격을 비교합니다.
- 필수 요건을 지원하지 않는(❌) 후보는 탈락합니다.
- 미확인(❓)과 추가 확인 필요(⏳)는 통과가 아닙니다. PoC나 제품팀 확인으로 충족이 확인될 때까지 그 후보는 보류합니다.
- 부분 지원(◐)과 대체 구성(🔧) 후보는 빠지는 조건과 추가 설계를 고객이 받아들일 때만 남깁니다. 남긴 후보는 그 추가 구성과 제약을 비용 비교와 운영 비교에 포함합니다.
- 남은 후보가 없으면 서비스를 고르지 않고 선택을 보류합니다. 요건을 바꿀지, 확인부터 할지 고객과 정합니다.
- 특정 알고리즘 자체가 필수인지, 그 알고리즘으로 얻던 결과가 필수인지 먼저 구분합니다.

<a id="step1"></a>
## 1단계 · 범위 확인

가장 먼저 물을 질문은 **원본을 고친 직후 어떤 검색 결과가 반드시 달라져야 하나요?**입니다. 답에 따라 DB에서 바로 검색해야 하는지, 검색 사본을 둘 수 있는지가 갈립니다.

<a id="entry"></a>
아래 요건은 비교하는 3개 서비스가 모두 지원하지 않습니다. 2단계 필수 기능에 넣으면 모든 후보가 탈락하므로 먼저 묻고, 해당하면 이 가이드의 비교 범위 밖 경로로 안내합니다. 기존 PostgreSQL + pgvector SQL 유지는 비교 대상 안에서 충족되므로 2단계 첫 관문(G1)에 남깁니다.

| 질문 | 해당하면 | 관련 요건 |
|---|---|---|
| <a id="e1"></a>**E1** 이미 쓰는 SQL Server(T-SQL)나 MongoDB 호환 DB의 앱과 API를 그대로 유지해야 하나요? | 기존 DB 활용 예외 경로입니다. 해당 DB인 Azure SQL Database나 Azure DocumentDB의 벡터 기능을 먼저 확인합니다. 이 가이드의 비교 범위 밖입니다. | [DB-03](categories/12-existing-db-path.md#db-03), [DB-02](categories/12-existing-db-path.md#db-02) |
| <a id="e2"></a>**E2** 기존 Cosmos DB for NoSQL의 문서 구조와 파티션 키를 그대로 유지해야 하나요? | Cosmos DB 경로입니다. 이 가이드는 Cosmos DB를 대화 이력과 상태 저장 역할로만 다루므로, Cosmos DB 자체의 벡터 기능은 이 가이드 밖에서 확인합니다. SQL Server·MongoDB 호환 DB 예외와는 다른 경로입니다. | [DB-01](categories/12-existing-db-path.md#db-01) |
| <a id="e3"></a>**E3** OpenSearch 쿼리 DSL과 플러그인, 또는 S3 Vectors API와 과금 방식이 그대로 같아야 하나요? | 같은 API를 그대로 써야 한다면 이 가이드가 비교하는 세 서비스로는 충족할 수 없습니다. 이때는 기존 요청과 응답 기록에서 꼭 필요한 동작을 골라 2단계 기능 요건으로 비교합니다. OpenSearch 엔진까지 같아야 하면 같은 버전을 AKS에서 직접 운영하는 방안도 있지만, 버전 관리와 장애 대응은 직접 맡습니다. 같은 API가 조건이 아니면 바로 2단계로 갑니다. 기능별 대응은 [AWS에서 옮길 때](aws-mapping.md)에 있습니다. | [AWS-01](categories/13-aws-migration.md#aws-01), [AWS-02](categories/13-aws-migration.md#aws-02) |

세 질문에 모두 해당하지 않으면 2단계로 갑니다.

<a id="step2"></a>
## 2단계 · 필수 기능

관문마다 고객에게 **꼭 필요한 요건만** 고릅니다. 고른 요건 중 하나라도 ❌ 미지원이면 그 서비스는 탈락합니다. ❓ 미확인이나 ⏳ 추가 확인 필요가 있으면 확인될 때까지 보류합니다. ◐ 부분 지원이나 🔧 대체 구성이 있으면 그 조건과 추가 설계를 받아들일 때만 남습니다. 남은 후보가 없으면 선택을 보류합니다.

요건을 체크하면 결과가 바로 보이는 선택표는 [site/index.html](../site/index.html)에 있습니다. 같은 규칙으로 명령줄에서도 계산할 수 있습니다: `python scripts/build.py select SEC-03 SYNC-01`.

```mermaid
flowchart TD
    S(["1단계 범위 확인을 통과"])
    S --> G1
    G1["G1 기존 API·엔진·분석기 동일성<br/>미지원 요건 수: AI Search 1, PG Flexible 1, HorizonDB 1"] --> G2
    G2["G2 데이터 처리 리전<br/>미지원 요건 없음"] --> G3
    G3["G3 권한·보안<br/>미지원 요건 수: AI Search 1"] --> G4
    G4["G4 즉시 반영·동기화<br/>미지원 요건 수: AI Search 1"] --> G5
    G5["G5 식별자 정확 일치<br/>미지원 요건 없음"] --> G6
    G6["G6 한국어 검색<br/>미지원 요건 없음"] --> G7
    G7["G7 키워드·하이브리드·재정렬<br/>미지원 요건 수: PG Flexible 1"] --> G8
    G8["G8 벡터 알고리즘·필터<br/>미지원 요건 수: AI Search 2"] --> G9
    G9["G9 차원·임베딩<br/>미지원 요건 수: PG Flexible 1, HorizonDB 1"] --> G10
    G10["G10 청킹·수집<br/>미지원 요건 없음"] --> G11
    G11["G11 운영·DR 필수 조건<br/>미지원 요건 수: AI Search 2, HorizonDB 3"] --> Z
    Z(["남은 후보 → 3단계 규모·비용 → 고객 데이터 PoC"])
```

<a id="g1"></a>
### G1 · 기존 API·엔진·분석기 동일성

**기존 API와 쿼리, 분석기가 똑같이 동작해야 하는 것이 계약 조건인가요?**

| 필수 요건 | AI Search | PG Flexible | HorizonDB |
|---|---|---|---|
| [DB-04 기존 PostgreSQL + pgvector SQL 유지](categories/12-existing-db-path.md#db-04) | ❌<sup>†</sup> · 문서 | ✅ · [문서+실측](results.md#r-setup) | ✅ · [문서+실측](results.md#r-setup) |
| [AWS-04 Aurora Serverless의 ACU 자동 조정과 0 ACU 자동 일시중지를 그대로 유지](categories/13-aws-migration.md#aws-04) | ◐ · [실측](results.md#r-operations) | ❌ · 문서 | ❌ · [실측](results.md#r-operations) |
| [KO-02 기존 분석기(Nori 사전·사용자 사전·품사 규칙)와 같은 토큰열](categories/01-korean-search.md#ko-02) | 🔧 · 문서 | 🔧 · [문서+실측](results.md#r-korean) | 🔧 · [실측](results.md#r-korean) |
| [HYB-02 기존 점수 정규화·가중합·최소 점수 컷오프 방식 유지](categories/05-hybrid-ranking.md#hyb-02) | 🔧 · 문서 | 🔧<sup>†</sup> · 문서 | 🔧 · 문서 |

<a id="g2"></a>
### G2 · 데이터 처리 리전

**서비스, 임베딩, 재정렬, 레이아웃 추출을 처리하는 리전이 제한되나요?**

| 필수 요건 | AI Search | PG Flexible | HorizonDB |
|---|---|---|---|
| [REG-04 서비스 자체를 Korea Central에 배포](categories/09-data-residency-region.md#reg-04) | ✅ · [문서+실측](results.md#r-setup) | ✅ · [문서+실측](results.md#r-setup) | ✅ · [문서+실측](results.md#r-setup) |
| [REG-01 임베딩 생성을 Korea Central 리전 배포로 제한](categories/09-data-residency-region.md#reg-01) | ◐ · 문서 | ◐ · 문서 | 🔧 · 문서 |
| [REG-02 재정렬(reranker)을 Korea Central에서 처리](categories/09-data-residency-region.md#reg-02) | ◐<sup>†</sup> · 문서 | 🔧<sup>P</sup> · 문서 | 🔧<sup>P</sup> · 문서 |
| [REG-03 문서 레이아웃 추출을 Korea Central에서 처리](categories/09-data-residency-region.md#reg-03) | ✅<sup>†</sup> · 문서 | 🔧 · 문서 | 🔧 · 문서 |

<a id="g3"></a>
### G3 · 권한·보안

**원본 권한 상속, 제외 규칙, RLS, 기밀 컴퓨팅 중 필수인 것이 있나요?**

| 필수 요건 | AI Search | PG Flexible | HorizonDB |
|---|---|---|---|
| [SEC-01 원본(SharePoint·ADLS·Blob) 문서 권한을 검색 결과에 상속](categories/03-access-control-security.md#sec-01) | ◐ · 문서 | 🔧<sup>†</sup> · 문서 | 🔧<sup>†</sup> · 문서 |
| [SEC-02 '전체 허용 후 특정 사용자·그룹 제외'(Deny) 규칙 유지](categories/03-access-control-security.md#sec-02) | 🔧 · 문서 | ✅<sup>†</sup> · 문서 | ◐ · 문서 |
| [SEC-03 트랜잭션·행 수준 보안(RLS)을 벡터 검색과 같은 DB에서 적용](categories/03-access-control-security.md#sec-03) | ❌<sup>†</sup> · 문서 | ✅ · [문서+실측](results.md#r-rls) | ◐ · [문서+실측](results.md#r-rls) |
| [SEC-04 앱 보안 필터(그룹 문자열 필터)로 권한 제한](categories/03-access-control-security.md#sec-04) | ✅ · [문서+실측](results.md#r-filter) | ✅ · [문서+실측](results.md#r-filter) | ✅ · [문서+실측](results.md#r-filter) |
| [SEC-05 기밀 컴퓨팅(Confidential Compute) 필수](categories/03-access-control-security.md#sec-05) | ◐ · 문서 | ◐ · 문서 | ⏳ · 문서 |

<a id="g4"></a>
### G4 · 즉시 반영·동기화

**커밋, 권한 회수, 삭제가 검색 결과에 언제까지 반영돼야 하나요?**

| 필수 요건 | AI Search | PG Flexible | HorizonDB |
|---|---|---|---|
| [SYNC-01 원본 커밋을 즉시 검색 결과에 반영](categories/04-freshness-sync.md#sync-01) | ❌<sup>†</sup> · [문서+실측](results.md#r-sync) | ✅ · [문서+실측](results.md#r-sync) | ✅ · [문서+실측](results.md#r-sync) |
| [SYNC-02 검색 사본 갱신 전에도 권한 회수 즉시 적용](categories/04-freshness-sync.md#sync-02) | 🔧<sup>†</sup> · 문서 | ✅ · [문서+실측](results.md#r-sync) | ✅ · [문서+실측](results.md#r-sync) |
| [SYNC-03 청크 수 감소·원본 삭제 시 구버전 청크 잔존 0건](categories/04-freshness-sync.md#sync-03) | ◐ · [문서+실측](results.md#r-sync) | ✅<sup>†</sup> · [문서+실측](results.md#r-sync) | ✅<sup>†</sup> · [문서+실측](results.md#r-sync) |
| [SYNC-04 메타데이터만 자주 부분 갱신하면서 벡터 비저장(stored:false)으로 디스크 절감](categories/04-freshness-sync.md#sync-04) | 🔧 · [문서+실측](results.md#r-sync) | 🔧 · [실측](results.md#r-sync) | 🔧 · [실측](results.md#r-sync) |

<a id="g5"></a>
### G5 · 식별자 정확 일치

**품번이나 조항 번호가 정확히 일치하는 문서를 찾아야 하나요?**

| 필수 요건 | AI Search | PG Flexible | HorizonDB |
|---|---|---|---|
| [ID-01 품번·조항 번호의 정확 일치 검색](categories/02-identifier-exact-match.md#id-01) | ✅ · [문서+실측](results.md#r-identifier) | ✅<sup>†</sup> · [문서+실측](results.md#r-identifier) | ✅<sup>†</sup> · [문서+실측](results.md#r-identifier) |

<a id="g6"></a>
### G6 · 한국어 검색

**한국어 형태소 처리나 업무 동의어가 필수인가요?**

| 필수 요건 | AI Search | PG Flexible | HorizonDB |
|---|---|---|---|
| [KO-01 띄어쓰기·조사가 달라도 같은 문서를 찾는 한국어 키워드 검색](categories/01-korean-search.md#ko-01) | ✅ · [문서+실측](results.md#r-korean) | 🔧 · [문서+실측](results.md#r-korean) | 🔧 · [실측](results.md#r-korean) |
| [KO-03 사내 업무 동의어 적용](categories/01-korean-search.md#ko-03) | ✅ · [문서+실측](results.md#r-synonym) | 🔧 · [실측](results.md#r-synonym) | 🔧 · [실측](results.md#r-synonym) |

<a id="g7"></a>
### G7 · 키워드·하이브리드·재정렬

**같은 저장소에서 키워드와 벡터를 함께 검색해야 하나요? 그렇다면 키워드 순위가 꼭 BM25여야 하나요? 관리형 재정렬이나 구절·퍼지 검색도 필수인가요?**

고르는 법: 키워드와 벡터를 함께 쓰는 것이 필요하면 HYB-05를, 기존 엔진과 같은 BM25 순위가 조건이면 HYB-01도 고릅니다.

| 필수 요건 | AI Search | PG Flexible | HorizonDB |
|---|---|---|---|
| [HYB-05 같은 저장소 안에서 키워드와 벡터 하이브리드 검색](categories/05-hybrid-ranking.md#hyb-05) | ✅ · [문서+실측](results.md#r-rerank) | ✅ · [문서+실측](results.md#r-rerank) | ✅ · [문서+실측](results.md#r-rerank) |
| [HYB-01 같은 저장소 안에서 BM25로 키워드 순위를 매기는 하이브리드 검색](categories/05-hybrid-ranking.md#hyb-01) | ✅ · [문서+실측](results.md#r-rerank) | ❌ · [실측](results.md#r-setup) | ✅ · [문서+실측](results.md#r-rerank) |
| [HYB-03 관리형 재정렬(reranker)로 상위 결과 순위 개선](categories/05-hybrid-ranking.md#hyb-03) | ✅ · [문서+실측](results.md#r-rerank) | ✅<sup>P</sup> · 문서 | ✅ · 문서 |
| [HYB-04 구절(phrase)·퍼지(오타) 검색](categories/05-hybrid-ranking.md#hyb-04) | ◐ · 문서 | ✅ · [문서+실측](results.md#r-phrase) | ✅ · [실측](results.md#r-phrase) |

<a id="g8"></a>
### G8 · 벡터 알고리즘·필터

**정확 검색, HNSW, IVFFlat, DiskANN 같은 특정 알고리즘이나, 조건에 맞는 문서가 적은 필터, 조인 필터가 필수인가요?**

| 필수 요건 | AI Search | PG Flexible | HorizonDB |
|---|---|---|---|
| [ALG-01 정확 검색(전수, exact kNN)](categories/06-vector-algorithms-filters.md#alg-01) | ✅ · [문서+실측](results.md#r-filter) | ✅ · [문서+실측](results.md#r-filter) | ✅ · [문서+실측](results.md#r-filter) |
| [ALG-02 HNSW 인덱스 지정](categories/06-vector-algorithms-filters.md#alg-02) | ✅ · [문서+실측](results.md#r-filter) | ✅ · [문서+실측](results.md#r-filter) | ✅ · [문서+실측](results.md#r-filter) |
| [ALG-03 IVFFlat 계열 인덱스(lists·probes)](categories/06-vector-algorithms-filters.md#alg-03) | ❌ · 문서 | ✅ · 문서 | ✅ · 문서 |
| [ALG-04 DiskANN 알고리즘 지정(메모리 예산 내 대용량)](categories/06-vector-algorithms-filters.md#alg-04) | ❌ · 문서 | ✅ · [문서+실측](results.md#r-dimension) | ✅ · [문서+실측](results.md#r-dimension) |
| [ALG-05 조건에 맞는 문서가 0.1~1%인 필터에서 k건 확보](categories/06-vector-algorithms-filters.md#alg-05) | ✅ · [문서+실측](results.md#r-filter) | ✅ · [문서+실측](results.md#r-filter) | ◐ · [문서+실측](results.md#r-filter) |
| [ALG-06 조인·RLS 권한 조건을 벡터 탐색 중에 처리](categories/06-vector-algorithms-filters.md#alg-06) | 🔧<sup>†</sup> · 문서 | ◐ · [문서+실측](results.md#r-rls) | ◐ · [문서+실측](results.md#r-rls) |

<a id="g9"></a>
### G9 · 차원·임베딩

**3,072차원 유지, 원본 정밀도 인덱스, 차원 축소 방식이 정해져 있나요?**

| 필수 요건 | AI Search | PG Flexible | HorizonDB |
|---|---|---|---|
| [DIM-01 3,072차원 벡터 인덱싱(정밀도 변경 허용)](categories/07-dimensions-embeddings.md#dim-01) | ✅ · [문서+실측](results.md#r-dimension) | 🔧 · [문서+실측](results.md#r-dimension) | ✅ · [문서+실측](results.md#r-dimension) |
| [DIM-02 3,072차원 + 원본 float32 정밀도 인덱스 필수](categories/07-dimensions-embeddings.md#dim-02) | ✅ · [문서+실측](results.md#r-dimension) | ❌ · [문서+실측](results.md#r-dimension) | ❌ · [문서+실측](results.md#r-dimension) |
| [DIM-03 임베딩 차원 축소(MRL) 사용](categories/07-dimensions-embeddings.md#dim-03) | ✅ · 문서 | ✅ · 문서 | ◐ · 문서 |

<a id="g10"></a>
### G10 · 청킹·수집

**관리형 청킹, 장문 수집, 표와 레이아웃 보존이 필수인가요?**

| 필수 요건 | AI Search | PG Flexible | HorizonDB |
|---|---|---|---|
| [CHK-01 관리형 청킹(문장 경계·토큰 길이·overlap)](categories/08-chunking.md#chk-01) | ✅ · 문서 | ◐ · [실측](results.md#r-chunk-function) | ◐<sup>P</sup> · 문서 |
| [CHK-02 한국어 청크 크기를 토큰 기준으로 제어](categories/08-chunking.md#chk-02) | ◐<sup>†</sup> · 문서 | 🔧 · [실측](results.md#r-chunk-function) | 🔧 · [실측](results.md#r-chunk-function) |
| [CHK-03 장문 문서(수백만 자) 전체를 인덱서로 청킹·임베딩](categories/08-chunking.md#chk-03) | ◐ · 문서 | 🔧<sup>†</sup> · 문서 | ◐<sup>P</sup> · 문서 |
| [CHK-04 표·레이아웃을 보존하는 청킹](categories/08-chunking.md#chk-04) | ◐ · [문서+실측](results.md#r-layout) | 🔧 · [실측](results.md#r-layout) | 🔧 · [실측](results.md#r-layout) |

<a id="g11"></a>
### G11 · 운영·DR 필수 조건

**SLA, 리전 간 DR, CMK, 읽기 확장, 업그레이드, 네트워크 구성 중 필수인 것이 있나요?**

| 필수 요건 | AI Search | PG Flexible | HorizonDB |
|---|---|---|---|
| [OPS-01 읽기·쓰기 SLA를 충족하는 고가용성 구성](categories/11-operations-dr.md#ops-01) | ✅<sup>†</sup> · 문서 | ✅ · 문서 | ✅ · 문서 |
| [OPS-02 리전 간 DR(자동 복제 또는 셀프서비스 복원)](categories/11-operations-dr.md#ops-02) | 🔧 · 문서 | ✅ · 문서 | ◐ · 문서 |
| [OPS-03 고객 관리형 키(CMK)와 지역 중복 백업 동시 사용](categories/11-operations-dr.md#ops-03) | ◐ · 문서 | ✅ · 문서 | ❌ · 문서 |
| [OPS-04 읽기 확장(읽기 노드·복제본 추가)](categories/11-operations-dr.md#ops-04) | ✅ · 문서 | ✅ · [문서+실측](results.md#r-sync) | ✅ · [문서+실측](results.md#r-sync) |
| [OPS-05 메이저 버전 in-place 업그레이드](categories/11-operations-dr.md#ops-05) | ✅<sup>†</sup> · 문서 | ✅ · 문서 | ❌ · [실측](results.md#r-operations) |
| [OPS-07 VNet 주입·내장 연결 풀러(PgBouncer)](categories/11-operations-dr.md#ops-07) | ❌<sup>†</sup> · [실측](results.md#r-operations) | ✅ · 문서 | ❌ · 문서 |
| [AWS-03 Aurora와 같은 공유 스토리지 읽기 노드 구성 유지](categories/13-aws-migration.md#aws-03) | ❌<sup>†</sup> · 문서 | ◐ · 문서 | ✅ · 문서 |

<a id="routing"></a>
### 남은 후보가 둘 이상일 때 먼저 시험할 서비스

2단계 필수 기능을 통과한 후보에만 적용합니다. 결과로 나온 서비스가 2단계에서 탈락했다면 제외하고 다음 후보로 넘어갑니다.

```mermaid
flowchart TD
    R1{"기존 분석기의 토큰이나 점수 계산 방식과 똑같이 동작해야 하나요?"}
    R2{"업무 DB에서 직접 일관성과 권한을 판단하나요?"}
    R3{"검색용 사본을 허용하고, 전용 검색 기능이 필요한가요?"}
    R5{"DB 안의 BM25, 벡터 탐색 중 필터, 공유 스토리지 읽기 노드 중 필요한 것이 있나요?"}
    R6{"한국어 전문 검색이나 원본과 연계한 수집이 핵심인가요?"}
    OX["기존 요청·토큰·순위 재현 검증, 재현되지 않으면 대체 보류"]
    OD["DB 원장 + AI Search 검색 사본, 원장 재인가와 동기화 검증"]
    OH["HorizonDB 우선 검증"]
    OI["PostgreSQL Flexible 우선 검증"]
    OK["AI Search 우선 검증"]
    OL["정확 검색을 기준으로 ANN, 압축, 운영비 비교"]
    R1 -->|예| OX
    R1 -->|아니요| R2
    R2 -->|예| R3
    R2 -->|아니요| R6
    R3 -->|예| OD
    R3 -->|아니요| R5
    R5 -->|예| OH
    R5 -->|아니요| OI
    R6 -->|예| OK
    R6 -->|아니요| OL
```

| 질문 | 판단에 쓰는 요건 |
|---|---|
| R1 기존 분석기의 토큰이나 점수 계산 방식과 똑같이 동작해야 하나요? | [KO-02](categories/01-korean-search.md#ko-02), [HYB-02](categories/05-hybrid-ranking.md#hyb-02) |
| R2 업무 DB에서 직접 일관성과 권한을 판단하나요? | [SYNC-01](categories/04-freshness-sync.md#sync-01), [SEC-03](categories/03-access-control-security.md#sec-03) |
| R3 검색용 사본을 허용하고, 전용 검색 기능이 필요한가요? | [KO-01](categories/01-korean-search.md#ko-01), [HYB-03](categories/05-hybrid-ranking.md#hyb-03), [SYNC-02](categories/04-freshness-sync.md#sync-02) |
| R5 DB 안의 BM25, 벡터 탐색 중 필터, 공유 스토리지 읽기 노드 중 필요한 것이 있나요? | [HYB-01](categories/05-hybrid-ranking.md#hyb-01), [ALG-05](categories/06-vector-algorithms-filters.md#alg-05), [AWS-03](categories/13-aws-migration.md#aws-03) |
| R6 한국어 전문 검색이나 원본과 연계한 수집이 핵심인가요? | [KO-01](categories/01-korean-search.md#ko-01), [SEC-01](categories/03-access-control-security.md#sec-01), [CHK-01](categories/08-chunking.md#chk-01) |

<a id="sizing"></a>
## 3단계 · 규모·비용

2단계를 통과한 후보에만 적용합니다.

- 가격보다 품질, 요청량, 지연, 가용성 같은 요구 조건을 먼저 고정합니다.
- 같은 조건을 통과한 실측 구성 중 월 총비용이 가장 낮은 구성을 제시합니다. 같은 vCore, 같은 청크 수, 같은 읽기 노드 수 중 하나만 맞춰 결정하지 않습니다.
- DB 비용에는 HA, 읽기 노드, 디스크, I/O, 백업을 포함합니다. 검색 사본 비용에는 복제본, 동기화, 재색인을 포함합니다. 적재 일회 비용과 월 고정비, 사용량 비용은 나눠서 제시합니다.
- 요청한 기능을 빼서 낮아진 가격은 대체안의 비용으로 제시하지 않습니다.

| 요건 | AI Search | PG Flexible | HorizonDB |
|---|---|---|---|
| [CAP-01 1,536차원 float32 100만 청크(원시 6.144 GB)를 상시 온라인 검색](categories/10-scale-capacity.md#cap-01) | ◐<sup>†</sup> · 문서 | ◐ · 문서 | ◐ · 문서 |
| [CAP-02 테넌트별 작은 인덱스에 간헐적 질의(서버리스)](categories/10-scale-capacity.md#cap-02) | ✅ · [문서+실측](results.md#r-operations) | ◐ · 문서 | ◐ · 문서 |
| [CAP-03 벡터 압축(양자화)으로 저장량 절감](categories/10-scale-capacity.md#cap-03) | ✅ · [문서+실측](results.md#r-dimension) | ✅ · [문서+실측](results.md#r-dimension) | ✅ · [문서+실측](results.md#r-dimension) |
| [OPS-06 유휴 시간 비용 최소화(자동 정지·재개)](categories/11-operations-dr.md#ops-06) | ◐ · 문서 | 🔧 · 문서 | 🔧 · [문서+실측](results.md#r-operations) |

규모와 비용을 정한 뒤에는 남은 후보를 고객 데이터로 시험합니다([도입 전 확인할 항목](before-adoption.md)).

<a id="paths"></a>
## 상황별 예시 경로

상황마다 필수로 고른 요건이 결정 트리를 어떻게 지나는지 보여 줍니다. 결과는 위 규칙으로 계산했습니다.

<a id="sc-1"></a>
### 사내 규정에서 띄어쓰기나 조사가 다른 표현과 비슷한 표현을 모두 찾아야 합니다.

- 먼저 검토할 구성: AI Search에서 한국어 분석기 두 종류를 비교한 뒤 키워드 검색과 벡터 검색을 결합합니다.
- 지나는 단계: G1 기존 API·엔진·분석기 동일성([KO-02](categories/01-korean-search.md#ko-02)) → G6 한국어 검색([KO-01](categories/01-korean-search.md#ko-01)) → G7 키워드·하이브리드·재정렬([HYB-05](categories/05-hybrid-ranking.md#hyb-05))

| 서비스 | 2단계 결과 | 걸리는 요건 |
|---|---|---|
| AI Search | 조건부 | 대체 구성 [KO-02](categories/01-korean-search.md#ko-02) |
| PG Flexible | 조건부 | 대체 구성 [KO-01](categories/01-korean-search.md#ko-01), [KO-02](categories/01-korean-search.md#ko-02) |
| HorizonDB | 조건부 | 대체 구성 [KO-01](categories/01-korean-search.md#ko-01), [KO-02](categories/01-korean-search.md#ko-02) |

- 결과: 모든 필수 기능을 그대로 충족한 후보가 없습니다. 조건을 받아들이면 남는 후보: Azure AI Search (Foundry IQ), Azure Database for PostgreSQL Flexible Server, Azure HorizonDB.
- 추천이 바뀌는 조건: 특정 Nori 사전이나 토큰열까지 같아야 하면 분석기 호환성부터 검증합니다.

<a id="sc-2"></a>
### 매뉴얼에서 품번 'AB-123/4'나 '제12조'를 정확하게 찾아야 합니다.

- 먼저 검토할 구성: 검색 엔진이나 DB에 식별자 전용 필드를 두고 값이 정확히 같은지 비교합니다. 형태소 검색과 벡터 검색은 설명문에만 적용합니다.
- 지나는 단계: G5 식별자 정확 일치([ID-01](categories/02-identifier-exact-match.md#id-01))

| 서비스 | 2단계 결과 | 걸리는 요건 |
|---|---|---|
| AI Search | 통과 | — |
| PG Flexible | 통과 | — |
| HorizonDB | 통과 | — |

- 결과: 규모·비용 비교 대상: Azure AI Search (Foundry IQ), Azure Database for PostgreSQL Flexible Server, Azure HorizonDB.
- 추천이 바뀌는 조건: 식별자만으로 충분하면 새 벡터 인덱스는 필요하지 않습니다.

<a id="sc-3"></a>
### 주문과 계약의 버전을 청크와 함께 커밋하고, 조인과 RLS를 적용해야 합니다.

- 먼저 검토할 구성: PostgreSQL Flexible에 원문 참조, 권한, 임베딩을 함께 보관합니다. 정확 검색 결과를 기준으로 pgvector 인덱스를 비교합니다.
- 지나는 단계: G3 권한·보안([SEC-03](categories/03-access-control-security.md#sec-03)) → G4 즉시 반영·동기화([SYNC-01](categories/04-freshness-sync.md#sync-01)) → G8 벡터 알고리즘·필터([ALG-01](categories/06-vector-algorithms-filters.md#alg-01))

| 서비스 | 2단계 결과 | 걸리는 요건 |
|---|---|---|
| AI Search | 탈락 | 미지원 [SEC-03](categories/03-access-control-security.md#sec-03), [SYNC-01](categories/04-freshness-sync.md#sync-01) |
| PG Flexible | 통과 | — |
| HorizonDB | 조건부 | 부분 지원 [SEC-03](categories/03-access-control-security.md#sec-03) |

- 결과: 규모·비용 비교 대상: Azure Database for PostgreSQL Flexible Server (조건을 받아들이면 추가: Azure HorizonDB).
- 추천이 바뀌는 조건: 별도 색인을 허용하지 않으면 AI Search 단독 구성은 제외합니다. 기존 DB가 PostgreSQL이 아니면 기존 DB 경로부터 확인합니다.

<a id="sc-4"></a>
### PostgreSQL에서 BM25와 벡터 검색을 결합하거나, 벡터 탐색 중에 같은 테이블의 부서·기간 조건을 적용해야 합니다.

- 먼저 검토할 구성: HorizonDB의 pg_textsearch와 DiskANN, 공유 스토리지 읽기 노드부터 검토합니다.
- 지나는 단계: G7 키워드·하이브리드·재정렬([HYB-01](categories/05-hybrid-ranking.md#hyb-01)) → G8 벡터 알고리즘·필터([ALG-05](categories/06-vector-algorithms-filters.md#alg-05), [ALG-06](categories/06-vector-algorithms-filters.md#alg-06)) → G11 운영·DR 필수 조건([AWS-03](categories/13-aws-migration.md#aws-03))

| 서비스 | 2단계 결과 | 걸리는 요건 |
|---|---|---|
| AI Search | 탈락 | 미지원 [AWS-03](categories/13-aws-migration.md#aws-03); 대체 구성 [ALG-06](categories/06-vector-algorithms-filters.md#alg-06) |
| PG Flexible | 탈락 | 미지원 [HYB-01](categories/05-hybrid-ranking.md#hyb-01); 부분 지원 [ALG-06](categories/06-vector-algorithms-filters.md#alg-06), [AWS-03](categories/13-aws-migration.md#aws-03) |
| HorizonDB | 조건부 | 부분 지원 [ALG-05](categories/06-vector-algorithms-filters.md#alg-05), [ALG-06](categories/06-vector-algorithms-filters.md#alg-06) |

- 결과: 모든 필수 기능을 그대로 충족한 후보가 없습니다. 조건을 받아들이면 남는 후보: Azure HorizonDB.
- 추천이 바뀌는 조건: 조인한 권한 테이블까지 인덱스 안에서 처리된다고 가정하지 않습니다. 한국어 토큰화와 모델 의존성은 별도로 확인합니다.

<a id="sc-5"></a>
### 업무 DB의 최신 권한과 전문 검색을 모두 요구합니다.

- 먼저 검토할 구성: DB를 원장으로, AI Search를 검색용 사본으로 둡니다. 검색 후보 ID를 원장에서 다시 인가한 뒤 본문과 인용을 반환합니다.
- 지나는 단계: G3 권한·보안([SEC-02](categories/03-access-control-security.md#sec-02)) → G4 즉시 반영·동기화([SYNC-01](categories/04-freshness-sync.md#sync-01), [SYNC-02](categories/04-freshness-sync.md#sync-02))

| 서비스 | 2단계 결과 | 걸리는 요건 |
|---|---|---|
| AI Search | 탈락 | 미지원 [SYNC-01](categories/04-freshness-sync.md#sync-01); 대체 구성 [SYNC-02](categories/04-freshness-sync.md#sync-02), [SEC-02](categories/03-access-control-security.md#sec-02) |
| PG Flexible | 통과 | — |
| HorizonDB | 조건부 | 부분 지원 [SEC-02](categories/03-access-control-security.md#sec-02) |

- 결과: 규모·비용 비교 대상: Azure Database for PostgreSQL Flexible Server (조건을 받아들이면 추가: Azure HorizonDB).
- 추천이 바뀌는 조건: 재인가로 노출은 막을 수 있지만, 아직 색인되지 않은 새 문서는 찾지 못합니다. 새 문서도 즉시 검색돼야 하면 DB 경로를 택합니다.

<a id="sc-6"></a>
### 파일을 오래 보관하지만 조회는 드뭅니다.

- 먼저 검토할 구성: 원본은 Blob이나 ADLS에 두고 검색 인덱스를 별도로 만듭니다. 작고 간헐적으로 쓰는 인덱스는 AI Search Serverless를, 큰 인덱스는 Dedicated 압축이나 PostgreSQL DiskANN을 비교합니다.
- 지나는 단계: G8 벡터 알고리즘·필터([ALG-04](categories/06-vector-algorithms-filters.md#alg-04)) → 3단계 규모·비용([CAP-02](categories/10-scale-capacity.md#cap-02), [CAP-03](categories/10-scale-capacity.md#cap-03), [OPS-06](categories/11-operations-dr.md#ops-06))

| 서비스 | 2단계 결과 | 걸리는 요건 |
|---|---|---|
| AI Search | 탈락 | 미지원 [ALG-04](categories/06-vector-algorithms-filters.md#alg-04) |
| PG Flexible | 통과 | — |
| HorizonDB | 통과 | — |

- 결과: 규모·비용 비교 대상: Azure Database for PostgreSQL Flexible Server, Azure HorizonDB.
- 추천이 바뀌는 조건: 항상 온라인으로 전체를 검색하는 것과 요청 후 복원해서 검색하는 것은 다릅니다. 일부만 검색 대상이면 그 범위와 빠지는 조건부터 합의합니다.


---

← [시작](../README.md) · **다음 단계** → [확인 결과](results.md)

문서 근거 기준일 2026-12-17 · Azure 측정 2026-12-18~2026-12-20 · [읽는 법](reading.md) · [근거 출처](sources.md)
