<!-- 이 파일은 scripts/build.py 가 data/ 에서 생성합니다. 직접 수정하지 말고 data/ 를 고친 뒤 다시 생성하십시오. -->

# Azure AI Search (Foundry IQ) — 요건별 판정

> BM25 검색, HNSW와 정확 검색 방식의 벡터 검색, RRF 하이브리드, semantic ranker(의미 기반 재정렬)를 제공하는 관리형 검색 서비스입니다. 원본은 Blob/ADLS나 DB에 두고, 인덱서 또는 push 방식으로 색인합니다.

- 유형: 검색용 사본을 두는 검색 엔진
- 역할: 신규 비정형 문서 RAG의 비교·결정 트리·PoC 대상입니다.

## 공식 문서의 주요 조건

- 벡터 필드당 최대 4,096차원을 지원합니다. ([A1](../sources.md#src-a1))
- 티어는 Free, Basic, Standard(S1~S3, S3 HD 포함), Storage Optimized(L1, L2)와 Serverless가 있습니다. Free는 기능이 제한됩니다. 파티션당 벡터 인덱스 한도와 전체 저장 한도는 티어마다 다르고, 생성 시기와 리전에 따라서도 다릅니다. ([A1](../sources.md#src-a1), [A16](../sources.md#src-a16))
- 자동 리전 간 복제나 셀프서비스 복원 기능이 없습니다. 그래서 원본과 재색인 방법, 전환 경로를 갖춰야 합니다. ([A17](../sources.md#src-a17))
- 최신 stable REST API 버전이 기능 문서에는 2026-10-01로, API 버전 목록에는 2026-04-01로 서로 다르게 적혀 있습니다. ([A-REST](../sources.md#src-a-rest))

## ❌ 미지원 (12)

| 요건 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|
| [SEC-03 트랜잭션·행 수준 보안(RLS)을 벡터 검색과 같은 DB에서 적용](../categories/03-access-control-security.md#sec-03)<sup>†</sup> | 문서 | DB와 별개인 색인, 즉 검색 사본입니다. 별도 색인이 허용되지 않으면 AI Search만으로 구성하는 방안은 제외합니다. | 공식 문서는 문자열 기반 OData 필터가 인증이나 인가 기능이 아니라고 명시합니다. |
| [SYNC-01 원본 커밋을 즉시 검색 결과에 반영](../categories/04-freshness-sync.md#sync-01)<sup>†</sup> | [문서+실측](../results.md#r-sync) | 인덱서나 push로 비동기 색인하는 검색 사본입니다. 커밋 즉시 검색되어야 한다면 DB 경로가 필요합니다. | DB 원장에서 다시 인가하면 권한 밖 노출은 막을 수 있지만, 아직 색인되지 않은 새 문서는 찾지 못합니다. |
| [ALG-03 IVFFlat 계열 인덱스(lists·probes)](../categories/06-vector-algorithms-filters.md#alg-03) | 문서 | AI Search는 HNSW와 정확 검색만 제공하므로 IVFFlat 인덱스를 옮길 경로가 없습니다. | — |
| [ALG-04 DiskANN 알고리즘 지정(메모리 예산 내 대용량)](../categories/06-vector-algorithms-filters.md#alg-04) | 문서 | DiskANN은 제공하지 않습니다. 메모리를 줄이는 것이 목적이라면 양자화를 대안으로 검토합니다. | — |
| [OPS-07 VNet 주입·내장 연결 풀러(PgBouncer)](../categories/11-operations-dr.md#ops-07)<sup>†</sup> | [실측](../results.md#r-operations) | AI Search는 고객 VNet 밖에서 운영되는 PaaS이며, VNet 주입과 내장 연결 풀러 개념이 없습니다. 들어오는 연결은 프라이빗 엔드포인트로, 검색 서비스가 원본에 나가는 연결은 공유 사설 링크로 격리합니다. | 프라이빗 엔드포인트는 VNet의 클라이언트가 Private Link로 접근하는 방식이며 VNet 주입과 다릅니다.<br>인덱서가 VNet 안의 원본을 읽으려면 공유 사설 링크와 대상 리소스의 연결 승인이 필요합니다. |
| [DB-01 기존 Cosmos DB for NoSQL 문서·파티션 키 유지](../categories/12-existing-db-path.md#db-01)<sup>†</sup> | 문서 | API와 데이터 모델이 다릅니다. 검색용 사본을 두어 병행할 수 있습니다. | — |
| [DB-02 기존 MongoDB 호환 앱 유지](../categories/12-existing-db-path.md#db-02)<sup>†</sup> | 문서 | API가 다릅니다. | — |
| [DB-03 기존 SQL Server(T-SQL) 앱 유지](../categories/12-existing-db-path.md#db-03)<sup>†</sup> | 문서 | API가 다릅니다. | — |
| [DB-04 기존 PostgreSQL + pgvector SQL 유지](../categories/12-existing-db-path.md#db-04)<sup>†</sup> | 문서 | SQL 인터페이스가 아닙니다. | — |
| [AWS-01 OpenSearch 쿼리 DSL·플러그인을 수정 없이 그대로 사용](../categories/13-aws-migration.md#aws-01)<sup>†</sup> | 문서 | 기존 요청을 그대로 받는 대체 엔드포인트가 아닙니다. 요청을 키워드, 벡터, 필터, 정렬로 나눠 다시 구현합니다. | — |
| [AWS-02 S3 Vectors 벡터 버킷 API와 요청별 과금을 그대로 유지](../categories/13-aws-migration.md#aws-02) | 문서 | Blob 또는 ADLS에 둔 원본과 AI Search 청크 인덱스를 조합해 검색 기능만 대응합니다. | — |
| [AWS-03 Aurora와 같은 공유 스토리지 읽기 노드 구성 유지](../categories/13-aws-migration.md#aws-03)<sup>†</sup> | 문서 | DB 읽기 노드를 구성하는 서비스가 아닙니다. | — |

## 🔧 대체 구성 (7)

| 요건 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|
| [KO-02 기존 분석기(Nori 사전·사용자 사전·품사 규칙)와 같은 토큰열](../categories/01-korean-search.md#ko-02) | 문서 | 고객이 사용할 권리가 있는 같은 버전의 분석기를 외부에서 문서와 질의에 모두 실행합니다. 그 결과는 토큰 경계를 보존하는 별도 필드에 색인하고, 원문은 인용용으로 유지합니다. | ko.lucene이라는 이름이나 CJK 지원 문구만으로 Nori와 동등하다고 판단하지 않습니다.<br>품사, 오프셋, 구문 위치, 복합어 토큰 그래프가 필요하다면 토큰을 공백으로 이어 붙인 문자열로는 같은 결과를 낼 수 없습니다.<br>사전을 바꾸면 재색인이 필요할 수 있습니다. |
| [SEC-02 '전체 허용 후 특정 사용자·그룹 제외'(Deny) 규칙 유지](../categories/03-access-control-security.md#sec-02) | 문서 | 기본 제공 ACL만으로 처리하지 않고, 앱 보안 필터나 DB 원장 재인가를 함께 씁니다. | 기본 제공 ACL은 허용(Allow) 항목의 합집합으로 계산합니다.<br>Other(전체)로 넓게 허용한 뒤 특정 사용자나 그룹을 빼는 규칙(implicit blocklist)은 지원하지 않는다고 문서에 명시되어 있습니다.<br>일반적인 명시적 Deny ACE를 어떻게 처리하는지는 문서에 없어 알 수 없습니다. |
| [SYNC-02 검색 사본 갱신 전에도 권한 회수 즉시 적용](../categories/04-freshness-sync.md#sync-02)<sup>†</sup> | 문서 | 검색 단계부터 권한을 제한합니다. 회수가 즉시 적용되어야 한다면 후보 ID를 최신 원장에서 다시 인가한 뒤 본문과 인용을 반환합니다. 원장에 접근할 수 없으면 본문, 요약, 인용을 반환하지 않습니다. | SharePoint 상속 권한 변경이 반영되는 시점과 일반 Blob RBAC의 캐시 지연을 고려해야 합니다. |
| [SYNC-04 메타데이터만 자주 부분 갱신하면서 벡터 비저장(stored:false)으로 디스크 절감](../categories/04-freshness-sync.md#sync-04) | [문서+실측](../results.md#r-sync) | stored:false를 쓰지 않습니다. 쓴다면 부분 갱신을 금지하고, 벡터를 포함한 전체 문서를 다시 보내는 래퍼를 반드시 거치게 합니다. | stored:false 필드가 있는 문서를 merge나 mergeOrUpload로 갱신할 때 벡터를 함께 보내지 않으면, 기존 벡터가 오류나 경고 없이 사라집니다.<br>stored:false는 필드를 만들 때만 지정할 수 있고 retrievable:false와 함께 써야 합니다. 시맨틱 청킹 가이드의 예시 JSON은 이 조건과 맞지 않으므로 그대로 복사하지 않습니다. |
| [HYB-02 기존 점수 정규화·가중합·최소 점수 컷오프 방식 유지](../categories/05-hybrid-ranking.md#hyb-02) | 문서 | RRF 순위를 기준으로 관련성 기준과 컷오프를 새로 정하고, 같은 정답 집합으로 다시 측정합니다. | RRF는 순위를 합치는 방식이므로 기존의 점수 가중합이나 컷오프와 같지 않습니다. |
| [ALG-06 조인·RLS 권한 조건을 벡터 탐색 중에 처리](../categories/06-vector-algorithms-filters.md#alg-06)<sup>†</sup> | 문서 | 권한 정보를 검색 문서의 필터 가능(filterable) 필드에 복사해 두고 preFilter(검색 전 필터)로 적용합니다. | — |
| [OPS-02 리전 간 DR(자동 복제 또는 셀프서비스 복원)](../categories/11-operations-dr.md#ops-02) | 문서 | 원본을 보관해 두고, 다른 리전의 검색 서비스로 재색인한 뒤 전환하는 경로를 둡니다. 실질 RTO는 전체 재색인에 걸리는 시간으로 측정합니다. | 리전 간 자동 복제나 셀프서비스 복원 기능이 없습니다. |

## ◐ 부분 지원 (13)

| 요건 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|
| [SEC-01 원본(SharePoint·ADLS·Blob) 문서 권한을 검색 결과에 상속](../categories/03-access-control-security.md#sec-01) | 문서 | 기본 제공 문서 수준 접근 제어(permissionFilter)로 SharePoint ACL, ADLS Gen2의 ACL과 RBAC, 일반 Blob 컨테이너 RBAC를 수집해 질의할 때 적용합니다. | 원본마다 적용 단위가 다릅니다. 일반 Blob은 파일별 ACL이 아니라 컨테이너 RBAC로 적용됩니다.<br>text, markdown, json 파싱 모드에서는 권한을 수집하지 않습니다.<br>예전 preview API 버전의 인덱서가 지원하지 않는 방식으로 권한을 매핑하면 2027-03-08부터 HTTP 400 오류가 반환됩니다.<br>원본 권한 변경은 질의 시점에 평가되지 않고 권한 동기화를 거쳐 인덱스에 반영됩니다. 동기화가 처리되기 전에는 이전에 색인한 ACL로 결과가 걸러질 수 있습니다.<br>SharePoint는 상속 권한 변경이 반영되는 시점을, 일반 Blob은 캐시 지연을 확인해야 합니다. |
| [SEC-05 기밀 컴퓨팅(Confidential Compute) 필수](../categories/03-access-control-security.md#sec-05) | 문서 | Confidential Compute를 켜면 semantic ranker(의미 기반 재정렬), agentic retrieval, query rewrite, skillset 실행이 제한됩니다. 이 기능들 없이 설계합니다. | — |
| [SYNC-03 청크 수 감소·원본 삭제 시 구버전 청크 잔존 0건](../categories/04-freshness-sync.md#sync-03) | [문서+실측](../results.md#r-sync) | 인덱스 프로젝션으로 부모 문서와의 연결을 유지합니다. 또는 앱 push 경로에서 원본 ID, 버전, 청크 ID 목록을 관리하고 명시적으로 삭제합니다. 삭제 추적은 첫 수집 전에 설계합니다. | Blob 변경·삭제 추적 문서는 1:N 파싱에 삭제 정책이 적용되지 않는다고 설명합니다. 반면 인덱스 프로젝션 문서는 부모를 삭제하면 자식 청크도 삭제할 수 있다고 설명하므로, 경로마다 실측해야 합니다.<br>인덱스 프로젝션에서는 원문이 짧아져 청크가 줄면 해당 자식 문서가 삭제됩니다. 부모 문서 전체가 삭제되면 데이터 원본의 dataDeletionDetectionPolicy가 삭제를 감지할 때만 자식 문서가 삭제됩니다.<br>문서 지침에 따라 부모 키 필드에는 필드 매핑을 만들지 않습니다.<br>HTTP 207 부분 성공이면 실패한 항목만 다시 보냅니다. 늦게 도착한 구버전이 삭제된 문서를 되살리지 않도록 막아야 합니다. |
| [HYB-04 구절(phrase)·퍼지(오타) 검색](../categories/05-hybrid-ranking.md#hyb-04) | 문서 | 구절(phrase) 검색은 단순 쿼리 구문과 전체 Lucene 구문에서 모두 지원됩니다. 퍼지 검색(~)은 전체 Lucene 구문에서만 지원되고, 단어 하나씩에만 적용됩니다. 따옴표 구절 검색과 퍼지 검색을 한 쿼리에서 함께 쓰는 방법은 문서에서 찾을 수 없습니다. | 단순 쿼리 구문에는 퍼지 검색이 없으므로 전체 Lucene 구문을 써야 합니다.<br>퍼지 검색은 따옴표로 묶은 구절에는 적용되지 않고 단어 단위로만 적용됩니다.<br>와일드카드 쿼리와 퍼지 쿼리의 검색어는 분석기를 거치지 않으므로 일반 전문 검색과 처리 방식이 다릅니다. |
| [CHK-02 한국어 청크 크기를 토큰 기준으로 제어](../categories/08-chunking.md#chk-02)<sup>†</sup> | 문서 | 토큰 단위 분할(Preview)을 쓰거나, 문자 단위로 자를 때는 한국어의 문자당 토큰 비율로 환산해 크기를 정합니다. | cl100k 토크나이저로 재면 한국어 규정 문장은 토큰당 약 1.0자였고, 영어는 5.2자였습니다.<br>따라서 문자 단위 2,000자가 한국어에서는 약 2,000토큰이 될 수 있습니다.<br>표본이 1개이므로 고객 문서로 다시 계산합니다. |
| [CHK-03 장문 문서(수백만 자) 전체를 인덱서로 청킹·임베딩](../categories/08-chunking.md#chk-03) | 문서 | 티어별 추출 문자 상한 안에서 수집하고, 상한을 넘는 문서는 앱에서 미리 나누거나 티어를 올립니다. 청크 크기는 설계 단계에서 임베딩 스킬 입력 한도인 8,000토큰 안으로 맞춥니다. 넘으면 오류가 납니다. | UTF-16 기준 추출 문자 상한은 Free 256K자, Basic 512K자, S1·L1·L2 4M자, S2 8M자, S3와 Serverless 16M자입니다.<br>파일 크기 한도는 Basic 16 MB, S1 128 MB, S2 이상과 Serverless 256 MB입니다.<br>상한을 넘으면 인덱서는 'Truncated extracted text' 경고를 내고, 잘린 부분은 색인하지 않습니다.<br>이 내용을 다룬 오류·경고 문서는 Free 32,000자, Basic 64,000자로 적어 한도 페이지의 256,000자, 512,000자와 다릅니다.<br>추출, 스킬 입력, 재정렬 입력에는 단계마다 별도 한도가 있습니다.<br>스킬의 입력 한도는 인덱서가 추출한 양보다 작을 수 있습니다.<br>임베딩 스킬은 입력이 8,000토큰을 넘으면 오류를 냅니다.<br>원본 스토리지가 프라이빗이면 인덱서는 shared private link로 읽어야 하며, 이 기능은 사용량에 따라 과금됩니다.<br>스킬셋을 쓰는 인덱서에는 Basic과 S1에서 리전과 생성일 조건이 붙습니다. |
| [CHK-04 표·레이아웃을 보존하는 청킹](../categories/08-chunking.md#chk-04) | [문서+실측](../results.md#r-layout) | Document Layout 스킬로 제목과 표 같은 문서 구조를 마크다운으로 추출하고, 그 구조를 기준으로 청킹할 수 있다는 문서 근거가 있습니다. 그러나 표가 여러 청크로 나뉠 때 청크마다 표 머리글이 남는다는 문서 근거는 없습니다. | Layout 스킬 문서에 적힌 리전 'West Europe 2'는 실제로 없는 이름이어서 다른 문서와 맞지 않습니다.<br>실측에서 레이아웃 모델을 REST로 직접 호출하자 병합 셀과 머리글을 원본대로 반환했습니다.<br>인덱서 경로에서 레이아웃 구역 단위로 청크를 만들면 표 전체와 머리글이 한 청크에 남았습니다.<br>여기에 400자 분할을 덧붙이면 머리글 행은 첫 청크에만 남았습니다.<br>청크마다 머리글을 다시 붙이는 처리는 시험하지 않았습니다. |
| [REG-01 임베딩 생성을 Korea Central 리전 배포로 제한](../categories/09-data-residency-region.md#reg-01) | 문서 | 통합 벡터화에 Korea Central의 Standard(Regional) text-embedding-3-large 배포를 연결합니다. | Korea Central에서 Standard로 배포할 수 있는 OpenAI 임베딩 모델은 text-embedding-3-large뿐입니다. text-embedding-3-small과 ada-002는 DataZoneStandard와 GlobalStandard로만 제공됩니다.<br>Standard 배포의 처리 위치는 문서마다 서술이 다릅니다. 리전 표는 배포 리전에서 처리한다고 쓰고, 배포 유형 문서는 같은 geography 안의 다른 리전에서도 처리될 수 있다고 씁니다.<br>GlobalStandard는 모든 Azure 리전에서, DataZoneStandard는 APAC 데이터 존 안에서 처리될 수 있습니다. 저장 데이터는 지정한 geography에 남습니다.<br>시험에서 Korea Central 배포를 만들어 호출에 성공했지만, 호출 성공으로 처리 위치를 알 수는 없습니다. 처리 위치는 배포 유형 문서의 설명에 따릅니다. |
| [REG-02 재정렬(reranker)을 Korea Central에서 처리](../categories/09-data-residency-region.md#reg-02)<sup>†</sup> | 문서 | 리전 지원 문서에 따르면 Korea Central에서 semantic ranker(의미 기반 재정렬)를 쓸 수 있습니다. 데이터 상주 문서에 따라 질의와 결과는 서비스를 만든 geography 안에서 처리되고, semantic ranking 요청은 서비스 내부 트래픽으로 분류됩니다. 처리 범위 요건이 국내라면 충족합니다. Korea Central 한 리전 안에서 처리해야 한다면 이를 적은 문서가 없어 제품팀 확인이 필요합니다. | Confidential Compute를 켜면 semantic ranker를 사용할 수 없습니다.<br>재정렬 모델이 호스팅되는 리전을 적은 문서는 없고, 데이터는 같은 geography의 다른 리전으로 복제될 수 있습니다. |
| [CAP-01 1,536차원 float32 100만 청크(원시 6.144 GB)를 상시 온라인 검색](../categories/10-scale-capacity.md#cap-01)<sup>†</sup> | 문서 | Dedicated 티어의 파티션당 벡터 인덱스 한도로 계산합니다. S1은 35 GB, S2는 150 GB, S3와 L2는 300 GB입니다. Serverless 단일 인덱스는 계산에서 제외합니다. | Serverless는 인덱스당 벡터 3 GB, 저장 10 GB가 한도라서 1,536차원 벡터 100만 개를 압축 없이 단일 인덱스에 담을 수 없습니다.<br>500만 개(30.72 GB)가 S1 한도 35 GB보다 작아 보여도 실제로 들어간다는 뜻은 아닙니다.<br>이 한도는 신규 서비스의 파티션당 값이며, 생성 시기와 리전에 따라 다릅니다. |
| [OPS-03 고객 관리형 키(CMK)와 지역 중복 백업 동시 사용](../categories/11-operations-dr.md#ops-03) | 문서 | AI Search는 CMK 암호화를 공식 지원합니다. 그러나 자체 백업과 복원 기능, 리전 간 자동 복제와 장애 조치는 없습니다. 백업은 샘플 스크립트로 하고, 다중 리전은 사용자가 직접 구성해야 합니다. CMK와 리전 간 DR 백업을 함께 쓰는 구성은 문서에서 찾지 못했습니다. | CMK 암호화는 되돌릴 수 없으며, 서비스가 키에 접근할 수 없게 되면 인덱스를 사용할 수 없습니다.<br>CMK를 쓰려면 purge protection을 켜야 합니다.<br>자체 백업과 복원 기능이 없어 index-backup-restore 샘플로 사용자가 직접 백업합니다.<br>리전 간 인덱스 자동 복제와 장애 조치가 없으므로 다중 리전 구성과 동기화는 사용자가 맡습니다. |
| [OPS-06 유휴 시간 비용 최소화(자동 정지·재개)](../categories/11-operations-dr.md#ops-06) | 문서 | Serverless를 검토합니다. Serverless는 유휴 상태에서 컴퓨트 요금이 없고, 요청을 처리하지 않는 동안에는 색인 저장량만 과금됩니다. | 저장 요금은 유휴 상태에서도 계속 발생합니다.<br>오류로 끝난 인덱서 실행도 과금됩니다. |
| [AWS-04 Aurora Serverless의 ACU 자동 조정과 0 ACU 자동 일시중지를 그대로 유지](../categories/13-aws-migration.md#aws-04) | [실측](../results.md#r-operations) | Serverless는 워크로드에 따라 컴퓨트와 저장소를 자동으로 조정합니다. 인덱스는 마지막 요청 10분 뒤 비활성화되어 컴퓨트 사용량이 0이 되고, 저장 요금은 계속 납니다. 12분 유휴 뒤 첫 질의는 이번 측정에서 평소 범위 안에서 응답했습니다. | 서비스 단위 일시중지와 ACU 같은 최소·최대 용량 지정은 없습니다.<br>Dedicated 티어는 서비스를 만든 뒤부터 상시 고정비가 발생합니다.<br>Serverless의 인덱스 크기 한도와 지원 기능은 테넌트별 작은 인덱스 요건에서 확인합니다.<br>유휴 뒤 첫 질의 측정은 문서 12개 규모이며, 큰 벡터 인덱스의 재활성 지연은 측정하지 않았습니다. |

## ✅ 지원 (21)

| 요건 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|
| [KO-01 띄어쓰기·조사가 달라도 같은 문서를 찾는 한국어 키워드 검색](../categories/01-korean-search.md#ko-01) | [문서+실측](../results.md#r-korean) | 같은 본문을 ko.microsoft 필드와 ko.lucene 필드에 각각 넣고, 한 번에 한 필드만 검색해 두 분석기를 비교합니다. 그다음 BM25와 벡터 검색을 결합합니다. 문서와 질의의 토큰, 위치, 오프셋은 Analyze API로 확인해 보관합니다. | Analyze API로 표본 문장의 토큰을 확인했습니다. ko.microsoft는 원형과 분해형을 함께 냈고, ko.lucene은 겹치는 두 글자 단위로 나눴습니다.<br>띄어쓰기와 조사가 다른 질의는 한국어 분석기 필드에서 searchMode any로 검색할 때만 정답 문서가 맨 위에 나왔습니다. searchMode all이나 standard 분석기 필드에서는 결과가 없었습니다.<br>확인한 토큰과 검색 결과는 작은 표본이므로 이것으로 분절 품질을 일반화하지 않습니다.<br>공식 문서가 복합어 분해를 명시한 언어 9개에 한국어는 없습니다.<br>기존 필드의 분석기와 정규화 설정은 자유롭게 바꿀 수 없습니다. 비교용 필드를 두거나 새 인덱스를 만들어 재색인해야 합니다.<br>분석기가 만드는 토큰과 임베딩 모델의 입력 토큰은 서로 다릅니다. |
| [KO-03 사내 업무 동의어 적용](../categories/01-korean-search.md#ko-03) | [문서+실측](../results.md#r-synonym) | 검색할 때 검토를 마친 동의어 맵만 적용합니다. | 동의어를 적용하기 전과 후에 비슷하지만 의도가 다른 질의의 결과가 뒤바뀌지 않는지 확인합니다. 정산 기한과 사전 승인 기한이 그런 예입니다.<br>동의어는 권한 필터나 식별자 조회에 쓰지 않습니다. |
| [ID-01 품번·조항 번호의 정확 일치 검색](../categories/02-identifier-exact-match.md#id-01) | [문서+실측](../results.md#r-identifier) | 별도의 id_key 필드에 허용한 대소문자 정규화만 적용하고, eq 필터로 조회합니다. | 내장 normalizer(uppercase, lowercase)가 앞뒤 공백을 제거한다는 설명은 문서에 없습니다. 공백 제거는 수집과 질의 전처리에서 맡습니다.<br>기존 필드의 정규화 설정은 자유롭게 바꿀 수 없어 재색인이 필요합니다. |
| [SEC-04 앱 보안 필터(그룹 문자열 필터)로 권한 제한](../categories/03-access-control-security.md#sec-04) | [문서+실측](../results.md#r-filter) | 서버가 요청자 그룹을 결정해 $filter에 넣습니다. 순위를 매긴 뒤 결과를 숨기는 방식으로 권한 필터를 대신하지 않습니다. | 문자열 필터는 인증이나 인가가 아니므로 클라이언트가 보낸 그룹 값을 그대로 쓰지 않습니다. |
| [HYB-01 같은 저장소 안에서 BM25로 키워드 순위를 매기는 하이브리드 검색](../categories/05-hybrid-ranking.md#hyb-01) | [문서+실측](../results.md#r-rerank) | BM25 결과와 벡터 결과의 순위를 RRF로 합칩니다. | RRF는 점수가 아니라 순위를 합치는 방식입니다. |
| [HYB-03 관리형 재정렬(reranker)로 상위 결과 순위 개선](../categories/05-hybrid-ranking.md#hyb-03) | [문서+실측](../results.md#r-rerank) | semantic ranker(의미 기반 재정렬)를 하이브리드 결과의 상위 후보에 적용합니다. 후보는 최대 50개입니다. | 요약 모델은 문서당 2,000토큰까지 입력받고, 랭커로 넘어가는 요약 문자열은 최대 2,048토큰입니다.<br>한국어의 긴 표나 조문이 이 한도에서 잘릴 때의 영향은 공개되지 않았습니다.<br>한국어만 따로 잰 벤치마크는 공개되지 않았습니다.<br>Confidential Compute를 켜면 사용할 수 없습니다. '기밀 컴퓨팅(Confidential Compute) 필수' 요건을 함께 봅니다. |
| [HYB-05 같은 저장소 안에서 키워드와 벡터 하이브리드 검색](../categories/05-hybrid-ranking.md#hyb-05) | [문서+실측](../results.md#r-rerank) | 같은 인덱스에서 BM25 키워드 결과와 벡터 결과의 순위를 RRF로 합칩니다. | RRF는 점수가 아니라 순위를 합치는 방식입니다. |
| [ALG-01 정확 검색(전수, exact kNN)](../categories/06-vector-algorithms-filters.md#alg-01) | [문서+실측](../results.md#r-filter) | HNSW로 색인한 필드에도 질의에 `exhaustive:true`를 지정할 수 있으며, preFilter(검색 전 필터)를 명시해 함께 씁니다. | `discardOriginals`를 쓴 필드에 `exhaustive:true`로 질의하면 400 오류가 났습니다. `stored:false` 필드의 동작은 문서에 없고, 결과 파일에도 질의 모드가 남지 않아 확인되지 않았습니다. |
| [ALG-02 HNSW 인덱스 지정](../categories/06-vector-algorithms-filters.md#alg-02) | [문서+실측](../results.md#r-filter) | HNSW 벡터 프로필을 사용합니다. | — |
| [ALG-05 조건에 맞는 문서가 0.1~1%인 필터에서 k건 확보](../categories/06-vector-algorithms-filters.md#alg-05) | [문서+실측](../results.md#r-filter) | 정확 검색(exhaustive)이나 HNSW에 preFilter(검색 전에 필터 적용)를 써서 허용된 문서 가운데 상위 k건을 구합니다. 측정에서는 조건에 맞는 문서가 0.1%일 때도 두 방식 모두 10건을 반환했고, 정확한 상위 10건과 같았습니다. | 공개 벤치마크에서 조건에 맞는 문서가 2% 미만일 때 preFilter의 처리량(QPS)은 postFilter(검색 후 필터)의 약 1/7이었습니다.<br>문서는 preFilter를 쓰면 조건에 맞는 문서가 색인에 있는 한 k건을 반환한다고 설명합니다.<br>운영 코드는 응답 상태와 결과 수를 함께 기록하고, 결과가 k건보다 적으면 정확 검색으로 다시 묻습니다. |
| [DIM-01 3,072차원 벡터 인덱싱(정밀도 변경 허용)](../categories/07-dimensions-embeddings.md#dim-01) | [문서+실측](../results.md#r-dimension) | 문서상 필드당 한도는 4,096차원입니다. 3,072차원 float32 필드에 HNSW 인덱스를 만들 수 있음은 실측으로 확인했습니다. 원본 정밀도로 시작하고 압축은 측정한 뒤 적용합니다. | — |
| [DIM-02 3,072차원 + 원본 float32 정밀도 인덱스 필수](../categories/07-dimensions-embeddings.md#dim-02) | [문서+실측](../results.md#r-dimension) | 압축하지 않은 float32 HNSW 필드를 씁니다. 필드당 최대 4,096차원입니다. | — |
| [DIM-03 임베딩 차원 축소(MRL) 사용](../categories/07-dimensions-embeddings.md#dim-03) | 문서 | MRL 차원 절단(truncation)을 양자화와 함께 설정합니다. | text-embedding-3 계열 모델에서만 쓸 수 있습니다. |
| [CHK-01 관리형 청킹(문장 경계·토큰 길이·overlap)](../categories/08-chunking.md#chk-01) | 문서 | Text Split 스킬로 청킹합니다. 문서가 권장하는 시작값은 청크 512토큰에 overlap 25%(128토큰)입니다. `defaultLanguageCode`에는 ko를 지정할 수 있습니다. | 토큰 단위 분할(`unit=azureOpenAITokens`)은 Preview입니다.<br>문자 단위로 자르면 '한국어 청크 크기를 토큰 기준으로 제어' 요건의 한국어 환산을 따릅니다. |
| [REG-03 문서 레이아웃 추출을 Korea Central에서 처리](../categories/09-data-residency-region.md#reg-03)<sup>†</sup> | 문서 | 검색 서비스와 Foundry 리소스를 모두 Korea Central에 두고, Document Layout 스킬은 키 기반 연결로 같은 리전 조건을 지킵니다. 내장 스킬 처리는 같은 리전의 내부 리소스로 보내지고, 연결한 리소스에서 처리되는 경우에도 Document Intelligence는 리소스를 만든 리전에서 처리합니다. 보강 캐시, 디버그 세션, 지식 저장소에 쓰는 스토리지도 Korea Central에 둡니다. | Korea Central을 적은 Document Intelligence 정적 리전 표는 찾지 못했습니다. Content Understanding의 지원 리전에는 Korea Central이 없습니다.<br>Entra ID로 과금하면 같은 리전 조건이 없으므로, 리소스를 다른 리전에 두지 않도록 배포 기준을 정합니다.<br>인덱스, 필드, 인덱서 이름은 선택한 리전 밖에서 처리될 수 있으므로 이름에 민감한 정보를 넣지 않습니다.<br>이 가이드의 측정에서 Korea Central의 Document Layout 스킬 실행을 확인했지만, 처리 위치는 측정으로 증명할 수 없습니다. |
| [REG-04 서비스 자체를 Korea Central에 배포](../categories/09-data-residency-region.md#reg-04) | [문서+실측](../results.md#r-setup) | Korea Central에 배포합니다. 리전마다 제공 기능이 다르므로 리전 지원 표를 함께 확인합니다. | — |
| [CAP-02 테넌트별 작은 인덱스에 간헐적 질의(서버리스)](../categories/10-scale-capacity.md#cap-02) | [문서+실측](../results.md#r-operations) | Serverless를 검토합니다. 인덱스당 벡터 3 GB와 저장 10 GB까지, 인덱스는 최대 10,000개까지 둘 수 있습니다. | 저장 비용은 계속 발생하고, 인덱서 실행에도 비용이 들 수 있습니다.<br>인덱서가 아웃바운드 공유 프라이빗 링크로 원본에 접근해야 한다면, Serverless는 이를 지원하지 않으므로 Dedicated를 검토합니다. |
| [CAP-03 벡터 압축(양자화)으로 저장량 절감](../categories/10-scale-capacity.md#cap-03) | [문서+실측](../results.md#r-dimension) | 압축 없음, int8, 이진 양자화(BQ) 순으로 원본 보존, 재채점, oversampling 설정을 하나씩 바꿔 가며 측정합니다. | discardOriginals와 재채점을 함께 쓰는 조합에 대한 설명이 같은 문서 안에서 서로 맞지 않습니다. 스칼라 양자화(SQ)는 원본을 버리면 재채점할 수 없고, 이진 양자화(BQ)는 원본을 버려도 재채점할 수 있다고 해석합니다. 실제 인덱스 생성에서도 SQ에 원본 버리기와 재채점을 함께 설정하면 거부되었고, BQ의 같은 조합은 생성되었습니다. |
| [OPS-01 읽기·쓰기 SLA를 충족하는 고가용성 구성](../categories/11-operations-dr.md#ops-01)<sup>†</sup> | 문서 | Dedicated SLA의 복제본 조건을 맞춥니다. 읽기 SLA는 복제본 2개, 읽기·쓰기 SLA는 3개 이상이 필요합니다. | 예를 들어 S1 1파티션은 복제본 1개일 때 월 $245.28, 3개일 때 월 $735.84입니다. 검색 단위 비용만 계산했으며, Korea Central 정가 $0.336/SU·시간에 730시간을 곱했습니다. |
| [OPS-04 읽기 확장(읽기 노드·복제본 추가)](../categories/11-operations-dr.md#ops-04) | 문서 | 복제본을 추가합니다. | — |
| [OPS-05 메이저 버전 in-place 업그레이드](../categories/11-operations-dr.md#ops-05)<sup>†</sup> | 문서 | AI Search에는 고객이 고르는 엔진 메이저 버전이 없고, Microsoft가 패치와 서비스 업데이트를 적용합니다. 같은 서비스를 계속 쓰므로 버전을 올리려고 서비스를 옮길 필요가 없습니다. 고객이 할 일은 REST API 버전을 바꿀 때 코드를 맞추는 것입니다. | 유지 관리 시점을 미리 알 수 없고 예약할 수도 없습니다.<br>복제본이 2개 이상이어야 업데이트 중에도 서비스가 계속됩니다.<br>새 기능은 Preview API 버전에 먼저 나오므로, API 버전 전환은 고객 코드의 책임입니다. |

---

**흐름으로 돌아가기** → [결정 트리](../decision-tree.md) · [읽는 법](../reading.md)

문서 근거 기준일 2026-12-17 · Azure 측정 2026-12-18~2026-12-20 · [읽는 법](../reading.md) · [근거 출처](../sources.md)
