<!-- 이 파일은 scripts/build.py 가 data/ 에서 생성합니다. 직접 수정하지 말고 data/ 를 고친 뒤 다시 생성하십시오. -->

# AWS에서 이전 — 요건 상세

> AWS 벡터 기능 10개의 Azure 대응은 같은 목적의 기능이 있는 것 4개, 조합으로 대응하는 것 3개, 같은 API·동작이 조건일 때 직접 대응이 어려운 것 3개입니다. 이 범주의 요건 4개는 AWS의 API, 엔진, 과금 방식을 그대로 유지해야 할 때만 고르는 조건입니다.

## 서비스별 이전 경로

AWS에서 쓰는 기능마다 Azure에서 검토할 구성입니다. 판정의 뜻과 남는 차이, 대체를 보류할 조건은 [AWS에서 옮길 때](../aws-mapping.md)에 있습니다.

| AWS 서비스 | 지금 쓰는 기능 | Azure 구성 | 판정 |
|---|---|---|---|
| OpenSearch | [OpenSearch Service에서 키워드와 벡터를 함께 검색](../aws-mapping.md#am-1) | AI Search의 BM25 + HNSW + RRF | 기능 대응 |
| Aurora/RDS PG | [RDS/Aurora PostgreSQL에서 pgvector SQL과 거리 연산자 유지](../aws-mapping.md#am-5) | Flexible Server와 HorizonDB의 같은 PostgreSQL·확장 버전에서 SQL 재생 | 기능 대응 |
| Aurora/RDS PG | [Aurora의 공유 스토리지와 읽기 확장](../aws-mapping.md#am-6) | HorizonDB writer·reader 구성. 독립 복제본도 허용하면 Flexible도 검토 | 기능 대응 |
| OpenSearch | [OpenSearch Serverless NextGen의 유휴 시 0 OCU 축소](../aws-mapping.md#am-8) | AI Search Serverless. 마지막 요청 10분 뒤 인덱스 컴퓨트가 0이 되고 저장 요금은 계속 납니다 | 기능 대응 |
| S3 Vectors | [S3 Vectors의 파일 연계 의미 검색·필터](../aws-mapping.md#am-3) | Blob/ADLS에 원본, AI Search에 청크·메타데이터·벡터. SQL이 필요하면 PostgreSQL에 저장 | 조합 필요 |
| Aurora/RDS PG | [Aurora·RDS PostgreSQL의 pg_bigm(2-gram) 한국어 전문 검색](../aws-mapping.md#am-9) | PG Flexible·HorizonDB에서는 pg_trgm 유사도나 외부 형태소 분석 결과를 simple 구성으로 색인합니다. 한국어 분석기가 필요하면 AI Search 한국어 분석기 필드를 둡니다 | 조합 필요 |
| Bedrock KB | [Bedrock Managed Knowledge Base의 관리형 수집, 청킹, 하이브리드 검색](../aws-mapping.md#am-10) | AI Search의 인덱서와 통합 벡터화로 수집하고, 하이브리드 검색과 semantic ranker로 검색합니다 | 조합 필요 |
| OpenSearch | [특정 OpenSearch DSL, 플러그인, 한국어 Nori 토큰열 유지](../aws-mapping.md#am-2) | Nori만 필요하면 Azure의 Elastic 파트너 서비스 또는 외부 분석기, 엔진까지 고정이면 같은 버전 OpenSearch 자체 운영(AKS) 검토 | 직접 대응 곤란 |
| S3 Vectors | [S3 벡터 버킷, PutVectors·QueryVectors, 같은 요청별 과금](../aws-mapping.md#am-4) | 검토한 Azure Storage 문서에서 같은 계약의 Blob 기능은 확인되지 않음 | 직접 대응 곤란 |
| Aurora/RDS PG | [Aurora serverless의 0~384 ACU 조정, 유휴 자동 일시중지, 연결 시 자동 재개](../aws-mapping.md#am-7) | 업무 시간이 고정된 개발 DB는 PG Flexible의 명시적 정지·시작이나 HorizonDB 풀의 정지·시작 예약 검토 | 직접 대응 곤란 |

## API, 엔진, 과금 방식을 그대로 유지해야 할 때

요건 4개를 질문, 서비스별 판정과 확인 방법, 적용 방법과 제약, 근거 원문 순서로 정리했습니다. 기호와 확인 방법은 [읽는 법](../reading.md)에 있습니다.

| ID | 요건 | 결정 단계 | AI Search | PG Flexible | HorizonDB |
|---|---|---|---|---|---|
| [AWS-01](#aws-01) | OpenSearch 쿼리 DSL·플러그인을 수정 없이 그대로 사용 | E3 | ❌<sup>†</sup> · 문서 | ❌<sup>†</sup> · 문서 | ❌<sup>†</sup> · 문서 |
| [AWS-02](#aws-02) | S3 Vectors 벡터 버킷 API와 요청별 과금을 그대로 유지 | E3 | ❌ · 문서 | ❌<sup>†</sup> · 문서 | ❌<sup>†</sup> · 문서 |
| [AWS-03](#aws-03) | Aurora와 같은 공유 스토리지 읽기 노드 구성 유지 | G11 | ❌<sup>†</sup> · 문서 | ◐ · 문서 | ✅ · 문서 |
| [AWS-04](#aws-04) | Aurora Serverless의 ACU 자동 조정과 0 ACU 자동 일시중지를 그대로 유지 | G1 | ◐ · [실측](../results.md#r-operations) | ❌ · 문서 | ❌ · [실측](../results.md#r-operations) |

<a id="aws-01"></a>
## AWS-01 · OpenSearch 쿼리 DSL·플러그인을 수정 없이 그대로 사용

**Amazon OpenSearch Service의 쿼리 DSL과 플러그인을 그대로 써야 합니다.**

결정 단계: [1단계 범위 확인 E3](../decision-tree.md#e3)

> 같은 엔진이 꼭 필요하다면 이 표의 6개 서비스 밖에서 Azure의 Elastic 파트너 서비스나 AKS 위 OpenSearch 자체 운영을 기술적으로 검토할 수 있습니다. Elastic 파트너 서비스는 OpenSearch와 다른 제품입니다. 자체 운영은 버전, 패치, 샤드 복구, 백업, 장애 대응을 직접 맡아야 하며, 관리형 서비스만 허용된다면 제외됩니다.

**같은 목적만 필요하면** OpenSearch와 같은 검색 기능이 목적이면 키워드와 벡터 하이브리드, 한국어 키워드 검색, 필터 요건으로 비교합니다. AWS 대응: [OpenSearch Service에서 키워드와 벡터를 함께 검색](../aws-mapping.md#am-1), [OpenSearch Serverless NextGen의 유휴 시 0 OCU 축소](../aws-mapping.md#am-8). 기능 요건: [HYB-05 같은 저장소 안에서 키워드와 벡터 하이브리드 검색](05-hybrid-ranking.md#hyb-05), [KO-01 띄어쓰기·조사가 달라도 같은 문서를 찾는 한국어 키워드 검색](01-korean-search.md#ko-01), [ALG-05 조건에 맞는 문서가 0.1~1%인 필터에서 k건 확보](06-vector-algorithms-filters.md#alg-05).

| 서비스 | 판정 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|---|
| AI Search | ❌ 미지원<sup>†</sup> | 문서 | 기존 요청을 그대로 받는 대체 엔드포인트가 아닙니다. 요청을 키워드, 벡터, 필터, 정렬로 나눠 다시 구현합니다. | — |
| PG Flexible | ❌ 미지원<sup>†</sup> | 문서 | 인터페이스가 다릅니다. | — |
| HorizonDB | ❌ 미지원<sup>†</sup> | 문서 | 인터페이스가 다릅니다. | — |

<details><summary>근거 원문</summary>

- **AI Search** · 공식 문서 · [A3](../sources.md#src-a3) (2026-11-17) AI Search는 자체 쿼리 방식을 쓰고, 여러 결과를 RRF로 합칩니다.
  > “Reciprocal Rank Fusion (RRF) is an algorithm that evaluates search scores from multiple previously ranked results to produce a single, unified result set.”
  > “RRF is used when two or more queries execute in parallel, such as hybrid queries and multiple vector queries.”
- **AI Search** · 설계 해석 · OpenSearch DSL 호환 엔드포인트가 아닙니다.
- **PG Flexible** · 설계 해석 · OpenSearch DSL을 받지 않습니다.
- **PG Flexible** · 공식 문서 · [N-IN-05](../sources.md#src-n-in-05) (2026-12-18) PostgreSQL 인터페이스는 SQL 언어 기반입니다.
  > “It supports a large part of the SQL standard and offers many modern features:”
- **PG Flexible** · 공식 문서 · [P9](../sources.md#src-p9) (2026-12-17) pgvector는 Postgres용 오픈소스 벡터 유사도 검색 확장입니다.
  > “Open-source vector similarity search for Postgres”
- **HorizonDB** · 설계 해석 · OpenSearch DSL을 받지 않습니다.
- **HorizonDB** · 공식 문서 · [H1](../sources.md#src-h1) (2026-11-30) HorizonDB는 PostgreSQL 기반 서비스이며 벡터 임베딩을 네이티브로 지원한다고 명시합니다.
  > “Azure HorizonDB is a cloud-native, fully managed, AI-ready database service built on PostgreSQL.”
  > “native support for vector embeddings”
- **HorizonDB** · 공식 문서 · [N-HZ-05](../sources.md#src-n-hz-05) (2026-11-19) HorizonDB는 PostgreSQL 호환 서비스입니다.
  > “Azure HorizonDB is a cloud-native, fully managed, PostgreSQL-compatible database service for mission-critical workloads.”

</details>

<a id="aws-02"></a>
## AWS-02 · S3 Vectors 벡터 버킷 API와 요청별 과금을 그대로 유지

**PutVectors, QueryVectors 같은 벡터 버킷 API와 과금 구조를 그대로 유지해야 합니다.**

결정 단계: [1단계 범위 확인 E3](../decision-tree.md#e3)

> 검토한 Azure Storage 문서에서는 같은 계약을 제공하는 Blob 기능을 찾지 못했습니다. 이것이 모든 Azure 서비스에 그런 기능이 없다는 증명은 아닙니다. 앱 어댑터로 호출 형태를 감쌀 수는 있지만 운영과 과금까지 같아지지는 않습니다.

**같은 목적만 필요하면** 파일과 연계한 의미 검색과 필터가 목적이면 원본은 Blob이나 ADLS에 두고, 청크와 벡터는 AI Search나 PostgreSQL에 두는 구성으로 비교합니다. AWS 대응: [S3 Vectors의 파일 연계 의미 검색·필터](../aws-mapping.md#am-3). 기능 요건: [SYNC-03 청크 수 감소·원본 삭제 시 구버전 청크 잔존 0건](04-freshness-sync.md#sync-03), [ALG-05 조건에 맞는 문서가 0.1~1%인 필터에서 k건 확보](06-vector-algorithms-filters.md#alg-05), [CAP-01 1,536차원 float32 100만 청크(원시 6.144 GB)를 상시 온라인 검색](10-scale-capacity.md#cap-01), [CAP-02 테넌트별 작은 인덱스에 간헐적 질의(서버리스)](10-scale-capacity.md#cap-02).

| 서비스 | 판정 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|---|
| AI Search | ❌ 미지원 | 문서 | Blob 또는 ADLS에 둔 원본과 AI Search 청크 인덱스를 조합해 검색 기능만 대응합니다. | — |
| PG Flexible | ❌ 미지원<sup>†</sup> | 문서 | 검색 기능은 PostgreSQL 저장 경로로 대응하지만 API와 과금 방식은 다릅니다. | — |
| HorizonDB | ❌ 미지원<sup>†</sup> | 문서 | 검색 기능은 PostgreSQL 저장 경로로 대응하지만 API와 과금 방식은 다릅니다. | — |

<details><summary>근거 원문</summary>

- **AI Search** · 공급자 발표 · [AZ-STOR-BLOG](../sources.md#src-az-stor-blog) (2026-12-09) December 9 Storage 기능 발표에서 벡터 버킷 계약은 찾지 못했습니다. 기능이 없다는 사실은 인용으로 증명할 수 없습니다.
  > “December 9”
  > “At Microsoft Ignite 2026, we introduced the Azure AI core”
- **PG Flexible** · 설계 해석 · S3 Vectors API와 요청별 과금 구조가 아닙니다.
- **PG Flexible** · 공식 문서 · [P9](../sources.md#src-p9) (2026-12-17) pgvector는 Postgres용 오픈소스 벡터 유사도 검색 확장입니다.
  > “Open-source vector similarity search for Postgres”
- **PG Flexible** · 공식 문서 · [N-IN-07](../sources.md#src-n-in-07) (2026-12-09) Flexible Server 과금 계층은 프로비저닝한 컴퓨트, 메모리, 스토리지에 따라 정해지며 요청별 과금이 아닙니다.
  > “The pricing tier depends on the compute, memory, and storage you provision.”
- **PG Flexible** · 공식 문서 · [N-IN-04](../sources.md#src-n-in-04) (2026-01-09) 서버를 중지하면 컴퓨트 계층 과금이 즉시 멈춥니다. 즉 과금은 서버 실행 상태에 따릅니다.
  > “The compute tier billing stops immediately when you stop the server.”
- **HorizonDB** · 설계 해석 · S3 Vectors API와 요청별 과금 구조가 아닙니다.
- **HorizonDB** · 공식 문서 · [H1](../sources.md#src-h1) (2026-11-30) HorizonDB는 PostgreSQL 기반이며 벡터 임베딩을 네이티브로 지원한다고 명시합니다.
  > “native support for vector embeddings”
- **HorizonDB** · 공식 문서 · [N-HZ-05](../sources.md#src-n-hz-05) (2026-11-19) HorizonDB는 PostgreSQL 호환 서비스입니다.
  > “Azure HorizonDB is a cloud-native, fully managed, PostgreSQL-compatible database service for mission-critical workloads.”

</details>

<a id="aws-03"></a>
## AWS-03 · Aurora와 같은 공유 스토리지 읽기 노드 구성 유지

**Aurora처럼 공유 스토리지에 읽기 노드를 붙여 확장해야 합니다.**

결정 단계: [2단계 필수 기능 G11](../decision-tree.md#g11)

> 기능 대응은 공유 스토리지와 읽기 확장에 한정합니다. 연결 분산, 복제 지연, 장애 시 재접속, 리전 간 구성은 별도로 판정합니다. Aurora 리더 엔드포인트는 개별 질의가 아니라 연결 단위로 분산합니다.

**같은 목적만 필요하면** HorizonDB는 공유 스토리지 위에 읽기 노드를 두는 구성으로 이 요건을 지원합니다. 읽기 확장이 목적이면 PG Flexible 읽기 복제본도 읽기 확장 요건으로 비교합니다. AWS 대응: [Aurora의 공유 스토리지와 읽기 확장](../aws-mapping.md#am-6). 기능 요건: [OPS-04 읽기 확장(읽기 노드·복제본 추가)](11-operations-dr.md#ops-04).

| 서비스 | 판정 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|---|
| AI Search | ❌ 미지원<sup>†</sup> | 문서 | DB 읽기 노드를 구성하는 서비스가 아닙니다. | — |
| PG Flexible | ◐ 부분 지원 | 문서 | 공유 스토리지가 아닌 독립 복제본을 허용한다면 읽기 복제본으로 확장합니다. | — |
| HorizonDB | ✅ 지원 | 문서 | 공유 스토리지 위에 쓰기 노드와 최대 15개의 읽기 노드를 두는 구성을 사용합니다. | — |

<details><summary>근거 원문</summary>

- **AI Search** · 설계 해석 · 검색 서비스라 해당하지 않습니다.
- **AI Search** · 공식 문서 · [N-IN-03](../sources.md#src-n-in-03) (2026-11-09) AI Search는 데이터를 AI에 연결하는 완전관리형 클라우드 서비스로 설명됩니다. 데이터베이스 읽기 노드 구성에 대한 설명은 없습니다.
  > “Foundry IQ (Azure AI Search) is a fully managed, cloud-hosted service that connects your data to AI.”
- **PG Flexible** · 공식 문서 · [P11](../sources.md#src-p11) (2026-07-16) 읽기 복제본은 주 서버 직속 5개, 계단식 복제본을 포함해 30개까지 둘 수 있습니다.
  > “You can replicate from the primary server to up to five replicas.”
  > “Streaming replication by using replication slots is the default operation mode.”
- **HorizonDB** · 공식 문서 · [H1](../sources.md#src-h1) (2026-11-30) 모든 노드가 데이터 사본 하나를 공유하며, 읽기 노드는 최대 15개입니다.
  > “All nodes in the cluster share a single copy of your data.”
  > “A cluster can have one writer node and up to 15 reader nodes in total, across all its pools.”
- **HorizonDB** · 공식 문서 · [W-AUR-STOR](../sources.md#src-w-aur-stor) (2026-12-21) Aurora는 공유 스토리지 구조로 데이터를 DB 인스턴스와 분리합니다.
  > “The Aurora shared storage architecture makes your data independent from the DB instances”
  > “Instead, the DB instance connects to the shared volume that”

</details>

<a id="aws-04"></a>
## AWS-04 · Aurora Serverless의 ACU 자동 조정과 0 ACU 자동 일시중지를 그대로 유지

**Aurora Serverless처럼 워크로드에 따라 ACU가 조정되고, 사용자 연결이 없는 시간이 정해진 만큼 지나면 0 ACU로 자동 일시중지되어야 합니다.**

결정 단계: [2단계 필수 기능 G1](../decision-tree.md#g1)

> 0 ACU 자체가 필수라면 대체를 보류합니다. Aurora 자동 일시중지에는 최소 용량 0 ACU 설정과 연결 상태 같은 조건이 있습니다.

**같은 목적만 필요하면** 쓰지 않는 시간의 비용을 줄이는 것이 목적이면 AI Search Serverless나 정지와 시작 예약을 유휴 비용과 간헐적 질의 요건으로 비교합니다. AWS 대응: [OpenSearch Serverless NextGen의 유휴 시 0 OCU 축소](../aws-mapping.md#am-8), [Aurora serverless의 0~384 ACU 조정, 유휴 자동 일시중지, 연결 시 자동 재개](../aws-mapping.md#am-7). 기능 요건: [OPS-06 유휴 시간 비용 최소화(자동 정지·재개)](11-operations-dr.md#ops-06), [CAP-02 테넌트별 작은 인덱스에 간헐적 질의(서버리스)](10-scale-capacity.md#cap-02).

| 서비스 | 판정 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|---|
| AI Search | ◐ 부분 지원 | [실측](../results.md#r-operations) | Serverless는 워크로드에 따라 컴퓨트와 저장소를 자동으로 조정합니다. 인덱스는 마지막 요청 10분 뒤 비활성화되어 컴퓨트 사용량이 0이 되고, 저장 요금은 계속 납니다. 12분 유휴 뒤 첫 질의는 이번 측정에서 평소 범위 안에서 응답했습니다. | 서비스 단위 일시중지와 ACU 같은 최소·최대 용량 지정은 없습니다.<br>Dedicated 티어는 서비스를 만든 뒤부터 상시 고정비가 발생합니다.<br>Serverless의 인덱스 크기 한도와 지원 기능은 테넌트별 작은 인덱스 요건에서 확인합니다.<br>유휴 뒤 첫 질의 측정은 문서 12개 규모이며, 큰 벡터 인덱스의 재활성 지연은 측정하지 않았습니다. |
| PG Flexible | ❌ 미지원 | 문서 | 업무 시간이 고정된 개발 DB라면 명시적 정지와 시작으로 대신할 수 있는지 검토합니다. 이 방식은 유휴 시간 비용 최소화 요건에서 다룹니다. | 예약 정지는 워크로드에 따른 용량 조정이나 자동 재개가 아닙니다. |
| HorizonDB | ❌ 미지원 | [실측](../results.md#r-operations) | vCore와 노드 수는 사용자가 정합니다. 문서는 예측 가능한 피크 전에 읽기 노드나 vCore를 늘렸다가 줄이고, 예측할 수 없는 부하에는 여유 용량과 CPU, 연결 수 경보로 대응하라고 안내합니다. 실제 서버의 작업 목록에는 풀의 정지, 시작, 재시작만 있었고 자동 확장이나 자동 일시중지 작업은 없었습니다. 유휴 비용은 풀 정지와 시작 예약으로 줄입니다. | 컴퓨트 설정은 풀 단위로 구성되며, 풀의 모든 노드에 같은 설정이 적용됩니다.<br>읽기 노드 확장은 풀의 노드 수를 늘리는 방식으로 설명됩니다.<br>Fabric HorizonDB(Public Preview)는 자동 일시중지를 제공하지만 Azure HorizonDB와 다른 제품이므로 GA 후 재확인합니다. |

<details><summary>근거 원문</summary>

- **AI Search** · 공식 문서 · [A16](../sources.md#src-a16) (2026-12-17) Dedicated는 서비스를 만든 뒤부터 상시 고정비가 발생합니다.
  > “After you create a service, the billing rate becomes both a fixed cost of running the service around the clock, and an incremental cost if you choose to add more capacity.”
- **AI Search** · 공식 문서 · [A16](../sources.md#src-a16) (2026-12-17) Serverless는 워크로드에 따라 자동으로 확장하고 사용한 자원만 과금한다고 설명합니다.
  > “The Serverless pricing model is a consumption-based offering that automatically scales compute and storage based on your workload.”
  > “allowing you to pay only for the resources you use.”
- **AI Search** · 공식 문서 · [A-SLCOST](../sources.md#src-a-slcost) (2026-12-03) 인덱스는 마지막 질의나 색인 요청 뒤 10분 동안 활성 상태이고, 비활성 인덱스의 컴퓨트 사용량은 0이 됩니다. 저장 요금은 사용 여부와 관계없이 계속 과금됩니다.
  > “An index stays active for 10 minutes after its last query or indexing request before it goes inactive.”
  > “The compute usage for inactive indexes scales to zero.”
  > “Storage is billed separately based on index size on disk and continues whether or not an index is in use.”
- **AI Search** · 공식 문서 · [A-FAQ](../sources.md#src-a-faq) (2026-03-25) 서비스를 일시중지할 수는 없습니다.
  > “You can't pause a Foundry IQ service.”
- **AI Search** · Azure 측정 · Serverless 서비스에서 마지막 요청 뒤 12분을 기다린 첫 질의가 두 번 모두 200으로 237밀리초와 250밀리초였고, 연속 질의 중앙값 170밀리초와 비슷했습니다. ([확인 결과](../results.md#r-operations))
- **PG Flexible** · 공식 문서 · [P-STOP](../sources.md#src-p-stop) (2026-12-17) 서버는 명령으로 정지하며, 수동으로 시작하지 않으면 7일 후 자동으로 시작됩니다.
  > “Server will be automatically started after 7 days if you do not perform a manual start operation”
  > “Use the az postgres flexible-server stop command to stop the compute of a started server.”
- **PG Flexible** · 공식 문서 · [W-AUR-PAUSE](../sources.md#src-w-aur-pause) (2026-12-21) Aurora 자동 일시중지의 조건입니다.
  > “Aurora serverless DB instances can automatically pause after a period with no user connections, and”
  > “You can specify that Aurora serverless DB instances scale down to zero ACUs and automatically pause”
- **HorizonDB** · 공식 문서 · [H1](../sources.md#src-h1) (2026-11-30) 컴퓨트는 풀 단위로 구성하며, 풀의 모든 노드는 같은 설정을 받는다고 설명합니다.
  > “You configure compute at the pool level”
- **HorizonDB** · 공식 문서 · [N-HZ-06](../sources.md#src-n-hz-06) (2026-10-30) 읽기 확장은 사용자가 풀의 노드 수를 늘리는 방식으로 설명되며, 자동 확장 문구는 없습니다.
  > “You can scale out by increasing the node count of the pool that contains reader nodes:”
- **HorizonDB** · 공식 문서 · [H-SCALE](../sources.md#src-h-scale) (2026-11-08) 컴퓨트 확장은 사용자가 vCore 수를 선택하는 방식으로 설명됩니다.
  > “Select the number of vCores you want under Compute.”
- **HorizonDB** · 공식 문서 · [H-WAF](../sources.md#src-h-waf) (2026-11-17) 예측 가능한 피크에는 미리 읽기 노드나 vCore를 늘렸다가 줄이고, 예측할 수 없는 부하에는 여유 용량을 두고 CPU와 연결 수 경보로 용량을 늘리라고 안내합니다.
  > “For scheduled or predictable peaks, such as month-end processing or a product launch, add reader nodes or vCores ahead of the peak and remove them afterward, and automate the change with the Azure CLI or your deployment pipeline.”
  > “For unpredictable load, keep enough headroom on the writer node and the reader nodes to absorb a spike, and alert on CPU and connection thresholds so you can add capacity before users notice.”
- **HorizonDB** · Azure 측정 · 공급자 작업 목록에는 풀의 start, stop, restart만 있었고 자동 확장이나 일시중지 작업은 없었습니다. ([확인 결과](../results.md#r-operations))
- **HorizonDB** · 공식 문서 · [F-HZ-COMPUTE](../sources.md#src-f-hz-compute) (2026-11-06) Fabric HorizonDB는 Public Preview이며, scale to zero를 켜면 유휴 시 자동 일시중지되고 같은 엔드포인트로 연결하면 재개됩니다. Azure HorizonDB와는 다른 제품입니다.
  > “Fabric HorizonDB is in public preview.”
  > “Where scale to zero is enabled, an idle database can pause automatically.”
  > “A connection through the same endpoint resumes a paused database.”

</details>


---

← [기존 DB 활용 예외](12-existing-db-path.md) · **다음 단계** → [AWS 벡터 서비스](../aws-services.md)

문서 근거 기준일 2026-12-17 · Azure 측정 2026-12-18~2026-12-20 · [읽는 법](../reading.md) · [근거 출처](../sources.md)
