<!-- 이 파일은 scripts/build.py 가 data/ 에서 생성합니다. 직접 수정하지 말고 data/ 를 고친 뒤 다시 생성하십시오. -->

# AWS 벡터 서비스

AWS에서 벡터 검색에 쓰는 서비스를 공식 문서 기준으로 정리했습니다. 이 가이드는 AWS를 측정하지 않았으므로 확인 방법은 모두 '문서'이며, AWS 서비스에는 지원이나 미지원 같은 판정을 매기지 않습니다. 한국 고객을 위해 항목마다 서울 리전(ap-northeast-2) 제공 여부를 적었습니다. AWS 공식 문서는 2026-12-21 기준입니다. Azure로 옮길 때의 대응은 'AWS에서 옮길 때'에 있습니다.

## 한눈에 보기

| 항목 | [OpenSearch 관리형](#aws-opensearch-managed) | [OpenSearch Serverless](#aws-opensearch-serverless) | [S3 Vectors](#aws-s3-vectors) | [Aurora·RDS PostgreSQL](#aws-postgresql) | [Bedrock Managed KB](#aws-bedrock-managed-kb) |
|---|---|---|---|---|---|
| 형태 | 인스턴스 기반 검색 엔진 클러스터 | 서버리스 컬렉션(NextGen, Classic) | 벡터 버킷과 벡터 인덱스(API) | PostgreSQL DB(pgvector) | 관리형 RAG 서비스 |
| 서울 리전 | 제공 | 제공 | 제공 | 제공 | 지원 리전 목록에 없음 |
| 벡터 인덱스 | Faiss(HNSW, IVF), Lucene(HNSW) | Classic: Faiss HNSW만 | 인덱스 모드 ENHANCED, CLASSIC | pgvector 확장 | Bedrock이 관리 |
| 최대 차원 | 16,000(벡터 검색 문서), 10,000(k-NN 문서) | 16,000 | 4,096 | 인덱스 2,000(vector), 4,000(halfvec) | 1,024(지원 임베딩 모델) |
| 키워드·하이브리드 | 하이브리드 쿼리, 점수 정규화, RRF | 하이브리드 쿼리, min_max와 l2 정규화 | BM25 전문 검색과 하이브리드(ENHANCED만) | PostgreSQL 전문 검색과 벡터를 SQL로 결합, pg_bigm 확장 | 항상 하이브리드, 내장 재정렬 |
| 한국어 분석 | Nori 플러그인 | Nori 플러그인 | Korean 분석기(ENHANCED) | pg_bigm 확장(2-gram) | 문서에 설명 없음 |
| 필터·권한 | 문서 수준 보안 | 인덱스 단위 데이터 접근 정책, 명시적 거부 없음 | 메타데이터 필터는 권한 부여 수단이 아님 | SQL 조건, 행 수준 보안(RLS) | 필드 필터(startsWith, stringContains 제외). 사용자별 권한은 문서에 설명 없음 |
| 반영 시점 | 기본 refresh 1초 | NextGen 5초, Classic 60초 | 쓰기 강한 일관성 | 트랜잭션 커밋 | 문서에 설명 없음 |
| 유휴 비용 | 인스턴스 시간 과금 | NextGen 유휴 10분 뒤 0 OCU, Classic 최소 2 OCU | 업로드, 저장, 질의 사용량 과금 | Aurora serverless 0 ACU 자동 일시중지 | 저장과 검색 사용량 과금 |
| Azure에서 볼 요건 | [KO-01](categories/01-korean-search.md#ko-01), [KO-02](categories/01-korean-search.md#ko-02), [HYB-05](categories/05-hybrid-ranking.md#hyb-05), [HYB-01](categories/05-hybrid-ranking.md#hyb-01), [HYB-02](categories/05-hybrid-ranking.md#hyb-02), [SEC-01](categories/03-access-control-security.md#sec-01), [ALG-05](categories/06-vector-algorithms-filters.md#alg-05), [AWS-01](categories/13-aws-migration.md#aws-01) | [CAP-02](categories/10-scale-capacity.md#cap-02), [OPS-06](categories/11-operations-dr.md#ops-06), [SYNC-01](categories/04-freshness-sync.md#sync-01), [SEC-02](categories/03-access-control-security.md#sec-02), [KO-01](categories/01-korean-search.md#ko-01), [AWS-01](categories/13-aws-migration.md#aws-01) | [KO-01](categories/01-korean-search.md#ko-01), [HYB-05](categories/05-hybrid-ranking.md#hyb-05), [HYB-01](categories/05-hybrid-ranking.md#hyb-01), [ALG-05](categories/06-vector-algorithms-filters.md#alg-05), [SEC-04](categories/03-access-control-security.md#sec-04), [SYNC-01](categories/04-freshness-sync.md#sync-01), [CAP-02](categories/10-scale-capacity.md#cap-02), [AWS-02](categories/13-aws-migration.md#aws-02) | [DB-04](categories/12-existing-db-path.md#db-04), [KO-01](categories/01-korean-search.md#ko-01), [HYB-05](categories/05-hybrid-ranking.md#hyb-05), [SEC-03](categories/03-access-control-security.md#sec-03), [SYNC-01](categories/04-freshness-sync.md#sync-01), [DIM-01](categories/07-dimensions-embeddings.md#dim-01), [OPS-06](categories/11-operations-dr.md#ops-06), [AWS-03](categories/13-aws-migration.md#aws-03), [AWS-04](categories/13-aws-migration.md#aws-04) | [CHK-01](categories/08-chunking.md#chk-01), [CHK-03](categories/08-chunking.md#chk-03), [HYB-05](categories/05-hybrid-ranking.md#hyb-05), [HYB-03](categories/05-hybrid-ranking.md#hyb-03), [SEC-01](categories/03-access-control-security.md#sec-01), [REG-03](categories/09-data-residency-region.md#reg-03) |

표의 값은 아래 서비스별 설명과 근거 원문에서 옮겼습니다. '문서에 설명 없음'은 이 가이드가 찾은 공식 문서에 해당 설명이 없다는 뜻입니다.

<a id="aws-opensearch-managed"></a>
## Amazon OpenSearch Service 관리형 도메인

인스턴스로 구성하는 OpenSearch 클러스터입니다. 키워드 검색, 벡터 검색, 하이브리드 검색을 한 엔진에서 씁니다.

| 항목 | 내용 | 근거 |
|---|---|---|
| 버전 | 지원하는 OpenSearch 버전은 3.8과 3.9입니다. | [W-AOS-RN](sources.md#src-w-aos-rn) |
| 한국어 | 한국어 형태소 분석 플러그인 Nori를 OpenSearch 1.3 이상에서 제공합니다. 지원 플러그인 표의 마지막 열은 Elasticsearch 기준이며, Elasticsearch에서는 제공하지 않습니다. 사용자 사전 파일을 지정하는 `user_dictionary` 파라미터는 패키지 문서에서 kuromoji(일본어) 플러그인 전용으로 설명합니다. | [W-OS-PLUG](sources.md#src-w-os-plug), [W-OS-PKG](sources.md#src-w-os-pkg) |
| 키워드·하이브리드·재정렬 | 하이브리드 검색에 RRF(reciprocal rank fusion)를 OpenSearch 2.19부터 제공합니다. 점수 정규화 방법은 min_max, l2, z_score 세 가지입니다. | [W-OS-219](sources.md#src-w-os-219), [O-NORM](sources.md#src-o-norm) (엔진 프로젝트 문서) |
| 벡터 알고리즘·필터 | 벡터 엔진으로 Faiss(HNSW, IVF)와 Lucene(HNSW)을 쓰며, NMSLIB은 사용 중단 예정입니다. Faiss의 필터 검색은 조건에 맞는 문서가 k개 이상인데 결과가 k개보다 적으면 정확 검색으로 전환해 k개를 채웁니다. | [O-KNN-ENG](sources.md#src-o-knn-eng) (엔진 프로젝트 문서), [O-KNN-FILT](sources.md#src-o-knn-filt) (엔진 프로젝트 문서) |
| 차원·압축 | 최대 차원은 문서마다 다릅니다. 벡터 검색 문서는 16,000, k-NN 문서는 10,000으로 적습니다. | [W-AOS-VEC](sources.md#src-w-aos-vec), [W-AOS-KNN](sources.md#src-w-aos-knn) |
| 권한 | 세분화된 접근 제어의 문서 수준 보안으로 사용자가 볼 수 있는 문서를 제한합니다. | [W-AOS-FGAC](sources.md#src-w-aos-fgac) |
| 반영 시점 | 기본 refresh 간격은 1초입니다. 쓰는 동안 1초마다 색인 변경이 검색에 반영됩니다. | [W-AOS-BP](sources.md#src-w-aos-bp) |
| 운영·비용 | 관리형 클러스터는 인스턴스 시간, 스토리지, 데이터 전송으로 과금합니다. 벡터 색인을 GPU로 가속하는 기능은 OpenSearch 3.1 이상에서 쓸 수 있지만, 이 기능의 지원 리전 목록에 서울은 없습니다. | [W-AOS-PRICE](sources.md#src-w-aos-price), [W-AOS-GPU](sources.md#src-w-aos-gpu) |
| 연동 | 벡터를 S3 Vectors에 두는 s3vector 엔진도 있습니다. 이 엔진의 필터는 검색 뒤에 적용하며 오버샘플링으로 결과를 보완하고, 필드 수준 보안은 지원하지 않습니다. Bedrock Knowledge Bases의 벡터 저장소로 쓸 수 있습니다. | [W-AOS-S3VE](sources.md#src-w-aos-s3ve), [W-BKB-STOR](sources.md#src-w-bkb-stor) |
| 서울 리전 | 서울 리전 엔드포인트가 있습니다. | [W-AOS-EP](sources.md#src-w-aos-ep) |

<details><summary>근거 원문</summary>

- **버전** · [W-AOS-RN](sources.md#src-w-aos-rn)
  > “Amazon OpenSearch Service supports OpenSearch version 3.8 and 3.9.”
- **한국어** · [W-OS-PLUG](sources.md#src-w-os-plug)
  > “Plugin | Minimum required OpenSearch version | Minimum required Elasticsearch version”
- **한국어** · [W-OS-PLUG](sources.md#src-w-os-plug)
  > “Nori Analysis | 1.3 | Not supported”
- **한국어** · [W-OS-PKG](sources.md#src-w-os-pkg)
  > “but user_dictionary is exclusive to the kuromoji plugin.”
- **키워드·하이브리드·재정렬** · [W-OS-219](sources.md#src-w-os-219)
  > “reciprocal rank fusion to improve result ranking”
- **키워드·하이브리드·재정렬** · [O-NORM](sources.md#src-o-norm) (엔진 프로젝트 문서)
  > “Use the following table to compare the three techniques.”
- **키워드·하이브리드·재정렬** · [O-NORM](sources.md#src-o-norm) (엔진 프로젝트 문서)
  > “| min_max | l2 | z_score |”
- **벡터 알고리즘·필터** · [O-KNN-ENG](sources.md#src-o-knn-eng) (엔진 프로젝트 문서)
  > “Lucene: The native search library, offering an HNSW implementation with efficient filtering capabilities”
- **벡터 알고리즘·필터** · [O-KNN-ENG](sources.md#src-o-knn-eng) (엔진 프로젝트 문서)
  > “Faiss (Facebook AI Similarity Search): A comprehensive library implementing both the HNSW and IVF methods, with additional vector compression options”
- **벡터 알고리즘·필터** · [O-KNN-ENG](sources.md#src-o-knn-eng) (엔진 프로젝트 문서)
  > “NMSLIB (Non-Metric Space Library): A legacy implementation of HNSW (now deprecated)”
- **벡터 알고리즘·필터** · [O-KNN-FILT](sources.md#src-o-knn-filt) (엔진 프로젝트 문서)
  > “the algorithm falls back to an exact search over the filtered document IDs to ensure that k results are returned.”
- **차원·압축** · [W-AOS-VEC](sources.md#src-w-aos-vec)
  > “dense vectors with configurable dimensions (up to 16,000)”
- **차원·압축** · [W-AOS-KNN](sources.md#src-w-aos-knn)
  > “The knn_vector data type supports a single list of up to 10,000 floats, with the number of floats defined by the required dimension parameter.”
- **권한** · [W-AOS-FGAC](sources.md#src-w-aos-fgac)
  > “Document-level security lets you restrict which documents in an index a user can see.”
- **반영 시점** · [W-AOS-BP](sources.md#src-w-aos-bp)
  > “The default refresh interval is one second, which means that OpenSearch performs a refresh every second while an index is being written to.”
- **운영·비용** · [W-AOS-PRICE](sources.md#src-w-aos-price)
  > “For Managed Clusters, you are charged for instance hours, storage, and data transfer.”
- **운영·비용** · [W-AOS-GPU](sources.md#src-w-aos-gpu)
  > “GPU-acceleration is supported on OpenSearch domains running OpenSearch version 3.1 or later, and OpenSearch Serverless collections.”
- **운영·비용** · [W-AOS-GPU](sources.md#src-w-aos-gpu)
  > “Asia Pacific (Sydney) Asia Pacific (Tokyo) Asia Pacific (Mumbai)”
- **연동** · [W-AOS-S3VE](sources.md#src-w-aos-s3ve)
  > “OpenSearch applies the filter as the post filter and uses oversampling mechanism based on certain heuristics to balance recall vs latency.”
- **연동** · [W-AOS-S3VE](sources.md#src-w-aos-s3ve)
  > “FLS isn't supported with knn_vector fields using s3vector engine.”
- **연동** · [W-BKB-STOR](sources.md#src-w-bkb-stor)
  > “OPENSEARCH_MANAGED_CLUSTER”
- **서울 리전** · [W-AOS-EP](sources.md#src-w-aos-ep)
  > “Asia Pacific (Seoul) | ap-northeast-2 | es.ap-northeast-2.amazonaws.com”

</details>

Azure에서 볼 요건: [KO-01 띄어쓰기·조사가 달라도 같은 문서를 찾는 한국어 키워드 검색](categories/01-korean-search.md#ko-01), [KO-02 기존 분석기(Nori 사전·사용자 사전·품사 규칙)와 같은 토큰열](categories/01-korean-search.md#ko-02), [HYB-05 같은 저장소 안에서 키워드와 벡터 하이브리드 검색](categories/05-hybrid-ranking.md#hyb-05), [HYB-01 같은 저장소 안에서 BM25로 키워드 순위를 매기는 하이브리드 검색](categories/05-hybrid-ranking.md#hyb-01), [HYB-02 기존 점수 정규화·가중합·최소 점수 컷오프 방식 유지](categories/05-hybrid-ranking.md#hyb-02), [SEC-01 원본(SharePoint·ADLS·Blob) 문서 권한을 검색 결과에 상속](categories/03-access-control-security.md#sec-01), [ALG-05 조건에 맞는 문서가 0.1~1%인 필터에서 k건 확보](categories/06-vector-algorithms-filters.md#alg-05), [AWS-01 OpenSearch 쿼리 DSL·플러그인을 수정 없이 그대로 사용](categories/13-aws-migration.md#aws-01)

<a id="aws-opensearch-serverless"></a>
## Amazon OpenSearch Serverless

용량을 직접 정하지 않는 서버리스 컬렉션입니다. 2026년 5월에 차세대 컬렉션(NextGen)이 GA가 되었고, 기존 컬렉션은 Classic으로 부릅니다.

| 항목 | 내용 | 근거 |
|---|---|---|
| 세대 | NextGen이 GA가 되었고, 새 컬렉션에는 NextGen을 권장합니다. GA 시점의 컬렉션 유형은 검색과 벡터 두 가지입니다. | [W-AOSS-NG](sources.md#src-w-aoss-ng), [W-AOSS-VEC](sources.md#src-w-aoss-vec) |
| 한국어 | 지원 분석 플러그인에 Nori가 있습니다. | [W-AOSS-GEN](sources.md#src-w-aoss-gen) |
| 키워드·하이브리드·재정렬 | 하이브리드 검색의 점수 정규화 방법은 min_max와 l2입니다. | [W-OS-SL](sources.md#src-w-os-sl) |
| 벡터 알고리즘·필터 | Classic 벡터 컬렉션은 Faiss의 HNSW만 지원하며 Lucene 엔진과 IVF는 지원하지 않습니다. | [W-AOSS-VEC](sources.md#src-w-aoss-vec) |
| 차원·압축 | 최대 16,000차원입니다. NextGen은 모든 인덱스를 기본 32배 압축으로 만들고, 32배 압축 인덱스에서는 반경 검색을 쓸 수 없습니다. Classic은 Faiss 16비트 스칼라 양자화를 지원합니다. | [W-AOSS-VEC](sources.md#src-w-aoss-vec) |
| 권한 | 데이터 접근 정책은 데이터 검색 권한을 인덱스 단위로 주며, 정책 안에서 명시적으로 거부할 수 없습니다. | [W-AOSS-DAP](sources.md#src-w-aoss-dap) |
| 반영 시점 | 쓰기 뒤 검색에 반영되는 간격은 NextGen 5초, Classic 60초입니다. | [W-AOSS-VEC](sources.md#src-w-aoss-vec) |
| 운영·비용 | NextGen은 최소 OCU가 없고, 활동이 없으면 10분 뒤 색인과 검색 OCU가 0이 됩니다. Classic은 계정의 첫 컬렉션에 최소 2 OCU를 과금합니다. | [W-AOS-PRICE](sources.md#src-w-aos-price) |
| 연동 | Bedrock Knowledge Bases의 벡터 저장소로 쓸 수 있습니다. | [W-BKB-STOR](sources.md#src-w-bkb-stor) |
| 서울 리전 | 서울 리전 엔드포인트가 있고, NextGen은 Serverless를 제공하는 모든 상용 리전에서 쓸 수 있습니다. | [W-AOS-EP](sources.md#src-w-aos-ep), [W-AOSS-NG](sources.md#src-w-aoss-ng) |

<details><summary>근거 원문</summary>

- **세대** · [W-AOSS-NG](sources.md#src-w-aoss-ng)
  > “Today, AWS announced the general availability of the next generation of Amazon OpenSearch Serverless, a fully managed search and vector engine designed for customers building agents.”
- **세대** · [W-AOSS-NG](sources.md#src-w-aoss-ng)
  > “At GA, search and vector are the two available collection types.”
- **세대** · [W-AOSS-VEC](sources.md#src-w-aoss-vec)
  > “For new collections, we recommend NextGen”
- **한국어** · [W-AOSS-GEN](sources.md#src-w-aoss-gen)
  > “Korean (Nori) Analysis”
- **키워드·하이브리드·재정렬** · [W-OS-SL](sources.md#src-w-os-sl)
  > “Supported normalization techniques min_max l2”
- **벡터 알고리즘·필터** · [W-AOSS-VEC](sources.md#src-w-aoss-vec)
  > “Vector search collections don't support the Apache Lucene ANN engine.”
- **벡터 알고리즘·필터** · [W-AOSS-VEC](sources.md#src-w-aoss-vec)
  > “Vector search collections support only the HNSW algorithm with Faiss. They don't support IVF or IVFQ.”
- **차원·압축** · [W-AOSS-VEC](sources.md#src-w-aoss-vec)
  > “and can accommodate 16,000 dimensions.”
- **차원·압축** · [W-AOSS-VEC](sources.md#src-w-aoss-vec)
  > “All indexes are created with advanced 32x compression technique by default.”
- **차원·압축** · [W-AOSS-VEC](sources.md#src-w-aoss-vec)
  > “Radial search isn't supported on NextGen vector indexes that use 32x compression.”
- **차원·압축** · [W-AOSS-VEC](sources.md#src-w-aoss-vec)
  > “Amazon OpenSearch Serverless Classic collections support Faiss 16-bit scalar quantization”
- **권한** · [W-AOSS-DAP](sources.md#src-w-aoss-dap)
  > “permissions for creating, modifying, and searching data are at the index level.”
- **권한** · [W-AOSS-DAP](sources.md#src-w-aoss-dap)
  > “You can't explicitly deny access within a policy.”
- **반영 시점** · [W-AOSS-VEC](sources.md#src-w-aoss-vec)
  > “NextGen vector collections have a read-after-write latency (refresh_interval) of 5 seconds.”
- **반영 시점** · [W-AOSS-VEC](sources.md#src-w-aoss-vec)
  > “The refresh interval for indexes on vector search collections is 60 seconds.”
- **운영·비용** · [W-AOS-PRICE](sources.md#src-w-aos-price)
  > “There is no minimum OCU requirement - Indexing and Search OCUs scale to zero after 10 minutes of inactivity.”
- **운영·비용** · [W-AOS-PRICE](sources.md#src-w-aos-price)
  > “You will be billed at least for a minimum of 2 OCUs”
- **연동** · [W-BKB-STOR](sources.md#src-w-bkb-stor)
  > “Valid Values: OPENSEARCH_SERVERLESS”
- **서울 리전** · [W-AOS-EP](sources.md#src-w-aos-ep)
  > “Asia Pacific (Seoul) | ap-northeast-2 | aoss.ap-northeast-2.amazonaws.com”
- **서울 리전** · [W-AOSS-NG](sources.md#src-w-aoss-ng)
  > “The next generation of OpenSearch Serverless is available today in all commercial AWS regions where Amazon OpenSearch Serverless is currently available.”

</details>

Azure에서 볼 요건: [CAP-02 테넌트별 작은 인덱스에 간헐적 질의(서버리스)](categories/10-scale-capacity.md#cap-02), [OPS-06 유휴 시간 비용 최소화(자동 정지·재개)](categories/11-operations-dr.md#ops-06), [SYNC-01 원본 커밋을 즉시 검색 결과에 반영](categories/04-freshness-sync.md#sync-01), [SEC-02 '전체 허용 후 특정 사용자·그룹 제외'(Deny) 규칙 유지](categories/03-access-control-security.md#sec-02), [KO-01 띄어쓰기·조사가 달라도 같은 문서를 찾는 한국어 키워드 검색](categories/01-korean-search.md#ko-01), [AWS-01 OpenSearch 쿼리 DSL·플러그인을 수정 없이 그대로 사용](categories/13-aws-migration.md#aws-01)

<a id="aws-s3-vectors"></a>
## Amazon S3 Vectors

S3의 벡터 버킷에 벡터와 메타데이터를 저장하고 API로 질의합니다. 인덱스 모드는 ENHANCED와 CLASSIC 두 가지입니다.

| 항목 | 내용 | 근거 |
|---|---|---|
| 한국어 | 기본은 standard 분석기이고, 내장 언어 분석기 10개 중 Korean이 있습니다. 전문 검색은 ENHANCED 인덱스에서만 쓸 수 있습니다. | [W-S3V-FTS](sources.md#src-w-s3v-fts) |
| 키워드·하이브리드·재정렬 | 메타데이터 필드를 BM25로 색인하고, 벡터 검색과 전문 검색을 한 질의로 합치는 하이브리드 검색을 2026년 11월부터 제공합니다. | [W-S3V-FTS](sources.md#src-w-s3v-fts), [W3](sources.md#src-w3) |
| 벡터 알고리즘·필터 | ENHANCED 인덱스는 벡터 검색 전에 메타데이터 필터를 적용합니다. 2026-09-30 이후 만든 벡터 버킷은 ENHANCED가 기본이고, 그 전 버킷은 CLASSIC이 기본입니다. ENHANCED로 바꾸면 재적재 없이 바로 적용되고 추가 요금이 없습니다. | [W-S3V-MODE](sources.md#src-w-s3v-mode), [W-S3V-META](sources.md#src-w-s3v-meta) |
| 차원·한도 | 벡터는 1~4,096차원입니다. 인덱스당 벡터는 최대 20억 개, 버킷당 인덱스는 10,000개입니다. 한 질의의 Top-K는 최대 10,000이고, 응답 한 페이지에는 최대 100건이 들어갑니다. 필터 가능한 메타데이터는 ENHANCED 40 KB, CLASSIC 2 KB입니다. | [W2](sources.md#src-w2) |
| 쓰기 한도 | 인덱스당 쓰기와 삭제 요청은 초당 최대 1,000건이고, 한 번에 최대 500개 벡터를 넣습니다. | [W2](sources.md#src-w2) |
| 권한 | 메타데이터 필터는 결과를 좁히는 수단이며 요청을 인가하지 않습니다. | [W-S3V-META](sources.md#src-w-s3v-meta) |
| 반영 시점 | 쓰기는 강한 일관성을 가져 방금 넣은 데이터에 바로 접근할 수 있습니다. | [W-S3V-OV](sources.md#src-w-s3v-ov) |
| 운영·비용 | 업로드는 벡터 데이터, 메타데이터, 키를 합친 논리 크기로 과금합니다. 전문 검색에 쓰는 메타데이터도 이 크기에 들어갑니다. | [W4](sources.md#src-w4) |
| 연동 | Bedrock Knowledge Bases의 저장소로 쓰면 의미 검색만 쓸 수 있고, 벡터당 사용자 메타데이터는 1 KB와 키 35개까지입니다. | [W-S3V-BKB](sources.md#src-w-s3v-bkb) |
| 서울 리전 | 서울 리전 엔드포인트가 있습니다. | [W-S3V-REG](sources.md#src-w-s3v-reg) |

<details><summary>근거 원문</summary>

- **한국어** · [W-S3V-FTS](sources.md#src-w-s3v-fts)
  > “By default, S3 Vectors uses a standard analyzer.”
- **한국어** · [W-S3V-FTS](sources.md#src-w-s3v-fts)
  > “S3 Vectors provides 10 built-in language analyzers, for English, French, Spanish, Portuguese, Italian, German, Dutch, Chinese, Japanese, and Korean.”
- **한국어** · [W-S3V-FTS](sources.md#src-w-s3v-fts)
  > “Full-text search is supported only on ENHANCED indexes.”
- **키워드·하이브리드·재정렬** · [W-S3V-FTS](sources.md#src-w-s3v-fts)
  > “Amazon S3 Vectors then indexes the data in that field for BM25 (Best Matching 25) scoring, using a built-in text analyzer.”
- **키워드·하이브리드·재정렬** · [W3](sources.md#src-w3)
  > “Amazon S3 Vectors now supports hybrid search that combines vector similarity search with full-text search within a single query.”
- **벡터 알고리즘·필터** · [W-S3V-MODE](sources.md#src-w-s3v-mode)
  > “A vector index whose index mode is ENHANCED applies your metadata filter before the vector search”
- **벡터 알고리즘·필터** · [W-S3V-MODE](sources.md#src-w-s3v-mode)
  > “vector buckets created before September 30, 2026 use CLASSIC by default”
- **벡터 알고리즘·필터** · [W-S3V-MODE](sources.md#src-w-s3v-mode)
  > “Changing an index to ENHANCED takes effect in place, with no re-ingestion, no changes to your queries or your application, and no additional charge.”
- **벡터 알고리즘·필터** · [W-S3V-META](sources.md#src-w-s3v-meta)
  > “Vector buckets created on or after September 30, 2026 create ENHANCED indexes.”
- **차원·한도** · [W2](sources.md#src-w2)
  > “Dimension value per vector: 1 to 4,096”
- **차원·한도** · [W2](sources.md#src-w2)
  > “Vectors per vector index: Up to 2 billion”
- **차원·한도** · [W2](sources.md#src-w2)
  > “Vector indexes per vector bucket: 10,000”
- **차원·한도** · [W2](sources.md#src-w2)
  > “Top-K results per QueryVectors request: Up to 10,000”
- **차원·한도** · [W2](sources.md#src-w2)
  > “Results per page in a QueryVectors response: Up to 100”
- **차원·한도** · [W2](sources.md#src-w2)
  > “Filterable metadata per vector: Up to 40 KB on ENHANCED indexes, 2 KB on CLASSIC indexes”
- **쓰기 한도** · [W2](sources.md#src-w2)
  > “Combined PutVectors and DeleteVectors requests per second per vector index: Up to 1,000”
- **쓰기 한도** · [W2](sources.md#src-w2)
  > “Vectors per PutVectors API call: Up to 500”
- **권한** · [W-S3V-META](sources.md#src-w-s3v-meta)
  > “Metadata filters shape query results; they don't authorize requests”
- **반영 시점** · [W-S3V-OV](sources.md#src-w-s3v-ov)
  > “Writes to S3 Vectors are strongly consistent, which means that you can immediately access the most recently added data.”
- **운영·비용** · [W4](sources.md#src-w4)
  > “PUT pricing is based on logical GB of the vectors you upload, where each vector is the sum of its logical vector data, metadata, and key.”
- **운영·비용** · [W4](sources.md#src-w4)
  > “Metadata you enable for full-text search is included in this logical size.”
- **연동** · [W-S3V-BKB](sources.md#src-w-s3v-bkb)
  > “Semantic search only: S3 Vectors supports semantic search but not hybrid search capabilities.”
- **연동** · [W-S3V-BKB](sources.md#src-w-s3v-bkb)
  > “you can attach up to 1KB of custom metadata and 35 metadata keys per vector.”
- **서울 리전** · [W-S3V-REG](sources.md#src-w-s3v-reg)
  > “Asia Pacific (Seoul) | ap-northeast-2 | s3vectors.ap-northeast-2.api.aws”

</details>

Azure에서 볼 요건: [KO-01 띄어쓰기·조사가 달라도 같은 문서를 찾는 한국어 키워드 검색](categories/01-korean-search.md#ko-01), [HYB-05 같은 저장소 안에서 키워드와 벡터 하이브리드 검색](categories/05-hybrid-ranking.md#hyb-05), [HYB-01 같은 저장소 안에서 BM25로 키워드 순위를 매기는 하이브리드 검색](categories/05-hybrid-ranking.md#hyb-01), [ALG-05 조건에 맞는 문서가 0.1~1%인 필터에서 k건 확보](categories/06-vector-algorithms-filters.md#alg-05), [SEC-04 앱 보안 필터(그룹 문자열 필터)로 권한 제한](categories/03-access-control-security.md#sec-04), [SYNC-01 원본 커밋을 즉시 검색 결과에 반영](categories/04-freshness-sync.md#sync-01), [CAP-02 테넌트별 작은 인덱스에 간헐적 질의(서버리스)](categories/10-scale-capacity.md#cap-02), [AWS-02 S3 Vectors 벡터 버킷 API와 요청별 과금을 그대로 유지](categories/13-aws-migration.md#aws-02)

<a id="aws-postgresql"></a>
## Amazon Aurora PostgreSQL, Amazon RDS for PostgreSQL

pgvector 확장으로 업무 데이터와 같은 PostgreSQL DB에서 벡터를 검색합니다.

| 항목 | 내용 | 근거 |
|---|---|---|
| 한국어 | 두 서비스의 확장 목록에 2-gram 전문 검색 확장 pg_bigm이 있습니다. | [W6](sources.md#src-w6), [W-RDS-EXT](sources.md#src-w-rds-ext) |
| 키워드·하이브리드·재정렬 | pgvector 문서는 PostgreSQL 전문 검색과 함께 써서 하이브리드 검색을 하라고 안내합니다. 결과 결합은 SQL로 직접 작성합니다. | [P9](sources.md#src-p9) (엔진 프로젝트 문서) |
| 벡터 알고리즘·필터 | 두 서비스의 확장 목록에 pgvector가 있습니다. 인덱스로 만들 수 있는 차원은 vector 2,000, halfvec 4,000입니다. | [W6](sources.md#src-w6), [W-RDS-EXT](sources.md#src-w-rds-ext), [P9](sources.md#src-p9) (엔진 프로젝트 문서) |
| 권한 | 행 수준 보안 정책으로 사용자마다 조회하거나 변경할 수 있는 행을 제한합니다. | [PG-RLS](sources.md#src-pg-rls) (엔진 프로젝트 문서) |
| 반영 시점 | 트랜잭션은 여러 단계를 한 번에 반영하거나 모두 취소합니다. | [N-IN-02](sources.md#src-n-in-02) (엔진 프로젝트 문서) |
| 규모·성능 | Aurora는 데이터를 한 리전의 3개 가용 영역에 복제한 클러스터 볼륨에 저장합니다. NVMe 인스턴스의 Optimized Reads는 메모리를 넘는 데이터셋에서 질의 지연을 최대 8배 개선하고 비용을 최대 30% 줄인다고 설명합니다. | [W-AUR-STOR](sources.md#src-w-aur-stor), [W-AUR-OR](sources.md#src-w-aur-or) |
| 운영·비용 | Aurora serverless의 용량 범위는 엔진 버전에 따라 다르며, 최대 0~384 ACU입니다. 예를 들어 PostgreSQL 17.4 이상은 0~256 ACU, 17.10 이상은 0~384 ACU입니다. 최소 0 ACU로 두면 작업이 없을 때 0으로 줄어듭니다. 일시중지된 인스턴스에 연결하면 자동으로 재개되며, 재개에는 보통 약 15초가 걸립니다. pg_cron 같은 예약 작업으로는 재개되지 않습니다. | [W-AUR-HOW](sources.md#src-w-aur-how), [W-AUR-PAUSE](sources.md#src-w-aur-pause) |
| 연동 | Aurora는 SQL에서 Bedrock 모델로 임베딩을 만드는 함수를 제공합니다. Bedrock Knowledge Bases의 저장소로 쓰려면 pgvector 0.5.0 이상, RDS Data API, Secrets Manager 사용자가 필요합니다. | [W-AUR-ML](sources.md#src-w-aur-ml), [W-AUR-VDB](sources.md#src-w-aur-vdb) |
| 서울 리전 | 서울 리전 엔드포인트가 있습니다. | [W-RDS-EP](sources.md#src-w-rds-ep) |

<details><summary>근거 원문</summary>

- **한국어** · [W6](sources.md#src-w6)
  > “pg_bigm | 1.2_20250903 | 1.2_20250903 | 1.2_20250903”
- **한국어** · [W-RDS-EXT](sources.md#src-w-rds-ext)
  > “pg_bigm | 1.2_20250903 | 1.2_20250903 | 1.2_20250903 | 1.2_20250903”
- **키워드·하이브리드·재정렬** · [P9](sources.md#src-p9) (엔진 프로젝트 문서)
  > “Use together with Postgres [full-text search](https://www.postgresql.org/docs/current/textsearch-intro.html) for hybrid search.”
- **벡터 알고리즘·필터** · [W6](sources.md#src-w6)
  > “pgvector | 0.8.2 | 0.8.2 | 0.8.1”
- **벡터 알고리즘·필터** · [W-RDS-EXT](sources.md#src-w-rds-ext)
  > “pgvector | 0.8.2 | 0.8.2 | 0.8.2”
- **벡터 알고리즘·필터** · [P9](sources.md#src-p9) (엔진 프로젝트 문서)
  > “`vector` - up to 2,000 dimensions”
- **벡터 알고리즘·필터** · [P9](sources.md#src-p9) (엔진 프로젝트 문서)
  > “`halfvec` - up to 4,000 dimensions”
- **권한** · [PG-RLS](sources.md#src-pg-rls) (엔진 프로젝트 문서)
  > “tables can have row security policies that restrict, on a per-user basis, which rows can be returned by normal queries or inserted, updated, or deleted by data modification commands.”
- **반영 시점** · [N-IN-02](sources.md#src-n-in-02) (엔진 프로젝트 문서)
  > “The essential point of a transaction is that it bundles multiple steps into a single, all-or-nothing operation.”
- **규모·성능** · [W-AUR-STOR](sources.md#src-w-aur-stor)
  > “A cluster volume consists of copies of the data across three Availability Zones in a single AWS Region.”
- **규모·성능** · [W-AUR-OR](sources.md#src-w-aur-or)
  > “An Aurora PostgreSQL DB instance that uses Aurora Optimized Reads delivers up to 8x improved query latency and up to 30% cost savings for applications with large datasets, that exceed the memory capacity of a DB instance.”
- **운영·비용** · [W-AUR-HOW](sources.md#src-w-aur-how)
  > “Aurora serverless offers capacity from 0 ACUs to 384 ACUs.”
- **운영·비용** · [W-AUR-HOW](sources.md#src-w-aur-how)
  > “0–256 | 3.08.0 and higher | 13.15 and higher, 14.12 and higher, 15.7 and higher, 16.3 and higher, 17.4 and higher, 18.3 and higher”
- **운영·비용** · [W-AUR-HOW](sources.md#src-w-aur-how)
  > “0–384 | 3.14.0 and higher, 8.4.10 and higher | 14.23 and higher, 15.18 and higher, 16.14 and higher, 17.10 and higher, 18.4 and higher”
- **운영·비용** · [W-AUR-HOW](sources.md#src-w-aur-how)
  > “With the minimum capacity of 0 ACUs, the cluster will scale to 0 when there is no workload running.”
- **운영·비용** · [W-AUR-PAUSE](sources.md#src-w-aur-pause)
  > “When you connect to a paused Aurora serverless instance, it automatically resumes and accepts the connection.”
- **운영·비용** · [W-AUR-PAUSE](sources.md#src-w-aur-pause)
  > “Because the typical time to resume might be approximately 15 seconds”
- **운영·비용** · [W-AUR-PAUSE](sources.md#src-w-aur-pause)
  > “Aurora doesn't automatically resume a paused instance for engine-specific scheduled jobs, such as those in the PostgreSQL pg_cron extension”
- **연동** · [W-AUR-ML](sources.md#src-w-aur-ml)
  > “You use this function in your SQL code to invoke Bedrock Models that return output embeddings within a JSON response.”
- **연동** · [W-AUR-VDB](sources.md#src-w-aur-vdb)
  > “An Amazon Aurora PostgreSQL DB cluster that supports pgvector 0.5.0 or higher.”
- **연동** · [W-AUR-VDB](sources.md#src-w-aur-vdb)
  > “RDS Data API enabled on the DB cluster.”
- **연동** · [W-AUR-VDB](sources.md#src-w-aur-vdb)
  > “A user managed in AWS Secrets Manager.”
- **서울 리전** · [W-RDS-EP](sources.md#src-w-rds-ep)
  > “Asia Pacific (Seoul) | ap-northeast-2 | rds.ap-northeast-2.amazonaws.com”

</details>

Azure에서 볼 요건: [DB-04 기존 PostgreSQL + pgvector SQL 유지](categories/12-existing-db-path.md#db-04), [KO-01 띄어쓰기·조사가 달라도 같은 문서를 찾는 한국어 키워드 검색](categories/01-korean-search.md#ko-01), [HYB-05 같은 저장소 안에서 키워드와 벡터 하이브리드 검색](categories/05-hybrid-ranking.md#hyb-05), [SEC-03 트랜잭션·행 수준 보안(RLS)을 벡터 검색과 같은 DB에서 적용](categories/03-access-control-security.md#sec-03), [SYNC-01 원본 커밋을 즉시 검색 결과에 반영](categories/04-freshness-sync.md#sync-01), [DIM-01 3,072차원 벡터 인덱싱(정밀도 변경 허용)](categories/07-dimensions-embeddings.md#dim-01), [OPS-06 유휴 시간 비용 최소화(자동 정지·재개)](categories/11-operations-dr.md#ops-06), [AWS-03 Aurora와 같은 공유 스토리지 읽기 노드 구성 유지](categories/13-aws-migration.md#aws-03), [AWS-04 Aurora Serverless의 ACU 자동 조정과 0 ACU 자동 일시중지를 그대로 유지](categories/13-aws-migration.md#aws-04)

<a id="aws-bedrock-managed-kb"></a>
## Amazon Bedrock Managed Knowledge Base

수집, 청킹, 임베딩, 저장, 검색을 Bedrock이 모두 관리하는 RAG 서비스입니다. 2026년 6월에 GA가 되었습니다.

| 항목 | 내용 | 근거 |
|---|---|---|
| 형태 | 완전 관리형 RAG 서비스이며, 저장소는 Bedrock이 모두 관리합니다. 기본 커넥터는 S3, SharePoint, Confluence, Web Crawler, Google Drive, OneDrive, Custom 7개입니다. | [W-BKBM-WN](sources.md#src-w-bkbm-wn), [W-BKBM-BUILD](sources.md#src-w-bkbm-build) |
| 키워드·하이브리드·재정렬 | 항상 키워드와 의미 검색을 합친 하이브리드 검색을 하며, 의미 검색만 쓰는 모드는 없습니다. 의미 기반 재정렬 모델이 내장되어 있고 추가 요금이 없습니다. | [W-KENDRA](sources.md#src-w-kendra), [W-BKBM-BUILD](sources.md#src-w-bkbm-build) |
| 필터·권한 | 문서 필드나 속성에 필터를 걸 수 있지만, startsWith와 stringContains 메타데이터 필터는 지원하지 않습니다. 사용자별 권한을 검색에 반영하는 방법은 이 가이드가 찾은 문서에 설명이 없습니다. | [W-BKBM-TEST](sources.md#src-w-bkbm-test) |
| 운영·비용 | 저장한 양과 검색한 양에 대해서만 과금합니다. | [W-BKB-PRICE](sources.md#src-w-bkb-price) |
| 차원·임베딩 | 지원 임베딩 모델은 모두 1,024차원 float32 벡터를 씁니다. 기본 청킹은 약 300토큰 고정 크기이며 의미 기반 청킹은 지원하지 않습니다. | [W-KENDRA](sources.md#src-w-kendra) |
| 서울 리전 | 두 문서의 지원 리전 목록이 다릅니다. GA 공지는 아시아 태평양에서 시드니와 도쿄만 적고, 리전 문서는 뭄바이와 싱가포르도 적습니다. 두 목록 모두 서울은 없습니다. | [W-BKBM-REG](sources.md#src-w-bkbm-reg), [W-BKBM-WN](sources.md#src-w-bkbm-wn) |

<details><summary>근거 원문</summary>

- **형태** · [W-BKBM-WN](sources.md#src-w-bkbm-wn)
  > “Amazon Bedrock Managed Knowledge Base, a fully managed retrieval-augmented generation (RAG) service, is now generally available.”
- **형태** · [W-BKBM-BUILD](sources.md#src-w-bkbm-build)
  > “Managed completely by Bedrock.”
- **형태** · [W-BKBM-BUILD](sources.md#src-w-bkbm-build)
  > “7 native connectors (S3, SharePoint, Confluence, Web Crawler, Google Drive, OneDrive, Custom)”
- **키워드·하이브리드·재정렬** · [W-KENDRA](sources.md#src-w-kendra)
  > “The service always performs hybrid search (keyword plus semantic) and does not offer semantic-only search mode.”
- **키워드·하이브리드·재정렬** · [W-BKBM-BUILD](sources.md#src-w-bkbm-build)
  > “Comes with built-in managed semantic reranker optimized for accuracy and performance at no extra cost”
- **필터·권한** · [W-BKBM-TEST](sources.md#src-w-bkbm-test)
  > “You can apply filters to document fields/attributes to help you further improve the relevancy of responses.”
- **필터·권한** · [W-BKBM-TEST](sources.md#src-w-bkbm-test)
  > “The startsWith and stringContains metadata filters are not supported.”
- **운영·비용** · [W-BKB-PRICE](sources.md#src-w-bkb-price)
  > “You pay only for what you store and retrieve.”
- **차원·임베딩** · [W-KENDRA](sources.md#src-w-kendra)
  > “all fixed at 1024 dimensions with float32 vectors.”
- **차원·임베딩** · [W-KENDRA](sources.md#src-w-kendra)
  > “Default (fixed-size at approximately 300 tokens)”
- **차원·임베딩** · [W-KENDRA](sources.md#src-w-kendra)
  > “semantic chunking is not supported for managed knowledge bases.”
- **서울 리전** · [W-BKBM-REG](sources.md#src-w-bkbm-reg)
  > “ap-northeast-1 | Asia Pacific (Tokyo) | ap-south-1 | Asia Pacific (Mumbai) | ap-southeast-1 | Asia Pacific (Singapore)”
- **서울 리전** · [W-BKBM-WN](sources.md#src-w-bkbm-wn)
  > “Europe (Dublin, Frankfurt, London), and AWS GovCloud (US-West) Regions.”

</details>

Azure에서 볼 요건: [CHK-01 관리형 청킹(문장 경계·토큰 길이·overlap)](categories/08-chunking.md#chk-01), [CHK-03 장문 문서(수백만 자) 전체를 인덱서로 청킹·임베딩](categories/08-chunking.md#chk-03), [HYB-05 같은 저장소 안에서 키워드와 벡터 하이브리드 검색](categories/05-hybrid-ranking.md#hyb-05), [HYB-03 관리형 재정렬(reranker)로 상위 결과 순위 개선](categories/05-hybrid-ranking.md#hyb-03), [SEC-01 원본(SharePoint·ADLS·Blob) 문서 권한을 검색 결과에 상속](categories/03-access-control-security.md#sec-01), [REG-03 문서 레이아웃 추출을 Korea Central에서 처리](categories/09-data-residency-region.md#reg-03)

<a id="others"></a>
## 그 밖의 옵션

| 서비스 | 내용 | 이 가이드와의 관계 | 근거 |
|---|---|---|---|
| Amazon DocumentDB | 5.0 인스턴스 기반 클러스터에서 HNSW와 IVFFlat 벡터 인덱스를 제공합니다. 인덱스는 2,000차원까지이고, 인덱스 없이 16,000차원까지 저장합니다. | 이 가이드의 Azure DocumentDB와는 다른 제품입니다. 기존 MongoDB 호환 앱을 유지해야 하면 1단계 범위 확인의 기존 DB 경로로 봅니다. | [W-DOCDB-VEC](sources.md#src-w-docdb-vec) |
| Amazon MemoryDB | 최대 32,768차원 벡터 검색을 제공하며, 벡터 검색은 단일 샤드로 제한됩니다. | 메모리 기반 저장소입니다. Azure 쪽에서는 Azure Managed Redis를 캐시 역할로만 구분합니다. | [W-MDB-VEC](sources.md#src-w-mdb-vec) |
| Amazon ElastiCache(Valkey) | 최대 차원은 Serverless 4,096, 노드 기반 32,768입니다. 데이터 계층화 노드에서는 검색을 쓸 수 없습니다. | 캐시 서비스입니다. Azure 쪽에서는 Azure Managed Redis를 캐시 역할로만 구분합니다. | [W-EC-VEC](sources.md#src-w-ec-vec) |
| Amazon Neptune Analytics | 그래프마다 벡터 인덱스를 하나만 만들 수 있고, 차원은 1~65,535 사이에서 그래프를 만들 때 고정합니다. | 그래프 분석 서비스이며 이 가이드의 비교 범위 밖입니다. | [W-NEP-VEC](sources.md#src-w-nep-vec) |
| Amazon Kendra | 2026-06-30부터 유지 관리 모드이며 신규 고객을 받지 않습니다. 비슷한 기능으로 Bedrock Knowledge Bases를 안내합니다. | 기존 Kendra 고객은 Bedrock Managed Knowledge Base로 옮기는 경로가 문서에 있습니다. | [W-KENDRA](sources.md#src-w-kendra) |
| Bedrock Knowledge Bases의 벡터 저장소 | Bedrock Knowledge Bases는 OpenSearch Serverless, Pinecone, Redis Enterprise Cloud, RDS(Aurora PostgreSQL), MongoDB Atlas, Neptune Analytics, OpenSearch 관리형 클러스터, S3 Vectors를 저장소로 씁니다. | 저장소마다 검색 방식과 메타데이터 한도가 다르므로 위 서비스별 연동 항목을 함께 봅니다. | [W-BKB-STOR](sources.md#src-w-bkb-stor) |

비교 범위와 별도 역할은 [비교 범위](scope.md)에 있습니다.

<a id="ask-first"></a>
## AWS 고객과 먼저 확인할 것

- 지금 쓰는 서비스와 세대를 확인합니다. OpenSearch Serverless라면 NextGen인지 Classic인지에 따라 반영 간격과 유휴 비용이 다릅니다.
- S3 Vectors라면 인덱스 모드가 ENHANCED인지 CLASSIC인지 확인합니다. 필터 적용 시점과 전문 검색 가능 여부가 다릅니다.
- Bedrock Knowledge Bases를 거쳐 쓰는지 확인합니다. 저장소에 따라 의미 검색만 쓰거나 메타데이터 한도가 작아집니다.
- 한국어 키워드 검색을 무엇으로 하는지 확인합니다. Nori, S3 Vectors Korean 분석기, pg_bigm 중 어느 것인지와 사용자 사전을 쓰는지를 기록합니다.
- 문서 수준 보안처럼 엔진 안에서 권한을 거르는 기능에 기대는지 확인합니다.
- 유휴 시간에 0으로 줄어드는 과금이나 연결 시 자동 재개에 기대는지 확인합니다.

Azure로 옮길 때의 대응과 대체를 보류할 조건은 [AWS에서 옮길 때](aws-mapping.md)에 있습니다.

---

← [AWS에서 이전](categories/13-aws-migration.md) · **다음 단계** → [AWS에서 옮길 때](aws-mapping.md)

문서 근거 기준일 2026-12-17 · Azure 측정 2026-12-18~2026-12-20 · [읽는 법](reading.md) · [근거 출처](sources.md)
