<!-- 이 파일은 scripts/build.py 가 data/ 에서 생성합니다. 직접 수정하지 말고 data/ 를 고친 뒤 다시 생성하십시오. -->

# Azure Database for PostgreSQL Flexible Server — 요건별 판정

> pgvector(HNSW, IVFFlat)와 pg_diskann을 같은 DB의 트랜잭션, RLS와 함께 씁니다.

- 유형: 관계형 DB(PostgreSQL)
- 역할: 신규 비정형 문서 RAG의 비교·결정 트리·PoC 대상입니다.

## 공식 문서의 주요 조건

- PostgreSQL 17과 18 기준 공식 확장 목록의 버전은 vector 0.8.7, pg_diskann 0.6.6, azure_ai 2.5.6입니다. ([P1](../sources.md#src-p1))
- pg_diskann은 2025-05-19에 GA로 발표됐습니다. PQ는 Preview입니다. ([P2](../sources.md#src-p2), [P3](../sources.md#src-p3))
- 주 서버에 직접 연결하는 읽기 복제본은 최대 5개입니다. PostgreSQL 14 이상에서는 계단식 복제로 총 30개까지 둘 수 있습니다. ([P11](../sources.md#src-p11))

## ❌ 미지원 (8)

| 요건 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|
| [HYB-01 같은 저장소 안에서 BM25로 키워드 순위를 매기는 하이브리드 검색](../categories/05-hybrid-ranking.md#hyb-01) | [실측](../results.md#r-setup) | 키워드와 벡터 하이브리드는 HYB-05 방식으로 되지만, 키워드 순위를 BM25로 매기는 확장(pg_textsearch)은 만들 수 없습니다. 이 확장은 공식 확장 목록에 없고, 실제 서버(PG17, PG18)의 `azure.extensions` 허용 값 78개에도 없었습니다. Microsoft 문서에 Flexible Server의 BM25 지원 여부를 직접 밝힌 문장은 없고, Ignite 2026 발표의 주요 확장 목록에도 없었습니다. | ts_rank와 pg_trgm 유사도는 BM25가 아니므로 이 요건의 대안으로 보지 않습니다. 키워드 순위가 BM25가 아니어도 되면 HYB-05를 봅니다. |
| [DIM-02 3,072차원 + 원본 float32 정밀도 인덱스 필수](../categories/07-dimensions-embeddings.md#dim-02) | [문서+실측](../results.md#r-dimension) | 문서상 pgvector의 HNSW와 IVFFlat은 2,000차원까지입니다. pg_diskann은 차원 수 16,000까지 지원하지만, Product Quantization(Preview)을 켜는 경우에 한합니다. 3,072차원을 원본 float32 정밀도로 인덱싱하는 경로는 문서에 없습니다. | 실측에서 PQ를 쓰지 않은 pg_diskann 인덱스는 `vector(3072)` 열에 만들어지지 않았고, 차원 한도 오류가 났습니다. |
| [DB-01 기존 Cosmos DB for NoSQL 문서·파티션 키 유지](../categories/12-existing-db-path.md#db-01)<sup>†</sup> | 문서 | API와 데이터 모델이 다릅니다. | — |
| [DB-02 기존 MongoDB 호환 앱 유지](../categories/12-existing-db-path.md#db-02)<sup>†</sup> | 문서 | API가 다릅니다. | — |
| [DB-03 기존 SQL Server(T-SQL) 앱 유지](../categories/12-existing-db-path.md#db-03)<sup>†</sup> | 문서 | SQL 방언이 다릅니다. | — |
| [AWS-01 OpenSearch 쿼리 DSL·플러그인을 수정 없이 그대로 사용](../categories/13-aws-migration.md#aws-01)<sup>†</sup> | 문서 | 인터페이스가 다릅니다. | — |
| [AWS-02 S3 Vectors 벡터 버킷 API와 요청별 과금을 그대로 유지](../categories/13-aws-migration.md#aws-02)<sup>†</sup> | 문서 | 검색 기능은 PostgreSQL 저장 경로로 대응하지만 API와 과금 방식은 다릅니다. | — |
| [AWS-04 Aurora Serverless의 ACU 자동 조정과 0 ACU 자동 일시중지를 그대로 유지](../categories/13-aws-migration.md#aws-04) | 문서 | 업무 시간이 고정된 개발 DB라면 명시적 정지와 시작으로 대신할 수 있는지 검토합니다. 이 방식은 유휴 시간 비용 최소화 요건에서 다룹니다. | 예약 정지는 워크로드에 따른 용량 조정이나 자동 재개가 아닙니다. |

## 🔧 대체 구성 (13)

| 요건 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|
| [KO-01 띄어쓰기·조사가 달라도 같은 문서를 찾는 한국어 키워드 검색](../categories/01-korean-search.md#ko-01) | [문서+실측](../results.md#r-korean) | 외부에서 형태소를 분석한 결과를 공백과 문장부호로만 나누는 simple 구성과 GIN 인덱스로 색인합니다. ts_debug로 토큰이 다시 나뉘지 않는지 확인합니다. pg_trgm은 글자 유사도를 비교하는 대조군으로만 씁니다. | PG17 공식 확장 목록에서는 pgroonga, pg_bigm, textsearch_ko, pg_textsearch를 찾지 못했습니다.<br>실제 서버에서는 사용 가능한 확장 목록에 pg_textsearch가 보였습니다. 그러나 azure.extensions 허용 값에 없어 CREATE EXTENSION이 거부되었습니다.<br>문서와 질의 양쪽에 같은 분석기와 사전 버전을 기록해야 합니다. |
| [KO-02 기존 분석기(Nori 사전·사용자 사전·품사 규칙)와 같은 토큰열](../categories/01-korean-search.md#ko-02) | [문서+실측](../results.md#r-korean) | 외부 분석 결과를 simple 구성으로 색인하고, ts_debug로 토큰이 다시 나뉘지 않는지 확인합니다. 문서와 질의 양쪽에 사전 버전을 기록합니다. | 공식 확장 목록에서 한국어 형태소 분석 확장을 찾지 못했습니다. |
| [KO-03 사내 업무 동의어 적용](../categories/01-korean-search.md#ko-03) | [실측](../results.md#r-synonym) | 앱이 질의에 동의어를 덧붙이는 방식으로 적용합니다. DB 안의 동의어 사전(synonym 템플릿, dict_xsyn)은 서버의 $SHAREDIR/tsearch_data에 사전 파일이 있어야 합니다. 관리형 서버에서는 superuser를 Microsoft만 가지며, 실제 서버에서도 사용자 동의어 파일이 없다는 오류로 사전을 만들 수 없었습니다. dict_xsyn 확장은 만들 수 있었지만 내장 예제 규칙만 쓸 수 있었습니다. | 여러 단어로 이루어진 구절 동의어는 synonym 사전이 아니라 thesaurus 사전을 써야 합니다.<br>앱에서 질의를 동의어로 확장하면 같은 단어를 가진 다른 의도의 문서도 함께 올라올 수 있으므로 순위를 확인해야 합니다. |
| [SEC-01 원본(SharePoint·ADLS·Blob) 문서 권한을 검색 결과에 상속](../categories/03-access-control-security.md#sec-01)<sup>†</sup> | 문서 | 수집 앱이 원본 권한을 권한 열이나 권한 테이블로 동기화하고, RLS 또는 쿼리 조건으로 적용합니다. | 원본 권한 변경을 DB에 반영하는 동기화는 앱이 책임집니다. |
| [SYNC-04 메타데이터만 자주 부분 갱신하면서 벡터 비저장(stored:false)으로 디스크 절감](../categories/04-freshness-sync.md#sync-04) | [실측](../results.md#r-sync) | 메타데이터만 UPDATE하면 TOAST에 따로 저장된 벡터는 다시 쓰지 않으므로 벡터 저장량이 늘지 않습니다. 벡터를 저장하지 않는 옵션은 없으며, 디스크를 줄이려면 halfvec으로 저장해 벡터 크기를 절반으로 줄입니다. | UPDATE마다 힙에 새 행 버전이 생기므로 VACUUM이 필요합니다.<br>halfvec은 정밀도가 낮아지므로 고객 데이터로 재현율을 확인합니다. |
| [HYB-02 기존 점수 정규화·가중합·최소 점수 컷오프 방식 유지](../categories/05-hybrid-ranking.md#hyb-02)<sup>†</sup> | 문서 | 결합식을 앱이나 SQL에서 직접 구현합니다. | — |
| [DIM-01 3,072차원 벡터 인덱싱(정밀도 변경 허용)](../categories/07-dimensions-embeddings.md#dim-01) | [문서+실측](../results.md#r-dimension) | 원본은 vector 타입으로 두고 halfvec으로 변환하는 식 인덱스를 만듭니다. halfvec 인덱스는 차원 수 4,000까지 인덱싱할 수 있습니다. Preview를 허용한다면 pg_diskann PQ도 쓸 수 있습니다. | vector 타입의 HNSW와 IVFFlat 인덱스는 2,000차원까지입니다.<br>pg_diskann PQ(최대 16,000차원)는 Preview입니다. |
| [CHK-02 한국어 청크 크기를 토큰 기준으로 제어](../categories/08-chunking.md#chk-02) | [실측](../results.md#r-chunk-function) | `azure_ai.chunk`의 chunk_size는 문자 수나 cl100k 토큰 수가 아니라 단어 수에 가깝게 동작했습니다. 임베딩 모델의 토큰 수로 크기를 정하려면 앱에서 토크나이저로 토큰을 세어 청크를 만듭니다. | 이 가이드의 한국어 표본에서는 cl100k 기준 약 1자가 1토큰이었으므로, 문자 수로 정한 크기를 토큰 한도로 바로 옮기지 않습니다.<br>정확한 크기 단위는 문서에 없고 측정으로도 확정하지 못했습니다. |
| [CHK-03 장문 문서(수백만 자) 전체를 인덱서로 청킹·임베딩](../categories/08-chunking.md#chk-03)<sup>†</sup> | 문서 | DB가 원본 파일을 직접 수집하지 않으므로, 앱의 수집 파이프라인에서 텍스트를 추출하고 청킹과 임베딩을 한 뒤 적재합니다. 임베딩은 앱에서 호출하거나 `azure_openai.create_embeddings`로 DB 안에서 호출할 수 있습니다. | 임베딩 입력 한도를 넘지 않도록 앱에서 청크 크기를 토큰으로 맞춥니다.<br>수백만 자 문서의 처리 시간과 재시도는 앱에서 설계합니다. |
| [CHK-04 표·레이아웃을 보존하는 청킹](../categories/08-chunking.md#chk-04) | [실측](../results.md#r-layout) | DB에는 레이아웃 추출 기능이 없으므로, 앱이 Document Intelligence 레이아웃 모델로 표와 머리글을 추출한 뒤 구역 단위로 청크를 만들어 적재합니다. 표를 행 묶음으로 나눌 때는 청크마다 머리글을 다시 붙입니다. | 청크 경계가 표 안에 생기면 머리글이 첫 청크에만 남으므로, 머리글 재부착은 앱에서 처리합니다.<br>DB에 적재한 뒤의 청크 경계와 머리글 재부착은 측정하지 않았습니다. |
| [REG-02 재정렬(reranker)을 Korea Central에서 처리](../categories/09-data-residency-region.md#reg-02)<sup>P</sup> | 문서 | `azure_ai.rank`는 기본 cross-encoder 외에 GPT 같은 채팅 모델로도 재정렬할 수 있습니다. Korea Central에 Regional Provisioned 방식으로 배포한 채팅 모델을 연결하면 배포 유형 문서에 따라 국내 geography 안에서 처리됩니다. | `azure_ai`의 AI 함수는 Preview 기능이므로 GA 후 재확인합니다.<br>기본 모델 Cohere-rerank-v3.5의 Korea Central 가용성은 문서에 없고, Cohere-rerank-v4.0은 Korea Central에서 Global Standard로만 제공됩니다.<br>모델 리전 표에서 Korea Central의 Regional Provisioned 제공 모델을 배포 전에 확인합니다. Provisioned 배포는 예약 용량 비용이 듭니다.<br>모델 배포 유형 문서는 Standard와 Regional Provisioned를 지정한 geography 안에서 처리하며 같은 geography의 리전 사이에서 처리될 수 있다고 쓰고, 모델 리전 표 문서는 배포 리전에서 처리한다고 씁니다. 두 문서의 표현이 다르므로 한 리전 처리가 계약 조건이면 제품팀에 확인합니다.<br>채팅 모델 재정렬의 품질은 측정하지 않았습니다. |
| [REG-03 문서 레이아웃 추출을 Korea Central에서 처리](../categories/09-data-residency-region.md#reg-03) | 문서 | DB에는 레이아웃 추출 기능이 없으므로 앱이 Korea Central에 만든 Document Intelligence 리소스를 호출합니다. 문서에 따르면 입력 데이터는 리소스를 만든 리전에서 처리되고, 임시 저장도 같은 리전의 스토리지에서 이뤄집니다. | 분석 입력과 결과는 분석이 끝난 뒤 24시간 동안 보관되며, 더 일찍 지우려면 삭제 API를 호출합니다.<br>Korea Central을 적은 Document Intelligence 정적 리전 표는 찾지 못했으므로 리소스 생성 가능 여부를 배포 전에 확인합니다. |
| [OPS-06 유휴 시간 비용 최소화(자동 정지·재개)](../categories/11-operations-dr.md#ops-06) | 문서 | 업무 시간이 고정된 개발 DB라면 정지와 시작을 예약해 둡니다. | 정지는 사용자가 직접 실행하는 작업이며, 시작하지 않으면 7일 후 자동으로 시작됩니다. 요청이 들어올 때 자동으로 재개되는 방식이 아닙니다. |

## ◐ 부분 지원 (7)

| 요건 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|
| [SEC-05 기밀 컴퓨팅(Confidential Compute) 필수](../categories/03-access-control-security.md#sec-05) | 문서 | Azure 기밀 컴퓨팅 문서에서 지원 프로세서, 지원 리전, 기능 제한을 확인했습니다. 기밀 컴퓨팅은 제공되지만 리전과 일부 기능에 제한이 있습니다. | 프로세서는 AMD SEV-SNP만 지원되며 Intel TDX는 지원되지 않습니다.<br>문서는 기밀 컴퓨팅을 UAE North와 West Europe 리전에서만 제공한다고 명시합니다. 한국 중부 리전은 이 목록에 없습니다.<br>문서의 비교표는 원격 증명(Remote attestation)을 기밀 컴퓨팅 VM은 Yes, 이 서비스는 No로 표기합니다.<br>기밀 컴퓨팅이 아닌 버전에서 기밀 버전으로 특정 시점 복원(PITR)을 할 수 없습니다. |
| [ALG-06 조인·RLS 권한 조건을 벡터 탐색 중에 처리](../categories/06-vector-algorithms-filters.md#alg-06) | [문서+실측](../results.md#r-rls) | pgvector 0.8.7 README에 따르면 근사 인덱스에서는 필터가 인덱스 탐색이 끝난 뒤 적용됩니다. PostgreSQL 행 수준 보안(RLS)은 사용자별로 반환할 행을 제한합니다. DiskANN 인덱스와 RLS를 함께 쓴 실측에서 RLS 조건은 실행 계획에 Filter로 표시됐지만, 이것만으로는 인덱스 탐색 중에 평가되는지 알 수 없었습니다. 권한 표를 조인한 조건은 반복 탐색(strict_order)을 켠 HNSW에서 같은 테이블 조건과 같은 결과였습니다. | pgvector에서 근사 인덱스를 쓸 때 WHERE 필터는 인덱스 스캔 후에 적용됩니다.<br>0.8.0부터는 반복 탐색(iterative index scan)을 켜면 필터 뒤 결과가 모자랄 때 인덱스를 더 탐색합니다.<br>RLS 정책은 일반 질의가 반환할 행을 사용자별로 제한하는 기능입니다. |
| [CHK-01 관리형 청킹(문장 경계·토큰 길이·overlap)](../categories/08-chunking.md#chk-01) | [실측](../results.md#r-chunk-function) | 공식 문서의 azure_ai 함수 목록에는 청킹 함수가 없습니다. 그러나 실제 서버에는 `azure_ai.chunk` 함수가 있어, 문장, 문단, 재귀 방식과 겹침(overlap)을 지정해 DB 안에서 청크를 나눴습니다. 크기 단위가 임베딩 토큰이 아니므로 토큰 길이 기준은 앱에서 맞춥니다. | 공식 문서에 없는 함수라 동작과 유지 여부를 보장받을 수 없으므로, 운영에 쓰기 전에 제품팀 확인이 필요합니다.<br>수집, 청킹, 임베딩을 이어서 실행하는 관리형 파이프라인은 아닙니다. |
| [REG-01 임베딩 생성을 Korea Central 리전 배포로 제한](../categories/09-data-residency-region.md#reg-01) | 문서 | `azure_openai.create_embeddings` 함수로 Korea Central의 Standard text-embedding-3-large 배포를 호출합니다. | 모델 배포 유형의 제약은 AI Search와 같습니다.<br>시험에서 Korea Central 배포를 만들어 호출에 성공했지만, 호출 성공으로 처리 위치를 알 수는 없습니다. 처리 위치는 배포 유형 문서의 설명에 따릅니다. |
| [CAP-01 1,536차원 float32 100만 청크(원시 6.144 GB)를 상시 온라인 검색](../categories/10-scale-capacity.md#cap-01) | 문서 | pgvector 0.8.7 README와 Azure pgvector 최적화 문서에서 HNSW 차원 한도와 메모리 관련 설명을 확인했습니다. 1,536차원은 HNSW 한도 안에 있지만, 100만 행 규모의 메모리와 지연은 문서만으로 확정할 수 없습니다. | HNSW 인덱스는 2,000차원 이하 열에만 만들 수 있으므로 1,536차원은 한도 안에 있습니다.<br>HNSW 그래프가 maintenance_work_mem에 들어가면 인덱스 빌드가 크게 빨라집니다.<br>인덱스가 메모리에 다 들어가야 하는 것은 아니지만, 들어가면 성능이 좋아질 가능성이 큽니다. |
| [CAP-02 테넌트별 작은 인덱스에 간헐적 질의(서버리스)](../categories/10-scale-capacity.md#cap-02) | 문서 | Azure 개요 문서와 서버 중지 문서에서 서버를 중지하고 시작하는 기능과 과금이 멈추는 조건을 확인했습니다. 서버리스나 테넌트별 사용량 과금을 명시한 문구는 찾지 못했습니다. | 서버를 중지하면 컴퓨팅 계층 과금이 즉시 멈춥니다.<br>중지된 서버는 수동으로 시작하지 않으면 7일 후 자동으로 시작됩니다. |
| [AWS-03 Aurora와 같은 공유 스토리지 읽기 노드 구성 유지](../categories/13-aws-migration.md#aws-03) | 문서 | 공유 스토리지가 아닌 독립 복제본을 허용한다면 읽기 복제본으로 확장합니다. | — |

## ✅ 지원 (25)

| 요건 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|
| [ID-01 품번·조항 번호의 정확 일치 검색](../categories/02-identifier-exact-match.md#id-01)<sup>†</sup> | [문서+실측](../results.md#r-identifier) | 식별자를 별도 열에 문자열로 보관하고 SQL '='로 조회합니다. 공백 제거와 대문자화 같은 정규화는 수집과 질의 전처리에 똑같이 적용합니다. | — |
| [SEC-02 '전체 허용 후 특정 사용자·그룹 제외'(Deny) 규칙 유지](../categories/03-access-control-security.md#sec-02)<sup>†</sup> | 문서 | RLS 정책 조건에 제외 규칙을 넣고, 테이블 소유자가 아닌 실제 앱 역할로 검증합니다. | 테이블 소유자로만 검사하면 RLS 효과를 잘못 판단할 수 있습니다. |
| [SEC-03 트랜잭션·행 수준 보안(RLS)을 벡터 검색과 같은 DB에서 적용](../categories/03-access-control-security.md#sec-03) | [문서+실측](../results.md#r-rls) | 원문 참조, 권한, 임베딩을 같은 DB에 둡니다. pgvector 인덱스의 결과는 정확 검색을 기준으로 비교합니다. | 테이블 소유자가 아닌 앱 역할로 검증합니다.<br>조인이나 RLS 조건이 같은 테이블 필터와 똑같이 최적화된다는 보장은 없습니다.<br>트랜잭션 밖에서 만드는 임베딩은 준비되었는지를 별도로 관리합니다. |
| [SEC-04 앱 보안 필터(그룹 문자열 필터)로 권한 제한](../categories/03-access-control-security.md#sec-04) | [문서+실측](../results.md#r-filter) | 요청자 그룹은 서버가 정하고, 쿼리 조건 또는 RLS로 적용합니다. 클라이언트가 보낸 그룹 값을 그대로 쓰지 않습니다. | — |
| [SYNC-01 원본 커밋을 즉시 검색 결과에 반영](../categories/04-freshness-sync.md#sync-01) | [문서+실측](../results.md#r-sync) | 원문, 청크, 권한, 임베딩을 같은 트랜잭션으로 커밋합니다. 즉시 반영은 쓰기 노드에서 커밋 뒤 새 스냅샷으로 조회할 때에 한정합니다. | 트랜잭션 밖에서 만드는 임베딩은 준비되었는지를 별도로 관리합니다. 임베딩이 아직 없는 버전을 검색 대상에 넣을지도 정해야 합니다.<br>읽기 복제본에는 복제 지연이 있으므로 쓰기 노드와 읽기 노드에서 각각 확인합니다.<br>즉시 반영은 함께 커밋한 쓰기 노드에서 커밋 뒤 새 스냅샷으로 조회하는 경로에 한정합니다. 읽기 복제본, 읽기 노드, 캐시, 트랜잭션 밖에서 만드는 임베딩은 여기에 포함되지 않습니다.<br>실측에서 읽기 복제본은 커밋 직후 30회 모두 새 값을 반환했습니다. 부하 없이 관측한 결과이고 복제가 비동기이므로 보장으로 보지 않습니다. |
| [SYNC-02 검색 사본 갱신 전에도 권한 회수 즉시 적용](../categories/04-freshness-sync.md#sync-02) | [문서+실측](../results.md#r-sync) | 권한과 청크가 같은 DB에 있으므로, 쓰기 노드에서 커밋 뒤 새 스냅샷으로 조회하면 RLS나 쿼리 조건이 바로 적용됩니다. 비동기인 읽기 복제본에서는 이를 보장하지 않습니다. | 실측에서 읽기 복제본은 커밋 직후 30회 모두 새 값을 반환했습니다. 부하 없이 관측한 결과이고 복제가 비동기이므로 보장으로 보지 않습니다. |
| [SYNC-03 청크 수 감소·원본 삭제 시 구버전 청크 잔존 0건](../categories/04-freshness-sync.md#sync-03)<sup>†</sup> | [문서+실측](../results.md#r-sync) | 같은 트랜잭션에서 이전 청크를 삭제하거나 비활성화하고 새 청크를 넣습니다. | — |
| [HYB-03 관리형 재정렬(reranker)로 상위 결과 순위 개선](../categories/05-hybrid-ranking.md#hyb-03)<sup>P</sup> | 문서 | azure_ai.rank 함수를 사용하며, 기본 모델은 cohere-rerank-v3.5입니다. | azure_ai의 AI 함수는 Preview입니다.<br>모델이 처리되는 리전은 '재정렬(reranker)을 Korea Central에서 처리' 요건에서 다룹니다. |
| [HYB-04 구절(phrase)·퍼지(오타) 검색](../categories/05-hybrid-ranking.md#hyb-04) | [문서+실측](../results.md#r-phrase) | 구절 일치는 PostgreSQL 텍스트 검색의 phraseto_tsquery나 websearch_to_tsquery의 따옴표 구절로 처리합니다. 오타 허용은 pg_trgm 유사도 연산자로 처리합니다. 두 기능 모두 Flexible Server에서 쓸 수 있습니다. | 구절 검색은 단어 순서를 확인하는 <-> 연산자로 구현됩니다.<br>pg_trgm으로 오타를 얼마나 허용할지는 유사도 임계값으로 정하며, 기본값은 0.3입니다.<br>pg_trgm은 Flexible Server 확장 목록에 있어 쓸 수 있습니다. |
| [HYB-05 같은 저장소 안에서 키워드와 벡터 하이브리드 검색](../categories/05-hybrid-ranking.md#hyb-05) | [문서+실측](../results.md#r-rerank) | PostgreSQL 기본 전문 검색(ts_rank)이나 pg_trgm 글자 유사도 결과와 pgvector 벡터 결과를 SQL에서 RRF로 합칩니다. 측정은 pg_trgm 글자 유사도와 벡터 결과를 합치는 방식으로 했습니다. | 키워드 순위는 BM25가 아닙니다. PostgreSQL 순위 함수는 문서 집합 전체의 통계(IDF처럼 흔한 단어의 가중치를 낮추는 정보)를 쓰지 않습니다. BM25 점수가 필요하면 HYB-01을 봅니다.<br>Flexible Server 문서에는 하이브리드를 한 함수로 실행하는 기능이 나오지 않습니다. 결합은 SQL이나 앱에서 직접 작성합니다.<br>한국어 키워드 쪽에는 KO-01의 제약(키워드 검색용 한국어 분석 설정 없음)이 그대로 적용됩니다. |
| [ALG-01 정확 검색(전수, exact kNN)](../categories/06-vector-algorithms-filters.md#alg-01) | [문서+실측](../results.md#r-filter) | 권한과 기간 조건을 건 뒤 정확한 거리 순으로 정렬합니다. ANN 인덱스를 쓰지 않았는지는 `EXPLAIN (ANALYZE, BUFFERS)`로 확인합니다. | — |
| [ALG-02 HNSW 인덱스 지정](../categories/06-vector-algorithms-filters.md#alg-02) | [문서+실측](../results.md#r-filter) | pgvector의 HNSW 인덱스를 사용합니다. IVFFlat과 달리 학습 단계가 없어 데이터를 넣기 전에도 만들 수 있습니다. | vector 타입 인덱스는 2,000차원까지입니다. 차원 한도는 임베딩 차원 요건에서 자세히 다룹니다. |
| [ALG-03 IVFFlat 계열 인덱스(lists·probes)](../categories/06-vector-algorithms-filters.md#alg-03) | 문서 | 대표 데이터를 먼저 적재한 뒤 IVFFlat 인덱스를 만듭니다. | 데이터 분포가 바뀌면 목록(list)별 쏠림과 재현율을 다시 점검합니다. |
| [ALG-04 DiskANN 알고리즘 지정(메모리 예산 내 대용량)](../categories/06-vector-algorithms-filters.md#alg-04) | [문서+실측](../results.md#r-dimension) | pg_diskann을 사용하며, 인덱스를 만들 때 `l_value_ib` 값을 생략하지 않고 적습니다. | `l_value_ib` 기본값이 문서마다 다릅니다. pg_diskann 사용법 문서는 100, pgvector 성능 최적화 문서는 50으로 적습니다.<br>실측에서도 값을 지정하지 않은 인덱스는 `pg_class.reloptions`가 비어 있어 실제 값을 알 수 없었습니다. 재현성을 위해 값을 명시하는 것을 권장합니다.<br>PQ(제품 양자화)는 Preview입니다.<br>PQ를 쓰지 않을 때의 최대 차원은 문서에 없습니다.<br>발표 자료의 '최대 96배'는 3,072차원 벡터를 PQ로 압축했을 때의 산술값이라 인용하지 않습니다. |
| [ALG-05 조건에 맞는 문서가 0.1~1%인 필터에서 k건 확보](../categories/06-vector-algorithms-filters.md#alg-05) | [문서+실측](../results.md#r-filter) | 인덱스 없이 거리 순으로 정렬하는 정확 검색으로 허용된 문서 가운데 상위 k건을 구합니다. 근사 검색에서는 반복 탐색(iterative scan)을 켜서 결과가 모자라는 문제를 줄입니다. 반복 탐색도 `hnsw.max_scan_tuples`(기본 20,000) 같은 상한에 닿으면 멈추므로 k건보다 적게 나올 수 있습니다. | pgvector 0.8.7 소스 코드에서 `hnsw.iterative_scan` 기본값은 off이며, README에는 기본값이 적혀 있지 않습니다.<br>10건을 채웠더라도 정확 검색과 같은 문서인지(재현율)는 별도로 측정해야 합니다.<br>공개 사례에서 조건에 맞는 행이 0.7%일 때 LIMIT 10 질의가 2행만 반환했고, 다른 사례에서는 0행을 반환했습니다. |
| [DIM-03 임베딩 차원 축소(MRL) 사용](../categories/07-dimensions-embeddings.md#dim-03) | 문서 | azure_openai.create_embeddings의 dimensions 인자로 출력 차원을 지정합니다. | — |
| [REG-04 서비스 자체를 Korea Central에 배포](../categories/09-data-residency-region.md#reg-04) | [문서+실측](../results.md#r-setup) | Korea Central에 배포합니다. | Korea Central 시험 서버에서는 pg_diskann과 azure_ai 확장이 제공되었습니다. 다른 리전에 예외가 있는지는 알 수 없습니다. |
| [CAP-03 벡터 압축(양자화)으로 저장량 절감](../categories/10-scale-capacity.md#cap-03) | [문서+실측](../results.md#r-dimension) | halfvec 타입, bit 타입, pg_diskann의 PQ(Preview)를 비교합니다. | PQ는 Preview입니다. |
| [OPS-01 읽기·쓰기 SLA를 충족하는 고가용성 구성](../categories/11-operations-dr.md#ops-01) | 문서 | HA 대기 서버를 구성하고 그 비용을 반영합니다. | — |
| [OPS-02 리전 간 DR(자동 복제 또는 셀프서비스 복원)](../categories/11-operations-dr.md#ops-02) | 문서 | 신뢰성 문서와 읽기 복제본 문서에서 두 가지 DR 수단을 확인했습니다. 하나는 비동기로 복제하고 수동으로 승격하는 교차 리전 읽기 복제본입니다. 다른 하나는 페어 리전에 새 서버를 만드는 지역 중복 백업 복원입니다. 두 수단 모두 Flexible Server에서 셀프서비스로 실행합니다. | 교차 리전 복제는 비동기이며, 복제 지연은 보통 수 분 이상이고 더 길어질 수도 있습니다.<br>Azure는 리전 장애가 나도 읽기 복제본을 자동으로 승격하지 않으므로 운영자가 직접 승격해야 합니다.<br>리전 장애 때 강제 승격하면 아직 복제되지 않은 데이터를 영구히 잃을 수 있습니다.<br>주 서버에 직접 연결되는 읽기 복제본은 최대 5개입니다. PostgreSQL 14 이상에서는 계단식 복제본을 포함해 최대 30개까지 둘 수 있습니다.<br>지역 중복 백업은 페어가 있는 리전에서 페어 리전으로 비동기 복제되며, 복원하면 페어 리전에 새 서버가 만들어집니다. |
| [OPS-03 고객 관리형 키(CMK)와 지역 중복 백업 동시 사용](../categories/11-operations-dr.md#ops-03) | 문서 | Azure 데이터 암호화 문서에서 고객 관리형 키(CMK)를 설정하면서 지역 중복 백업을 함께 켜는 절차와 키 요구사항을 확인했습니다. 문서는 두 기능을 함께 구성할 수 있다고 명시합니다. | 지역 중복 백업을 켜면 주 리전과 페어 리전에 키 저장소와 키가 각각 필요합니다.<br>백업 복사본은 페어 리전 키로 암호화됩니다.<br>데이터 암호화 키 저장소는 서버와 같은 리전에 있어야 합니다.<br>프로비저닝할 때 Data encryption key에서 Customer-managed key를 선택합니다. |
| [OPS-04 읽기 확장(읽기 노드·복제본 추가)](../categories/11-operations-dr.md#ops-04) | [문서+실측](../results.md#r-sync) | 읽기 복제본을 추가하고 복제 지연을 측정합니다. 주 서버에 직접 연결되는 복제본은 최대 5개이고, PG14 이상에서는 계단식 복제본을 포함해 총 30개까지 둘 수 있습니다. | — |
| [OPS-05 메이저 버전 in-place 업그레이드](../categories/11-operations-dr.md#ops-05) | 문서 | 메이저 버전 업그레이드 문서에서 in-place 업그레이드 기능을 확인했습니다. 서버 이름이 유지된다는 점과 되돌리기, 복제본, 확장에 대한 제약도 함께 확인했습니다. | 업그레이드가 성공한 뒤 자동으로 되돌리는 방법은 없습니다. 이전 버전이 필요하면 업그레이드 전 시점으로 PITR 복원해 새 서버로 받아야 합니다.<br>in-place 업그레이드 중에는 지역 복제(Geo-replication)가 지원되지 않으므로, 기본 서버를 업그레이드하기 전에 읽기 복제본을 삭제해야 합니다.<br>in-place 업그레이드는 모든 PostgreSQL 확장을 지원하지는 않으며, 사전 검사에서 차단될 수 있습니다. |
| [OPS-07 VNet 주입·내장 연결 풀러(PgBouncer)](../categories/11-operations-dr.md#ops-07) | 문서 | VNet 주입(프라이빗 액세스) 문서와 내장 PgBouncer 문서에서 두 기능의 지원 조건을 확인했습니다. 두 기능은 함께 쓸 수 있으며, PgBouncer는 Burstable 계층에서 지원되지 않습니다. | PgBouncer는 General Purpose와 Memory Optimized 계층에서 지원되며 Burstable 계층에서는 지원되지 않습니다.<br>PgBouncer는 선택 기능이며 서버마다 켭니다.<br>VNet 주입으로 고객 가상 네트워크에 Flexible Server를 배포할 수 있습니다.<br>PgBouncer는 공개 연결과 비공개 연결을 모두 지원합니다. |
| [DB-04 기존 PostgreSQL + pgvector SQL 유지](../categories/12-existing-db-path.md#db-04) | [문서+실측](../results.md#r-setup) | PostgreSQL 버전과 확장 버전을 맞춘 대상에서 SQL을 재생하고, 인덱스는 대상에서 다시 만듭니다. | 확장 허용 목록과 버전을 대조합니다. vector 확장은 0.8.7입니다. |

---

**흐름으로 돌아가기** → [결정 트리](../decision-tree.md) · [읽는 법](../reading.md)

문서 근거 기준일 2026-12-17 · Azure 측정 2026-12-18~2026-12-20 · [읽는 법](../reading.md) · [근거 출처](../sources.md)
