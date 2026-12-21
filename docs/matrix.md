<!-- 이 파일은 scripts/build.py 가 data/ 에서 생성합니다. 직접 수정하지 말고 data/ 를 고친 뒤 다시 생성하십시오. -->

# 요건 × 서비스 표

요건 53개의 서비스별 판정과 확인 방법입니다. 요건 ID를 누르면 상세로 갑니다. 기호와 확인 방법은 [읽는 법](reading.md)에 있습니다.

## [한국어 검색](categories/01-korean-search.md)

| ID | 요건 | 결정 단계 | AI Search | PG Flexible | HorizonDB |
|---|---|---|---|---|---|
| [KO-01](categories/01-korean-search.md#ko-01) | 띄어쓰기·조사가 달라도 같은 문서를 찾는 한국어 키워드 검색 | G6 | ✅ · [문서+실측](results.md#r-korean) | 🔧 · [문서+실측](results.md#r-korean) | 🔧 · [실측](results.md#r-korean) |
| [KO-02](categories/01-korean-search.md#ko-02) | 기존 분석기(Nori 사전·사용자 사전·품사 규칙)와 같은 토큰열 | G1 | 🔧 · 문서 | 🔧 · [문서+실측](results.md#r-korean) | 🔧 · [실측](results.md#r-korean) |
| [KO-03](categories/01-korean-search.md#ko-03) | 사내 업무 동의어 적용 | G6 | ✅ · [문서+실측](results.md#r-synonym) | 🔧 · [실측](results.md#r-synonym) | 🔧 · [실측](results.md#r-synonym) |

## [식별자·정확 일치](categories/02-identifier-exact-match.md)

| ID | 요건 | 결정 단계 | AI Search | PG Flexible | HorizonDB |
|---|---|---|---|---|---|
| [ID-01](categories/02-identifier-exact-match.md#id-01) | 품번·조항 번호의 정확 일치 검색 | G5 | ✅ · [문서+실측](results.md#r-identifier) | ✅<sup>†</sup> · [문서+실측](results.md#r-identifier) | ✅<sup>†</sup> · [문서+실측](results.md#r-identifier) |

## [권한·보안](categories/03-access-control-security.md)

| ID | 요건 | 결정 단계 | AI Search | PG Flexible | HorizonDB |
|---|---|---|---|---|---|
| [SEC-01](categories/03-access-control-security.md#sec-01) | 원본(SharePoint·ADLS·Blob) 문서 권한을 검색 결과에 상속 | G3 | ◐ · 문서 | 🔧<sup>†</sup> · 문서 | 🔧<sup>†</sup> · 문서 |
| [SEC-02](categories/03-access-control-security.md#sec-02) | '전체 허용 후 특정 사용자·그룹 제외'(Deny) 규칙 유지 | G3 | 🔧 · 문서 | ✅<sup>†</sup> · 문서 | ◐ · 문서 |
| [SEC-03](categories/03-access-control-security.md#sec-03) | 트랜잭션·행 수준 보안(RLS)을 벡터 검색과 같은 DB에서 적용 | G3 | ❌<sup>†</sup> · 문서 | ✅ · [문서+실측](results.md#r-rls) | ◐ · [문서+실측](results.md#r-rls) |
| [SEC-04](categories/03-access-control-security.md#sec-04) | 앱 보안 필터(그룹 문자열 필터)로 권한 제한 | G3 | ✅ · [문서+실측](results.md#r-filter) | ✅ · [문서+실측](results.md#r-filter) | ✅ · [문서+실측](results.md#r-filter) |
| [SEC-05](categories/03-access-control-security.md#sec-05) | 기밀 컴퓨팅(Confidential Compute) 필수 | G3 | ◐ · 문서 | ◐ · 문서 | ⏳ · 문서 |

## [반영 지연·트랜잭션·동기화](categories/04-freshness-sync.md)

| ID | 요건 | 결정 단계 | AI Search | PG Flexible | HorizonDB |
|---|---|---|---|---|---|
| [SYNC-01](categories/04-freshness-sync.md#sync-01) | 원본 커밋을 즉시 검색 결과에 반영 | G4 | ❌<sup>†</sup> · [문서+실측](results.md#r-sync) | ✅ · [문서+실측](results.md#r-sync) | ✅ · [문서+실측](results.md#r-sync) |
| [SYNC-02](categories/04-freshness-sync.md#sync-02) | 검색 사본 갱신 전에도 권한 회수 즉시 적용 | G4 | 🔧<sup>†</sup> · 문서 | ✅ · [문서+실측](results.md#r-sync) | ✅ · [문서+실측](results.md#r-sync) |
| [SYNC-03](categories/04-freshness-sync.md#sync-03) | 청크 수 감소·원본 삭제 시 구버전 청크 잔존 0건 | G4 | ◐ · [문서+실측](results.md#r-sync) | ✅<sup>†</sup> · [문서+실측](results.md#r-sync) | ✅<sup>†</sup> · [문서+실측](results.md#r-sync) |
| [SYNC-04](categories/04-freshness-sync.md#sync-04) | 메타데이터만 자주 부분 갱신하면서 벡터 비저장(stored:false)으로 디스크 절감 | G4 | 🔧 · [문서+실측](results.md#r-sync) | 🔧 · [실측](results.md#r-sync) | 🔧 · [실측](results.md#r-sync) |

## [키워드·하이브리드·재정렬](categories/05-hybrid-ranking.md)

| ID | 요건 | 결정 단계 | AI Search | PG Flexible | HorizonDB |
|---|---|---|---|---|---|
| [HYB-01](categories/05-hybrid-ranking.md#hyb-01) | 같은 저장소 안에서 BM25로 키워드 순위를 매기는 하이브리드 검색 | G7 | ✅ · [문서+실측](results.md#r-rerank) | ❌ · [실측](results.md#r-setup) | ✅ · [문서+실측](results.md#r-rerank) |
| [HYB-02](categories/05-hybrid-ranking.md#hyb-02) | 기존 점수 정규화·가중합·최소 점수 컷오프 방식 유지 | G1 | 🔧 · 문서 | 🔧<sup>†</sup> · 문서 | 🔧 · 문서 |
| [HYB-03](categories/05-hybrid-ranking.md#hyb-03) | 관리형 재정렬(reranker)로 상위 결과 순위 개선 | G7 | ✅ · [문서+실측](results.md#r-rerank) | ✅<sup>P</sup> · 문서 | ✅ · 문서 |
| [HYB-04](categories/05-hybrid-ranking.md#hyb-04) | 구절(phrase)·퍼지(오타) 검색 | G7 | ◐ · 문서 | ✅ · [문서+실측](results.md#r-phrase) | ✅ · [실측](results.md#r-phrase) |
| [HYB-05](categories/05-hybrid-ranking.md#hyb-05) | 같은 저장소 안에서 키워드와 벡터 하이브리드 검색 | G7 | ✅ · [문서+실측](results.md#r-rerank) | ✅ · [문서+실측](results.md#r-rerank) | ✅ · [문서+실측](results.md#r-rerank) |

## [벡터 알고리즘·필터](categories/06-vector-algorithms-filters.md)

| ID | 요건 | 결정 단계 | AI Search | PG Flexible | HorizonDB |
|---|---|---|---|---|---|
| [ALG-01](categories/06-vector-algorithms-filters.md#alg-01) | 정확 검색(전수, exact kNN) | G8 | ✅ · [문서+실측](results.md#r-filter) | ✅ · [문서+실측](results.md#r-filter) | ✅ · [문서+실측](results.md#r-filter) |
| [ALG-02](categories/06-vector-algorithms-filters.md#alg-02) | HNSW 인덱스 지정 | G8 | ✅ · [문서+실측](results.md#r-filter) | ✅ · [문서+실측](results.md#r-filter) | ✅ · [문서+실측](results.md#r-filter) |
| [ALG-03](categories/06-vector-algorithms-filters.md#alg-03) | IVFFlat 계열 인덱스(lists·probes) | G8 | ❌ · 문서 | ✅ · 문서 | ✅ · 문서 |
| [ALG-04](categories/06-vector-algorithms-filters.md#alg-04) | DiskANN 알고리즘 지정(메모리 예산 내 대용량) | G8 | ❌ · 문서 | ✅ · [문서+실측](results.md#r-dimension) | ✅ · [문서+실측](results.md#r-dimension) |
| [ALG-05](categories/06-vector-algorithms-filters.md#alg-05) | 조건에 맞는 문서가 0.1~1%인 필터에서 k건 확보 | G8 | ✅ · [문서+실측](results.md#r-filter) | ✅ · [문서+실측](results.md#r-filter) | ◐ · [문서+실측](results.md#r-filter) |
| [ALG-06](categories/06-vector-algorithms-filters.md#alg-06) | 조인·RLS 권한 조건을 벡터 탐색 중에 처리 | G8 | 🔧<sup>†</sup> · 문서 | ◐ · [문서+실측](results.md#r-rls) | ◐ · [문서+실측](results.md#r-rls) |

## [차원·임베딩](categories/07-dimensions-embeddings.md)

| ID | 요건 | 결정 단계 | AI Search | PG Flexible | HorizonDB |
|---|---|---|---|---|---|
| [DIM-01](categories/07-dimensions-embeddings.md#dim-01) | 3,072차원 벡터 인덱싱(정밀도 변경 허용) | G9 | ✅ · [문서+실측](results.md#r-dimension) | 🔧 · [문서+실측](results.md#r-dimension) | ✅ · [문서+실측](results.md#r-dimension) |
| [DIM-02](categories/07-dimensions-embeddings.md#dim-02) | 3,072차원 + 원본 float32 정밀도 인덱스 필수 | G9 | ✅ · [문서+실측](results.md#r-dimension) | ❌ · [문서+실측](results.md#r-dimension) | ❌ · [문서+실측](results.md#r-dimension) |
| [DIM-03](categories/07-dimensions-embeddings.md#dim-03) | 임베딩 차원 축소(MRL) 사용 | G9 | ✅ · 문서 | ✅ · 문서 | ◐ · 문서 |

## [청킹·수집](categories/08-chunking.md)

| ID | 요건 | 결정 단계 | AI Search | PG Flexible | HorizonDB |
|---|---|---|---|---|---|
| [CHK-01](categories/08-chunking.md#chk-01) | 관리형 청킹(문장 경계·토큰 길이·overlap) | G10 | ✅ · 문서 | ◐ · [실측](results.md#r-chunk-function) | ◐<sup>P</sup> · 문서 |
| [CHK-02](categories/08-chunking.md#chk-02) | 한국어 청크 크기를 토큰 기준으로 제어 | G10 | ◐<sup>†</sup> · 문서 | 🔧 · [실측](results.md#r-chunk-function) | 🔧 · [실측](results.md#r-chunk-function) |
| [CHK-03](categories/08-chunking.md#chk-03) | 장문 문서(수백만 자) 전체를 인덱서로 청킹·임베딩 | G10 | ◐ · 문서 | 🔧<sup>†</sup> · 문서 | ◐<sup>P</sup> · 문서 |
| [CHK-04](categories/08-chunking.md#chk-04) | 표·레이아웃을 보존하는 청킹 | G10 | ◐ · [문서+실측](results.md#r-layout) | 🔧 · [실측](results.md#r-layout) | 🔧 · [실측](results.md#r-layout) |

## [데이터 처리 리전](categories/09-data-residency-region.md)

| ID | 요건 | 결정 단계 | AI Search | PG Flexible | HorizonDB |
|---|---|---|---|---|---|
| [REG-01](categories/09-data-residency-region.md#reg-01) | 임베딩 생성을 Korea Central 리전 배포로 제한 | G2 | ◐ · 문서 | ◐ · 문서 | 🔧 · 문서 |
| [REG-02](categories/09-data-residency-region.md#reg-02) | 재정렬(reranker)을 Korea Central에서 처리 | G2 | ◐<sup>†</sup> · 문서 | 🔧<sup>P</sup> · 문서 | 🔧<sup>P</sup> · 문서 |
| [REG-03](categories/09-data-residency-region.md#reg-03) | 문서 레이아웃 추출을 Korea Central에서 처리 | G2 | ✅<sup>†</sup> · 문서 | 🔧 · 문서 | 🔧 · 문서 |
| [REG-04](categories/09-data-residency-region.md#reg-04) | 서비스 자체를 Korea Central에 배포 | G2 | ✅ · [문서+실측](results.md#r-setup) | ✅ · [문서+실측](results.md#r-setup) | ✅ · [문서+실측](results.md#r-setup) |

## [규모·용량](categories/10-scale-capacity.md)

| ID | 요건 | 결정 단계 | AI Search | PG Flexible | HorizonDB |
|---|---|---|---|---|---|
| [CAP-01](categories/10-scale-capacity.md#cap-01) | 1,536차원 float32 100만 청크(원시 6.144 GB)를 상시 온라인 검색 | 규모·비용 | ◐<sup>†</sup> · 문서 | ◐ · 문서 | ◐ · 문서 |
| [CAP-02](categories/10-scale-capacity.md#cap-02) | 테넌트별 작은 인덱스에 간헐적 질의(서버리스) | 규모·비용 | ✅ · [문서+실측](results.md#r-operations) | ◐ · 문서 | ◐ · 문서 |
| [CAP-03](categories/10-scale-capacity.md#cap-03) | 벡터 압축(양자화)으로 저장량 절감 | 규모·비용 | ✅ · [문서+실측](results.md#r-dimension) | ✅ · [문서+실측](results.md#r-dimension) | ✅ · [문서+실측](results.md#r-dimension) |

## [운영·DR](categories/11-operations-dr.md)

| ID | 요건 | 결정 단계 | AI Search | PG Flexible | HorizonDB |
|---|---|---|---|---|---|
| [OPS-01](categories/11-operations-dr.md#ops-01) | 읽기·쓰기 SLA를 충족하는 고가용성 구성 | G11 | ✅<sup>†</sup> · 문서 | ✅ · 문서 | ✅ · 문서 |
| [OPS-02](categories/11-operations-dr.md#ops-02) | 리전 간 DR(자동 복제 또는 셀프서비스 복원) | G11 | 🔧 · 문서 | ✅ · 문서 | ◐ · 문서 |
| [OPS-03](categories/11-operations-dr.md#ops-03) | 고객 관리형 키(CMK)와 지역 중복 백업 동시 사용 | G11 | ◐ · 문서 | ✅ · 문서 | ❌ · 문서 |
| [OPS-04](categories/11-operations-dr.md#ops-04) | 읽기 확장(읽기 노드·복제본 추가) | G11 | ✅ · 문서 | ✅ · [문서+실측](results.md#r-sync) | ✅ · [문서+실측](results.md#r-sync) |
| [OPS-05](categories/11-operations-dr.md#ops-05) | 메이저 버전 in-place 업그레이드 | G11 | ✅<sup>†</sup> · 문서 | ✅ · 문서 | ❌ · [실측](results.md#r-operations) |
| [OPS-06](categories/11-operations-dr.md#ops-06) | 유휴 시간 비용 최소화(자동 정지·재개) | 규모·비용 | ◐ · 문서 | 🔧 · 문서 | 🔧 · [문서+실측](results.md#r-operations) |
| [OPS-07](categories/11-operations-dr.md#ops-07) | VNet 주입·내장 연결 풀러(PgBouncer) | G11 | ❌<sup>†</sup> · [실측](results.md#r-operations) | ✅ · 문서 | ❌ · 문서 |

## [기존 DB 활용 예외](categories/12-existing-db-path.md)

| ID | 요건 | 결정 단계 | AI Search | PG Flexible | HorizonDB |
|---|---|---|---|---|---|
| [DB-01](categories/12-existing-db-path.md#db-01) | 기존 Cosmos DB for NoSQL 문서·파티션 키 유지 | E2 | ❌<sup>†</sup> · 문서 | ❌<sup>†</sup> · 문서 | ❌<sup>†</sup> · 문서 |
| [DB-02](categories/12-existing-db-path.md#db-02) | 기존 MongoDB 호환 앱 유지 | E1 | ❌<sup>†</sup> · 문서 | ❌<sup>†</sup> · 문서 | ❌<sup>†</sup> · 문서 |
| [DB-03](categories/12-existing-db-path.md#db-03) | 기존 SQL Server(T-SQL) 앱 유지 | E1 | ❌<sup>†</sup> · 문서 | ❌<sup>†</sup> · 문서 | ❌<sup>†</sup> · 문서 |
| [DB-04](categories/12-existing-db-path.md#db-04) | 기존 PostgreSQL + pgvector SQL 유지 | G1 | ❌<sup>†</sup> · 문서 | ✅ · [문서+실측](results.md#r-setup) | ✅ · [문서+실측](results.md#r-setup) |

## [AWS에서 이전](categories/13-aws-migration.md)

| ID | 요건 | 결정 단계 | AI Search | PG Flexible | HorizonDB |
|---|---|---|---|---|---|
| [AWS-01](categories/13-aws-migration.md#aws-01) | OpenSearch 쿼리 DSL·플러그인을 수정 없이 그대로 사용 | E3 | ❌<sup>†</sup> · 문서 | ❌<sup>†</sup> · 문서 | ❌<sup>†</sup> · 문서 |
| [AWS-02](categories/13-aws-migration.md#aws-02) | S3 Vectors 벡터 버킷 API와 요청별 과금을 그대로 유지 | E3 | ❌ · 문서 | ❌<sup>†</sup> · 문서 | ❌<sup>†</sup> · 문서 |
| [AWS-03](categories/13-aws-migration.md#aws-03) | Aurora와 같은 공유 스토리지 읽기 노드 구성 유지 | G11 | ❌<sup>†</sup> · 문서 | ◐ · 문서 | ✅ · 문서 |
| [AWS-04](categories/13-aws-migration.md#aws-04) | Aurora Serverless의 ACU 자동 조정과 0 ACU 자동 일시중지를 그대로 유지 | G1 | ◐ · [실측](results.md#r-operations) | ❌ · 문서 | ❌ · [실측](results.md#r-operations) |

## 서비스별 판정 수

| 서비스 | ✅ 지원 | ◐ 부분 지원 | 🔧 대체 구성 | ❌ 미지원 | ❓ 미확인 | ⏳ 추가 확인 필요 |
|---|---|---|---|---|---|---|
| AI Search | 21 | 13 | 7 | 12 | 0 | 0 |
| PG Flexible | 25 | 7 | 13 | 8 | 0 | 0 |
| HorizonDB | 20 | 10 | 12 | 10 | 0 | 1 |

## 서비스별 확인 방법 수

| 서비스 | 문서 | 문서+실측 | 실측 |
|---|---|---|---|
| AI Search | 32 | 19 | 2 |
| PG Flexible | 26 | 21 | 6 |
| HorizonDB | 24 | 20 | 9 |

---

**흐름으로 돌아가기** → [결정 트리](decision-tree.md) · [읽는 법](reading.md)

문서 근거 기준일 2026-12-17 · Azure 측정 2026-12-18~2026-12-20 · [읽는 법](reading.md) · [근거 출처](sources.md)
