<!-- 이 파일은 scripts/build.py 가 data/ 에서 생성합니다. 직접 수정하지 말고 data/ 를 고친 뒤 다시 생성하십시오. -->

# Azure HorizonDB — 요건별 판정

> 공유 스토리지 위에 쓰기 노드(writer)와 읽기 노드(reader)를 구성하고, SQ 압축을 쓰는 DiskANN, pg_textsearch BM25, ai.search를 제공합니다. 운영 사례 수치가 공개되지 않았으므로 기능 요건에 따라 PoC로 확인할 후보로 표시합니다.

- 유형: 공유 스토리지 기반 관계형 DB(PostgreSQL)
- 역할: 신규 비정형 문서 RAG의 비교·결정 트리·PoC 대상입니다.

## 공식 문서의 주요 조건

- 2026-11-17 Microsoft Ignite에서 GA가 발표됐고, 문서의 지원 리전 표에 Korea Central이 있습니다. ([H1](../sources.md#src-h1), [H2](../sources.md#src-h2))
- 공유 스토리지를 쓰는 읽기 노드를 최대 15개까지 둘 수 있습니다. ([H1](../sources.md#src-h1))
- 지원 리전 수가 발표에는 13개, 문서 표에는 15개로 서로 달라 이 가이드는 리전 수를 하나로 정해 쓰지 않습니다. ([H1](../sources.md#src-h1), [H2](../sources.md#src-h2))
- AI Model Management는 2026-12-04 InfoQ 보도에서 public preview로 언급됐습니다. 제3자 보도입니다. ([PRESS-INFOQ](../sources.md#src-press-infoq))

## ❌ 미지원 (10)

| 요건 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|
| [DIM-02 3,072차원 + 원본 float32 정밀도 인덱스 필수](../categories/07-dimensions-embeddings.md#dim-02) | [문서+실측](../results.md#r-dimension) | 문서에 나온 고차원 DiskANN은 구면 양자화(SQ)를 켜야 쓸 수 있습니다. pgvector HNSW는 vector 열에서 2,000차원까지입니다. 따라서 3,072차원을 양자화 없이 원본 float32로 인덱싱하는 경로는 문서에 없습니다. | pgvector HNSW는 vector 열에서 2,000차원까지 인덱싱합니다.<br>고차원을 지원하려면 구면 양자화를 켜야 합니다.<br>문서의 3,072차원 예시도 SQ 인덱스(`sq_bits = 4`)로 만듭니다. |
| [OPS-03 고객 관리형 키(CMK)와 지역 중복 백업 동시 사용](../categories/11-operations-dr.md#ops-03) | 문서 | 별도의 복제와 백업 아키텍처가 필요합니다. | CMK와 지역 중복 백업은 클러스터를 만들 때만 선택할 수 있고, 둘을 함께 켤 수 없습니다. |
| [OPS-05 메이저 버전 in-place 업그레이드](../categories/11-operations-dr.md#ops-05) | [실측](../results.md#r-operations) | 메이저 버전은 클러스터를 만들 때 정합니다. 실제로 PG17 클러스터의 버전을 18로 바꾸는 요청은 변경할 수 없는 속성이라는 오류로 거부됐습니다. 버전을 올리려면 새 클러스터를 만들어 pg_dump와 pg_restore 등으로 데이터를 옮깁니다. | 개요의 제한 표는 in-place 메이저 업그레이드를 지원하지 않는다고 쓰고, 확장 고려사항 문서는 그 기능이 있는 것처럼 설명합니다. 실제 API는 개요와 같게 동작했습니다.<br>마이너 버전은 정기 유지 관리 중 자동으로 올라갑니다.<br>GA 이후 API 버전에서 업그레이드 기능이 추가되면 다시 확인합니다. |
| [OPS-07 VNet 주입·내장 연결 풀러(PgBouncer)](../categories/11-operations-dr.md#ops-07) | 문서 | VNet 주입 대신 프라이빗 엔드포인트(Private Link)로 연결하고, 연결 풀은 앱 쪽 외부 연결 풀러로 둡니다. | VNet 주입과 내장 PgBouncer를 지원하지 않습니다. |
| [DB-01 기존 Cosmos DB for NoSQL 문서·파티션 키 유지](../categories/12-existing-db-path.md#db-01)<sup>†</sup> | 문서 | API와 데이터 모델이 다릅니다. | — |
| [DB-02 기존 MongoDB 호환 앱 유지](../categories/12-existing-db-path.md#db-02)<sup>†</sup> | 문서 | API가 다릅니다. | — |
| [DB-03 기존 SQL Server(T-SQL) 앱 유지](../categories/12-existing-db-path.md#db-03)<sup>†</sup> | 문서 | SQL 방언이 다릅니다. | — |
| [AWS-01 OpenSearch 쿼리 DSL·플러그인을 수정 없이 그대로 사용](../categories/13-aws-migration.md#aws-01)<sup>†</sup> | 문서 | 인터페이스가 다릅니다. | — |
| [AWS-02 S3 Vectors 벡터 버킷 API와 요청별 과금을 그대로 유지](../categories/13-aws-migration.md#aws-02)<sup>†</sup> | 문서 | 검색 기능은 PostgreSQL 저장 경로로 대응하지만 API와 과금 방식은 다릅니다. | — |
| [AWS-04 Aurora Serverless의 ACU 자동 조정과 0 ACU 자동 일시중지를 그대로 유지](../categories/13-aws-migration.md#aws-04) | [실측](../results.md#r-operations) | vCore와 노드 수는 사용자가 정합니다. 문서는 예측 가능한 피크 전에 읽기 노드나 vCore를 늘렸다가 줄이고, 예측할 수 없는 부하에는 여유 용량과 CPU, 연결 수 경보로 대응하라고 안내합니다. 실제 서버의 작업 목록에는 풀의 정지, 시작, 재시작만 있었고 자동 확장이나 자동 일시중지 작업은 없었습니다. 유휴 비용은 풀 정지와 시작 예약으로 줄입니다. | 컴퓨트 설정은 풀 단위로 구성되며, 풀의 모든 노드에 같은 설정이 적용됩니다.<br>읽기 노드 확장은 풀의 노드 수를 늘리는 방식으로 설명됩니다.<br>Fabric HorizonDB(Public Preview)는 자동 일시중지를 제공하지만 Azure HorizonDB와 다른 제품이므로 GA 후 재확인합니다. |

## ⏳ 추가 확인 필요 (1)

| 요건 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|
| [SEC-05 기밀 컴퓨팅(Confidential Compute) 필수](../categories/03-access-control-security.md#sec-05) | 문서 | HorizonDB 문서에는 기밀 컴퓨팅(Confidential Compute)에 대한 설명이 없습니다. GA 직후라 문서가 보강될 수 있으므로 제품팀 확인 전까지 보류합니다. 문서에서 확인한 보안 기능은 저장 데이터 암호화(SMK, CMK)입니다. | 저장 데이터 암호화는 서비스 관리 키(SMK)와 고객 관리 키(CMK, 미리 보기) 두 방식으로 설명됩니다. |

## 🔧 대체 구성 (12)

| 요건 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|
| [KO-01 띄어쓰기·조사가 달라도 같은 문서를 찾는 한국어 키워드 검색](../categories/01-korean-search.md#ko-01) | [실측](../results.md#r-korean) | 한국어 텍스트와 임베딩 벡터는 그대로 저장하고 벡터로 검색할 수 있습니다. 없는 것은 키워드 검색이 한국어를 단어로 나누는 언어 설정(텍스트 검색 구성)이며, pg_textsearch의 text_config에도 korean을 줄 수 없었습니다. 공백과 문장부호로만 나누는 simple 구성 BM25로는 띄어쓰기와 조사가 다른 질의를 찾지 못했습니다. 앱에서 형태소로 나눈 토큰을 simple 구성으로 색인하거나, pg_trgm 유사도와 벡터 검색을 함께 씁니다. | 개요 문서는 pg_textsearch의 CJK 분석기 지원을 언급하지만, 전문 검색 문서는 text_config 예시로 english와 simple만 듭니다. 실제 서버에도 키워드 검색용 한국어 분석 설정(텍스트 검색 구성)은 없었습니다.<br>형태소 분석기와 사용자 사전은 앱에서 운영합니다. |
| [KO-02 기존 분석기(Nori 사전·사용자 사전·품사 규칙)와 같은 토큰열](../categories/01-korean-search.md#ko-02) | [실측](../results.md#r-korean) | Nori 같은 외부 분석기로 만든 토큰열을 공백으로 이어 simple 구성으로 색인하면 DB가 토큰을 다시 나누지 않습니다. 질의도 같은 분석기로 나누어 넣어야 같은 토큰열이 됩니다. | 모든 토큰을 요구하는 질의는 정답을 놓쳤으므로, OR 조건과 순위로 찾도록 질의를 만듭니다.<br>DB 안에 Nori 사전이나 사용자 사전을 둘 수 없으므로 분석기 버전과 사전은 앱에서 관리합니다. |
| [KO-03 사내 업무 동의어 적용](../categories/01-korean-search.md#ko-03) | [실측](../results.md#r-synonym) | HorizonDB에서는 dict_xsyn 확장을 쓸 수 없고 사용자 동의어 파일도 올릴 수 없어, DB 안에서 동의어를 적용할 수 없습니다. 앱에서 질의를 동의어로 확장해 검색합니다. | 동의어 목록의 관리와 배포는 앱 쪽 작업입니다. |
| [SEC-01 원본(SharePoint·ADLS·Blob) 문서 권한을 검색 결과에 상속](../categories/03-access-control-security.md#sec-01)<sup>†</sup> | 문서 | PostgreSQL Flexible과 같이 앱이 원본 권한을 동기화합니다. | — |
| [SYNC-04 메타데이터만 자주 부분 갱신하면서 벡터 비저장(stored:false)으로 디스크 절감](../categories/04-freshness-sync.md#sync-04) | [실측](../results.md#r-sync) | 메타데이터만 UPDATE하면 TOAST에 따로 저장된 벡터는 다시 쓰지 않으므로 벡터 저장량이 늘지 않습니다. 벡터를 저장하지 않는 옵션은 없으며, 디스크를 줄이려면 halfvec으로 저장합니다. | UPDATE마다 새 행 버전이 생기므로 VACUUM이 필요합니다.<br>이번 시험 전체(적재, 인덱스 생성, 갱신)가 PG Flexible보다 오래 걸렸고 단계별 시간은 남기지 않았으므로, 적재, 인덱스 생성, 갱신 시간을 단계별로 나눠 고객 규모로 측정합니다. |
| [HYB-02 기존 점수 정규화·가중합·최소 점수 컷오프 방식 유지](../categories/05-hybrid-ranking.md#hyb-02) | 문서 | BM25 순위와 벡터 순위를 SQL로 직접 결합합니다. | — |
| [CHK-02 한국어 청크 크기를 토큰 기준으로 제어](../categories/08-chunking.md#chk-02) | [실측](../results.md#r-chunk-function) | ai.chunk_step의 chunk_size 단위는 문서에 없고, 실제 서버에서도 파이프라인 단계 정의만 반환해 단위를 확인할 수 없었습니다. 함께 있는 `azure_ai.chunk` 함수는 단어 수에 가깝게 나눴습니다. 임베딩 토큰 기준이 필요하면 앱에서 토큰을 세어 청크를 만듭니다. | ai.chunk_step은 Preview 기능이므로 GA 후 재확인합니다.<br>azure_ai.chunk는 공식 문서에 없는 함수입니다. |
| [CHK-04 표·레이아웃을 보존하는 청킹](../categories/08-chunking.md#chk-04) | [실측](../results.md#r-layout) | 청킹 단계는 원본 열과 메타데이터를 유지하지 않고 표 구조 보존 기능도 없습니다. 앱이 Document Intelligence 레이아웃 모델로 표와 머리글을 추출한 뒤 구역 단위로 청크를 만들어 적재하고, 표를 나눌 때는 청크마다 머리글을 다시 붙입니다. | 청킹 단계는 doc_id, chunk_index, chunk_text를 만듭니다.<br>청킹 단계는 원본 열과 기존 메타데이터를 sink에 유지하지 않습니다.<br>doc_id는 생성된 배치 식별자이며 원본 문서 ID가 아닙니다.<br>미리 보기 기간의 doc_id는 배치 안의 행 번호여서 증분 실행 사이에 반복될 수 있으므로, 영구 키로 쓰지 않습니다.<br>DB에 적재한 뒤의 청크 경계와 머리글 재부착은 측정하지 않았습니다. |
| [REG-01 임베딩 생성을 Korea Central 리전 배포로 제한](../categories/09-data-residency-region.md#reg-01) | 문서 | 기본 임베딩 모델인 text-embedding-3-small을 BYOM 등으로 text-embedding-3-large Standard 배포로 바꿉니다. | text-embedding-3-small은 Korea Central에서 Standard 배포를 제공하지 않습니다.<br>모델 배포 유형 문서는 Standard와 Regional Provisioned를 지정한 geography 안에서 처리하며 같은 geography의 리전 사이에서 처리될 수 있다고 쓰고, 모델 리전 표 문서는 배포 리전에서 처리한다고 씁니다. 두 문서의 표현이 다르므로 한 리전 처리가 계약 조건이면 제품팀에 확인합니다. |
| [REG-02 재정렬(reranker)을 Korea Central에서 처리](../categories/09-data-residency-region.md#reg-02)<sup>P</sup> | 문서 | `ai.rank`는 채팅 모델로도 재정렬할 수 있습니다. 관리형 기본 모델 대신 Korea Central에 Regional Provisioned로 배포한 채팅 모델을 직접 등록해 쓰면, 배포 유형 문서에 따라 국내 geography 안에서 처리됩니다. | Cohere-rerank-v4.0-fast와 pro는 APAC에 Standard와 DataZoneStandard 배포가 없고, Korea Central에서는 GlobalStandard로만 제공됩니다.<br>Cohere 모델을 Azure가 직접 판매하는지(direct from Azure) Marketplace로 판매하는지는 문서마다 서술이 다릅니다.<br>AI Model Management와 AI 함수는 Preview 기능이므로 GA 후 재확인합니다.<br>관리형 기본 재정렬 모델의 배포 유형과 처리 리전은 문서에 없습니다.<br>모델 리전 표에서 Korea Central의 Regional Provisioned 제공 모델을 배포 전에 확인합니다. Provisioned 배포는 예약 용량 비용이 듭니다.<br>모델 배포 유형 문서는 Standard와 Regional Provisioned를 지정한 geography 안에서 처리하며 같은 geography의 리전 사이에서 처리될 수 있다고 쓰고, 모델 리전 표 문서는 배포 리전에서 처리한다고 씁니다. 두 문서의 표현이 다르므로 한 리전 처리가 계약 조건이면 제품팀에 확인합니다.<br>채팅 모델 재정렬의 품질은 측정하지 않았습니다. |
| [REG-03 문서 레이아웃 추출을 Korea Central에서 처리](../categories/09-data-residency-region.md#reg-03) | 문서 | HorizonDB에는 레이아웃 추출 기능이 없고 파이프라인 소스는 테이블입니다. 앱이 Korea Central에 만든 Document Intelligence 리소스로 추출한 결과를 스테이징 테이블에 적재합니다. 문서에 따르면 입력 데이터는 리소스를 만든 리전에서 처리됩니다. | 파이프라인 소스는 HorizonDB 테이블이며, 외부 원본은 스테이징 테이블에 먼저 적재해야 합니다.<br>분석 입력과 결과는 분석이 끝난 뒤 24시간 동안 보관됩니다. |
| [OPS-06 유휴 시간 비용 최소화(자동 정지·재개)](../categories/11-operations-dr.md#ops-06) | [문서+실측](../results.md#r-operations) | 풀을 정지하면 컴퓨트가 할당 해제되어 정지 중에는 컴퓨트 요금이 없습니다. 업무 시간이 고정되어 있다면 풀의 정지와 시작을 예약합니다. 정지와 시작은 풀 단위 작업이며 클러스터 단위 정지는 없습니다. | 정지와 시작은 ARM의 풀 작업으로 실행하며, 측정에서는 정지와 시작에 각각 약 4분이 걸렸습니다.<br>Fabric HorizonDB(Public Preview)의 자동 일시중지는 다른 제품의 기능이므로 GA 후 재확인합니다. |

## ◐ 부분 지원 (10)

| 요건 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|
| [SEC-02 '전체 허용 후 특정 사용자·그룹 제외'(Deny) 규칙 유지](../categories/03-access-control-security.md#sec-02) | 문서 | 행 수준 보안(RLS) 정책은 행 소유나 테넌트 경계에 따른 접근 제어 수단으로 문서화되어 있습니다. DiskANN 고급 필터는 같은 테이블의 조건을 인덱스 탐색 중에 평가하지만, 다른 테이블과의 조인은 벡터 검색이 끝난 뒤 평가합니다. 따라서 거부 규칙이 권한 테이블 조인에 의존하면 제한이 있습니다. RLS와 DiskANN을 함께 쓸 때의 동작은 문서에 없습니다. | 문서는 행 소유, 테넌트 경계, 분류 데이터 접근을 기준으로 행 수준 보안 정책을 정의하라고 권장합니다.<br>DiskANN 고급 필터는 조건을 인덱스 탐색 안에서 평가합니다.<br>필터 조건은 인덱스된 벡터와 같은 테이블의 열을 참조해야 합니다. 조인은 벡터 검색이 끝난 뒤 평가됩니다. |
| [SEC-03 트랜잭션·행 수준 보안(RLS)을 벡터 검색과 같은 DB에서 적용](../categories/03-access-control-security.md#sec-03) | [문서+실측](../results.md#r-rls) | 같은 PostgreSQL 트랜잭션과 RLS를 사용합니다. 6행 표본에서는 RLS와 DiskANN을 함께 써도 결과가 맞았지만, 조건에 맞는 문서가 적은 규모 있는 데이터에서는 확인하지 않았습니다. | RLS나 보안 배리어 뷰를 쓸 때 DiskANN 인덱스 안의 필터링이 유지되는지는 문서에 없습니다.<br>ai.search()가 반환하는 ctid는 물리 행 위치입니다. 같은 SQL 문 안에서 원본 테이블의 ctid와 조인하고, 앱에는 기본키를 반환합니다. ctid를 저장해 두었다가 나중에 조인하지 않습니다. |
| [ALG-05 조건에 맞는 문서가 0.1~1%인 필터에서 k건 확보](../categories/06-vector-algorithms-filters.md#alg-05) | [문서+실측](../results.md#r-filter) | 같은 테이블의 조건은 DiskANN이 인덱스를 탐색하는 중에 처리합니다. | 조인한 권한 테이블의 조건은 인덱스 안에서 처리된다고 가정하지 않습니다. 이 내용은 '조인·RLS 권한 조건을 벡터 탐색 중에 처리' 요건에서 다룹니다.<br>문서에는 플래너가 자동으로 쓴다는 설명과 `SET diskann.enable_filter_hook`을 켜라는 안내가 함께 있습니다.<br>실측에서 이 설정의 기본값은 켜져 있었고, 켠 상태에서는 같은 테이블 조건의 결과가 설정을 끈 경우보다 정확 검색과 덜 겹쳤습니다. |
| [ALG-06 조인·RLS 권한 조건을 벡터 탐색 중에 처리](../categories/06-vector-algorithms-filters.md#alg-06) | [문서+실측](../results.md#r-rls) | DiskANN 고급 필터는 같은 테이블의 조건을 인덱스 탐색 중에 평가하고, 조인 조건은 벡터 검색이 끝난 뒤 평가합니다. 행 수준 보안(RLS)은 문서에 나오지만, DiskANN 탐색과 함께 쓸 때의 평가 순서는 문서에 없습니다. 실측에서 RLS를 건 테이블을 DiskANN 인덱스로 검색한 결과는 정답과 같았지만, 실행 계획만으로는 RLS 조건이 탐색 중에 평가되는지 알 수 없었습니다. 권한 표를 조인한 조건은 규모를 키운 실측에서, 같은 테이블 조건에 `diskann.enable_filter_hook` 기본값을 쓴 경우보다 정확 검색과 더 많이 겹쳤습니다. 조건에 맞는 문서가 적은 RLS에서 결과가 모자라는지는 규모 있는 데이터로 측정해야 합니다. | DiskANN 필터 조건은 인덱스된 벡터와 같은 테이블의 컬럼을 참조해야 합니다.<br>조인은 벡터 검색이 끝난 뒤 평가됩니다.<br>행 수준 보안은 PostgreSQL RLS 정책으로 정의하라고 안내합니다. |
| [DIM-03 임베딩 차원 축소(MRL) 사용](../categories/07-dimensions-embeddings.md#dim-03) | 문서 | ai.embed()는 dimensions 인자로 원하는 차원을 지정할 수 있습니다. 이 값은 모델이 지원할 때만 적용되며, 문서에 나온 임베딩 모델은 3종입니다. MRL이라는 용어나 모델별 차원 축소 지원 여부는 문서에 없습니다. | 요청 차원은 모델이 지원할 때만 적용됩니다.<br>ai.embed() 문서에 나온 임베딩 모델은 text-embedding-3-small, text-embedding-3-large, text-embedding-ada-002입니다.<br>저장 임베딩과 질의 임베딩은 같은 모델과 차원을 써야 합니다. |
| [CHK-01 관리형 청킹(문장 경계·토큰 길이·overlap)](../categories/08-chunking.md#chk-01)<sup>P</sup> | 문서 | ai.chunk_step()은 긴 텍스트 열을 서로 겹치는 청크로 나누는 관리형 파이프라인 단계입니다. 크기와 겹침은 `chunk_size`와 `overlap` 인자로 정합니다. 문장 경계나 토큰 단위를 지정하는 옵션은 문서에 나오지 않습니다. | 청킹은 긴 텍스트 열을 겹치는 청크로 나누는 파이프라인 단계입니다.<br>청킹 단계는 동기 AI 함수가 아니라 파이프라인 전용입니다.<br>청킹 방식은 method 인자로 정하며, 기본값은 'recursive'입니다.<br>overlap 기본값은 64입니다.<br>실제 서버에는 공식 함수 목록에 없는 `azure_ai.chunk`도 있었고 PG Flexible과 같은 방식으로 청크를 나눴습니다(확인 결과의 DB 안의 청킹 함수). |
| [CHK-03 장문 문서(수백만 자) 전체를 인덱서로 청킹·임베딩](../categories/08-chunking.md#chk-03)<sup>P</sup> | 문서 | 파이프라인 청킹은 긴 텍스트 열에 적용되지만, 소스로는 HorizonDB 테이블만 쓸 수 있습니다. Blob 같은 외부 원본은 스테이징 테이블에 먼저 적재해야 하며, 이 제한은 미리 보기 기간의 제한 목록에 있습니다. 원본 PDF를 그대로 넣는 경로는 문서에 없습니다. | 파이프라인 소스는 HorizonDB 테이블입니다.<br>외부 원본은 스테이징 테이블에 먼저 적재해야 합니다.<br>이 제한은 미리 보기 기간의 제한 목록에 있습니다. |
| [CAP-01 1,536차원 float32 100만 청크(원시 6.144 GB)를 상시 온라인 검색](../categories/10-scale-capacity.md#cap-01) | 문서 | pgvector HNSW의 한도는 2,000차원이므로 1,536차원을 인덱싱할 수 있고, DiskANN 문서는 수백만 벡터 규모를 설명합니다. 그러나 노드 메모리는 vCore당 8 GB라는 것만 명시되어 있습니다. 청크 100만 개를 압축 없이 HNSW로 둘 때의 메모리와 처리량은 실측이 필요합니다. | HNSW는 vector 열 기준 2,000차원까지 인덱싱합니다.<br>컴퓨트 노드는 vCore당 메모리 8 GB와 로컬 NVMe SSD 캐시 32 GB를 제공합니다.<br>DiskANN은 수백만 벡터까지 확장된다고 설명합니다. |
| [CAP-02 테넌트별 작은 인덱스에 간헐적 질의(서버리스)](../categories/10-scale-capacity.md#cap-02) | 문서 | 스토리지는 사용한 만큼만 과금되지만 컴퓨트는 Provisioned Compute(코어 시간) 기준으로 과금됩니다. 테넌트별 소형 인덱스를 사용량 기반 컴퓨트로 운영하는 방식은 문서에 없으므로, 저장 비용 측면만 부분적으로 충족합니다. | 컴퓨트는 Provisioned Compute(코어 시간) 기준으로 과금됩니다.<br>스토리지는 사용한 만큼만 과금됩니다. |
| [OPS-02 리전 간 DR(자동 복제 또는 셀프서비스 복원)](../categories/11-operations-dr.md#ops-02) | 문서 | 지역 중복 백업을 사용합니다. | 다른 리전에 읽기 노드를 둘 수 없습니다.<br>지역 중복 백업은 CMK와 함께 켤 수 없습니다. 이 제약은 고객 관리형 키와 지역 중복 백업 동시 사용 요건에서 다룹니다. |

## ✅ 지원 (20)

| 요건 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|
| [ID-01 품번·조항 번호의 정확 일치 검색](../categories/02-identifier-exact-match.md#id-01)<sup>†</sup> | [문서+실측](../results.md#r-identifier) | PostgreSQL Flexible과 같이 식별자를 별도 열에 보관하고 '='로 조회합니다. | — |
| [SEC-04 앱 보안 필터(그룹 문자열 필터)로 권한 제한](../categories/03-access-control-security.md#sec-04) | [문서+실측](../results.md#r-filter) | 요청자 그룹은 서버가 정합니다. 같은 테이블의 조건이면 DiskANN이 탐색 중에 처리합니다. 조인 조건은 '조인·RLS 권한 조건을 벡터 탐색 중에 처리' 요건을 참조합니다. | — |
| [SYNC-01 원본 커밋을 즉시 검색 결과에 반영](../categories/04-freshness-sync.md#sync-01) | [문서+실측](../results.md#r-sync) | 같은 PostgreSQL 트랜잭션으로 커밋하고, 커밋 직후 조회는 쓰기 엔드포인트로 보냅니다. 읽기 노드에서는 커밋 직후 잠시 이전 값이 보일 수 있습니다. | 실측에서 읽기 엔드포인트는 커밋 직후 30회 모두 이전 값을 반환했고, 새 값이 보이기까지 중앙값 0.14초가 걸렸습니다. 부하 없이 관측한 값이며 지연 시간을 보장하지 않습니다. |
| [SYNC-02 검색 사본 갱신 전에도 권한 회수 즉시 적용](../categories/04-freshness-sync.md#sync-02) | [문서+실측](../results.md#r-sync) | 쓰기 엔드포인트에서 커밋 뒤 새 스냅샷으로 조회하면 같은 DB의 권한 조건이 바로 적용됩니다. 읽기 노드는 커밋 직후 이전 값을 보였으므로, 권한 회수 직후의 조회는 쓰기 엔드포인트로 보내거나 최신 권한을 다시 확인합니다. RLS와 DiskANN을 함께 쓸 때의 제약은 '전체 허용 후 특정 사용자·그룹 제외 규칙 유지' 요건을 참조합니다. | 실측에서 읽기 엔드포인트는 커밋 직후 30회 모두 이전 값을 반환했고, 새 값이 보이기까지 중앙값 0.14초가 걸렸습니다. 부하 없이 관측한 값이며 지연 시간을 보장하지 않습니다. |
| [SYNC-03 청크 수 감소·원본 삭제 시 구버전 청크 잔존 0건](../categories/04-freshness-sync.md#sync-03)<sup>†</sup> | [문서+실측](../results.md#r-sync) | PostgreSQL Flexible과 같습니다. | — |
| [HYB-01 같은 저장소 안에서 BM25로 키워드 순위를 매기는 하이브리드 검색](../categories/05-hybrid-ranking.md#hyb-01) | [문서+실측](../results.md#r-rerank) | pg_textsearch의 BM25 순위와 벡터 순위를 SQL에서 RRF로 합칩니다. 이 방식은 실측으로 동작을 확인했습니다. 함수 하나로 하이브리드 검색을 실행하는 `ai.search`는 문서로만 확인했고 시험하지 않았습니다. | 키워드 검색용 한국어 분석 설정이 없어 한국어 키워드 쪽에는 KO-01의 제약이 적용됩니다.<br>ai.search가 의존하는 모델의 이름과 추가 비용도 확인이 필요합니다.<br>영문 확장 버전 표에는 pg_textsearch 1.5.1로, 번역본에는 1.3.1로 적혀 있습니다. |
| [HYB-03 관리형 재정렬(reranker)로 상위 결과 순위 개선](../categories/05-hybrid-ranking.md#hyb-03) | 문서 | AI Model Management가 기본으로 제공하는 리랭커(Cohere-rerank-v4.0-fast)나 다른 모델로 바꾼 리랭커를 사용합니다. | Cohere-rerank-v4.0-fast는 Korea Central에서 GlobalStandard 배포로만 제공됩니다.<br>AI Model Management를 public preview로 보도한 제3자 기사가 있으므로, 정식 출시(GA) 범위는 확인이 필요합니다. |
| [HYB-04 구절(phrase)·퍼지(오타) 검색](../categories/05-hybrid-ranking.md#hyb-04) | [실측](../results.md#r-phrase) | PostgreSQL 기본 전문 검색의 구절 질의(`phraseto_tsquery`, `websearch_to_tsquery`)는 어순을 지켜 동작했고, 오타는 pg_trgm 유사도로 찾았습니다. pg_textsearch BM25 자체는 구절과 오타를 처리하지 않았으므로, 이 기능은 기본 전문 검색과 pg_trgm으로 구성합니다. | 개요 문서는 pg_textsearch가 퍼지 검색과 구절 근접 검색을 제공한다고 쓰고, 전문 검색 문서는 둘 다 지원하지 않는다고 씁니다. 실제 서버는 전문 검색 문서와 같게 동작했습니다.<br>BM25 순위와 구절 조건을 함께 쓰려면 SQL로 결합합니다.<br>품번처럼 한 글자 차이가 다른 대상을 뜻하는 값은 오타 허용이 아니라 정확 일치로 찾습니다. |
| [HYB-05 같은 저장소 안에서 키워드와 벡터 하이브리드 검색](../categories/05-hybrid-ranking.md#hyb-05) | [문서+실측](../results.md#r-rerank) | pg_textsearch의 BM25 순위나 pg_trgm 글자 유사도와 벡터 순위를 SQL에서 RRF로 합칩니다. 함수 하나로 하이브리드 검색을 실행하는 `ai.search`도 문서에 있지만 시험하지 않았습니다. | 한국어 키워드 쪽에는 KO-01의 제약(키워드 검색용 한국어 분석 설정 없음)이 그대로 적용됩니다. |
| [ALG-01 정확 검색(전수, exact kNN)](../categories/06-vector-algorithms-filters.md#alg-01) | [문서+실측](../results.md#r-filter) | PG Flexible과 같은 SQL로 정확 검색을 합니다. | — |
| [ALG-02 HNSW 인덱스 지정](../categories/06-vector-algorithms-filters.md#alg-02) | [문서+실측](../results.md#r-filter) | pgvector의 HNSW 인덱스를 사용합니다. | — |
| [ALG-03 IVFFlat 계열 인덱스(lists·probes)](../categories/06-vector-algorithms-filters.md#alg-03) | 문서 | 실제 서버의 확장 버전과 실행 계획을 확인한 뒤 같은 DDL을 실행합니다. | 실제 서버의 pgvector 버전과 실행 계획을 먼저 확인해야 합니다. |
| [ALG-04 DiskANN 알고리즘 지정(메모리 예산 내 대용량)](../categories/06-vector-algorithms-filters.md#alg-04) | [문서+실측](../results.md#r-dimension) | 구면 양자화(SQ)를 쓰는 DiskANN을 사용하며, 압축 정도는 `sq_bits`로 정합니다. | PG Flexible과는 양자화 방식과 매개변수가 다릅니다. |
| [DIM-01 3,072차원 벡터 인덱싱(정밀도 변경 허용)](../categories/07-dimensions-embeddings.md#dim-01) | [문서+실측](../results.md#r-dimension) | DiskANN에서 `sq_bits=4`로 최대 4,000차원, `sq_bits=1`로 최대 16,000차원까지 인덱싱합니다. | 양자화와 거리 연산자 때문에 생기는 손실은 같은 원본 벡터를 기준으로 측정합니다. |
| [REG-04 서비스 자체를 Korea Central에 배포](../categories/09-data-residency-region.md#reg-04) | [문서+실측](../results.md#r-setup) | Korea Central에 배포합니다. | — |
| [CAP-03 벡터 압축(양자화)으로 저장량 절감](../categories/10-scale-capacity.md#cap-03) | [문서+실측](../results.md#r-dimension) | DiskANN의 spherical quantization(sq_bits)을 비교합니다. | — |
| [OPS-01 읽기·쓰기 SLA를 충족하는 고가용성 구성](../categories/11-operations-dr.md#ops-01) | 문서 | 쓰기 노드와 읽기 노드로 구성하고, HA 노드의 컴퓨트 비용을 반영합니다. | Learn 본문에서 공식 SLA % 수치를 찾지 못했습니다. |
| [OPS-04 읽기 확장(읽기 노드·복제본 추가)](../categories/11-operations-dr.md#ops-04) | [문서+실측](../results.md#r-sync) | 공유 스토리지 위에 읽기 노드를 최대 15개까지 추가합니다. 읽기 엔드포인트가 하나인 구성을 기준으로 설계합니다. | 같은 문서 페이지에 다중 read pool 설명과 미지원 표기가 함께 나옵니다. |
| [DB-04 기존 PostgreSQL + pgvector SQL 유지](../categories/12-existing-db-path.md#db-04) | [문서+실측](../results.md#r-setup) | 실제 확장 버전과 실행 계획을 확인한 뒤 SQL을 재생합니다. | — |
| [AWS-03 Aurora와 같은 공유 스토리지 읽기 노드 구성 유지](../categories/13-aws-migration.md#aws-03) | 문서 | 공유 스토리지 위에 쓰기 노드와 최대 15개의 읽기 노드를 두는 구성을 사용합니다. | — |

---

**흐름으로 돌아가기** → [결정 트리](../decision-tree.md) · [읽는 법](../reading.md)

문서 근거 기준일 2026-12-17 · Azure 측정 2026-12-18~2026-12-20 · [읽는 법](../reading.md) · [근거 출처](../sources.md)
