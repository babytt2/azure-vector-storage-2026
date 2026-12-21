<!-- 이 파일은 scripts/build.py 가 data/ 에서 생성합니다. 직접 수정하지 말고 data/ 를 고친 뒤 다시 생성하십시오. -->

# 권한·보안 — 요건 상세

> 원본 문서 권한 상속, 제외(Deny) 규칙, 행 수준 보안(RLS), 보안 필터, 기밀 컴퓨팅을 다룹니다.

요건 5개를 질문, 서비스별 판정과 확인 방법, 적용 방법과 제약, 근거 원문 순서로 정리했습니다. 기호와 확인 방법은 [읽는 법](../reading.md)에 있습니다.

| ID | 요건 | 결정 단계 | AI Search | PG Flexible | HorizonDB |
|---|---|---|---|---|---|
| [SEC-01](#sec-01) | 원본(SharePoint·ADLS·Blob) 문서 권한을 검색 결과에 상속 | G3 | ◐ · 문서 | 🔧<sup>†</sup> · 문서 | 🔧<sup>†</sup> · 문서 |
| [SEC-02](#sec-02) | '전체 허용 후 특정 사용자·그룹 제외'(Deny) 규칙 유지 | G3 | 🔧 · 문서 | ✅<sup>†</sup> · 문서 | ◐ · 문서 |
| [SEC-03](#sec-03) | 트랜잭션·행 수준 보안(RLS)을 벡터 검색과 같은 DB에서 적용 | G3 | ❌<sup>†</sup> · 문서 | ✅ · [문서+실측](../results.md#r-rls) | ◐ · [문서+실측](../results.md#r-rls) |
| [SEC-04](#sec-04) | 앱 보안 필터(그룹 문자열 필터)로 권한 제한 | G3 | ✅ · [문서+실측](../results.md#r-filter) | ✅ · [문서+실측](../results.md#r-filter) | ✅ · [문서+실측](../results.md#r-filter) |
| [SEC-05](#sec-05) | 기밀 컴퓨팅(Confidential Compute) 필수 | G3 | ◐ · 문서 | ◐ · 문서 | ⏳ · 문서 |

![권한 필터와 벡터 탐색의 순서](../figures/filter.svg)

*그림. 권한 필터와 벡터 탐색의 순서* — 조건에 맞는 문서가 적을 때 결과 수는 필터를 벡터 탐색 앞에 두는지, 뒤에 두는지, 모자라면 더 탐색하는지에 따라 달라집니다. 근거: 공식 문서, Azure 실측. 관련 요건: [ALG-05](06-vector-algorithms-filters.md#alg-05), [ALG-06](06-vector-algorithms-filters.md#alg-06), [SEC-04](03-access-control-security.md#sec-04).

<a id="sec-01"></a>
## SEC-01 · 원본(SharePoint·ADLS·Blob) 문서 권한을 검색 결과에 상속

**SharePoint나 ADLS의 파일 권한을 그대로 검색 결과에 적용해야 합니다. 별도 권한 동기화 없이 가능한가요?**

결정 단계: [2단계 필수 기능 G3](../decision-tree.md#g3)

> 이번 실측은 앱이 넣은 권한 필터와 RLS 동작만 확인했습니다. SharePoint나 ADLS 원본의 ACL 상속과 명시적 제외 규칙은 시험하지 않았습니다.

| 서비스 | 판정 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|---|
| AI Search | ◐ 부분 지원 | 문서 | 기본 제공 문서 수준 접근 제어(permissionFilter)로 SharePoint ACL, ADLS Gen2의 ACL과 RBAC, 일반 Blob 컨테이너 RBAC를 수집해 질의할 때 적용합니다. | 원본마다 적용 단위가 다릅니다. 일반 Blob은 파일별 ACL이 아니라 컨테이너 RBAC로 적용됩니다.<br>text, markdown, json 파싱 모드에서는 권한을 수집하지 않습니다.<br>예전 preview API 버전의 인덱서가 지원하지 않는 방식으로 권한을 매핑하면 2027-03-08부터 HTTP 400 오류가 반환됩니다.<br>원본 권한 변경은 질의 시점에 평가되지 않고 권한 동기화를 거쳐 인덱스에 반영됩니다. 동기화가 처리되기 전에는 이전에 색인한 ACL로 결과가 걸러질 수 있습니다.<br>SharePoint는 상속 권한 변경이 반영되는 시점을, 일반 Blob은 캐시 지연을 확인해야 합니다. |
| PG Flexible | 🔧 대체 구성<sup>†</sup> | 문서 | 수집 앱이 원본 권한을 권한 열이나 권한 테이블로 동기화하고, RLS 또는 쿼리 조건으로 적용합니다. | 원본 권한 변경을 DB에 반영하는 동기화는 앱이 책임집니다. |
| HorizonDB | 🔧 대체 구성<sup>†</sup> | 문서 | PostgreSQL Flexible과 같이 앱이 원본 권한을 동기화합니다. | — |

<details><summary>근거 원문</summary>

- **AI Search** · 공식 문서 · [A7](../sources.md#src-a7) (2026-12-17) userIds, groupIds, rbacScope로 문서 수준 접근을 제어합니다. text, markdown, json 파싱 모드는 권한 수집에서 제외되고, 예전 preview 버전의 비지원 매핑은 2027-03-08부터 HTTP 400 오류가 됩니다.
  > “SharePoint supports userIds and groupIds. Blob supports rbacScope. ADLS Gen2 supports userIds, groupIds, and rbacScope.”
  > “Don't select: JSON parsing (json). JSON array parsing (jsonArray) or parsing multiple JSON documents into separate records. JSON Lines parsing (jsonLines). CSV or delimited-text parsing (delimitedText). Plain-text-specific parsing (text). Markdown-specific parsing (markdown).”
  > “Starting March 8, 2027, Foundry IQ applies permission ingestion protections to indexers whose data source was created or last updated with REST API versions 2025-05-01-preview through 2026-08-01-preview.”
  > “After enforcement starts, indexing requests that write permission fields through unsupported mappings or options fail with an HTTP 400 error.”
- **AI Search** · 공식 문서 · [A-ADLS](../sources.md#src-a-adls) (2026-11-17) ADLS Gen2의 파일·디렉터리 ACL과 컨테이너 RBAC 범위를 문서와 함께 수집합니다.
  > “Foundry IQ (Azure AI Search) ingests supported ACL entries and container RBAC scopes alongside document content.”
  > “This supported subset doesn't provide full parity with every Storage authorization policy.”
- **AI Search** · 공식 문서 · [A-SP](../sources.md#src-a-sp) (2026-12-17) 인덱서가 SharePoint ACL을 수집해 색인한 콘텐츠와 함께 저장합니다.
  > “Source permission changes reach the index through permission synchronization, not through queries.”
  > “Until the relevant update is processed, queries can use stale indexed ACLs.”
  > “SharePoint permission metadata ingestion uses a Foundry IQ (Azure AI Search) indexer to store supported access control lists (ACLs) alongside indexed SharePoint content.”
  > “Indexed permission filtering isn't a live evaluation of the complete SharePoint access and policy model.”
- **AI Search** · 공식 문서 · [A-BLOBRBAC](../sources.md#src-a-blobrbac) (2026-12-17) 일반 Blob은 컨테이너 단위 RBAC 범위를 수집하며, ADLS의 파일·디렉터리 ACL은 평가하지 않습니다.
  > “Foundry IQ (Azure AI Search) ingests container resource scopes from Azure Blob Storage and filters query results by the delegated user's supported Blob-read authorization.”
  > “RBAC scope is set at the container level and flows to all blobs (documents) through permission inheritance.”
  > “Standard Blob ingestion doesn't evaluate ADLS file or directory ACLs.”
- **PG Flexible** · 설계 해석 · DB는 원본 ACL을 직접 수집하지 않으므로 앱이 권한을 동기화해야 한다는 설계 해석입니다.
- **PG Flexible** · 공식 문서 · [PG-RLS](../sources.md#src-pg-rls) (2026-12-17) 행 단위 보안 정책으로 사용자별로 조회 가능한 행을 제한할 수 있습니다.
  > “tables can have row security policies that restrict, on a per-user basis, which rows can be returned by normal queries”
  > “If no policy exists for the table, a default-deny policy is used, meaning that no rows are visible or can be modified.”
- **PG Flexible** · 공식 문서 · [N-IN-04](../sources.md#src-n-in-04) (2026-01-09) Flexible Server가 PostgreSQL 커뮤니티 버전을 지원하므로 PostgreSQL RLS 기능을 적용할 수 있습니다.
  > “The service supports various major community versions of PostgreSQL.”
- **HorizonDB** · 설계 해석 · DB는 원본 ACL을 직접 수집하지 않으므로 앱이 권한을 동기화해야 한다는 설계 해석입니다.
- **HorizonDB** · 공식 문서 · [N-HZ-05](../sources.md#src-n-hz-05) (2026-11-19) HorizonDB 문서는 행 소유나 테넌트 경계에 따른 접근 통제를 PostgreSQL RLS 정책으로 정의하라고 권장합니다.
  > “Define PostgreSQL row-level security policies when authorization depends on row ownership, tenant boundaries, or classified data access.”
- **HorizonDB** · 공식 문서 · [H11](../sources.md#src-h11) (2026-11-17) 검색 필터는 데이터베이스 접근 통제를 대체하지 않습니다. 권한은 DB의 접근 통제로 적용해야 합니다.
  > “Don't treat an outer search filter as a replacement for database access controls.”

</details>

<a id="sec-02"></a>
## SEC-02 · '전체 허용 후 특정 사용자·그룹 제외'(Deny) 규칙 유지

**원본에 '전사 허용 + 특정 그룹 거부' 규칙이 있습니다. 거부 대상에게는 문서가 노출되지 않아야 합니다. 이 규칙을 그대로 지킬 수 있나요?**

결정 단계: [2단계 필수 기능 G3](../decision-tree.md#g3)

> 차단 대상자에게 1건이라도 노출되면 그 방식은 실패입니다. 이번 실측은 앱이 넣은 권한 필터와 RLS 동작만 확인했습니다. SharePoint나 ADLS 원본의 ACL 상속과 명시적 제외 규칙은 시험하지 않았습니다.

| 서비스 | 판정 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|---|
| AI Search | 🔧 대체 구성 | 문서 | 기본 제공 ACL만으로 처리하지 않고, 앱 보안 필터나 DB 원장 재인가를 함께 씁니다. | 기본 제공 ACL은 허용(Allow) 항목의 합집합으로 계산합니다.<br>Other(전체)로 넓게 허용한 뒤 특정 사용자나 그룹을 빼는 규칙(implicit blocklist)은 지원하지 않는다고 문서에 명시되어 있습니다.<br>일반적인 명시적 Deny ACE를 어떻게 처리하는지는 문서에 없어 알 수 없습니다. |
| PG Flexible | ✅ 지원<sup>†</sup> | 문서 | RLS 정책 조건에 제외 규칙을 넣고, 테이블 소유자가 아닌 실제 앱 역할로 검증합니다. | 테이블 소유자로만 검사하면 RLS 효과를 잘못 판단할 수 있습니다. |
| HorizonDB | ◐ 부분 지원 | 문서 | 행 수준 보안(RLS) 정책은 행 소유나 테넌트 경계에 따른 접근 제어 수단으로 문서화되어 있습니다. DiskANN 고급 필터는 같은 테이블의 조건을 인덱스 탐색 중에 평가하지만, 다른 테이블과의 조인은 벡터 검색이 끝난 뒤 평가합니다. 따라서 거부 규칙이 권한 테이블 조인에 의존하면 제한이 있습니다. RLS와 DiskANN을 함께 쓸 때의 동작은 문서에 없습니다. | 문서는 행 소유, 테넌트 경계, 분류 데이터 접근을 기준으로 행 수준 보안 정책을 정의하라고 권장합니다.<br>DiskANN 고급 필터는 조건을 인덱스 탐색 안에서 평가합니다.<br>필터 조건은 인덱스된 벡터와 같은 테이블의 열을 참조해야 합니다. 조인은 벡터 검색이 끝난 뒤 평가됩니다. |

<details><summary>근거 원문</summary>

- **AI Search** · 공식 문서 · [A7](../sources.md#src-a7) (2026-12-17) 동기화된 권한 메타데이터(userIds, groupIds, rbacScope)가 호출자에게 접근을 허용하는 문서만 반환합니다.
  > “SharePoint supports userIds and groupIds. Blob supports rbacScope. ADLS Gen2 supports userIds, groupIds, and rbacScope.”
  > “Returns only documents whose synchronized permission metadata grants the caller access.”
- **AI Search** · 공식 문서 · [A-ADLS](../sources.md#src-a-adls) (2026-11-17) 전체 허용 후 특정 사용자나 그룹을 제외하는 규칙(implicit blocklist)은 지원하지 않습니다. 일반 Deny ACE에 대한 문구는 없습니다.
  > “Foundry IQ doesn't support implicit blocklists: source ACL configurations that grant access broadly through Other while excluding named users or groups.”
  > “Use supported named users and named groups allowlists instead, without implicit blocklists.”
- **PG Flexible** · 공식 문서 · [PG-RLS](../sources.md#src-pg-rls) (2026-12-17) 행 수준 보안 정책으로 사용자별로 조회하거나 수정할 수 있는 행을 제한합니다.
  > “tables can have row security policies that restrict, on a per-user basis, which rows can be returned by normal queries or inserted, updated, or deleted by data modification commands.”
  > “By default, tables do not have any policies, so that if a user has access privileges to a table according to the SQL privilege system, all rows within it are equally available for querying or updating.”
- **PG Flexible** · 설계 해석 · 제외 규칙을 정책 조건식으로 표현할 수 있다는 해석입니다.
- **HorizonDB** · 공식 문서 · [H3](../sources.md#src-h3) (2026-12-14) DiskANN 인덱스 안의 필터는 같은 테이블의 조건만 대상으로 합니다. RLS와 함께 쓸 때의 동작은 문서에 없습니다.
  > “Predicates must reference columns of the same table as the indexed vector.”
- **HorizonDB** · 공식 문서 · [N-HZ-05](../sources.md#src-n-hz-05) (2026-11-19) 문서는 행 단위 접근 제어를 PostgreSQL 행 수준 보안 정책으로 정의하라고 안내하며, 기준으로 테넌트 경계와 행 소유를 듭니다.
  > “Use row-level security for tenant or row-scoped access”
  > “Define PostgreSQL row-level security policies when authorization depends on row ownership, tenant boundaries, or classified data access.”
- **HorizonDB** · 공식 문서 · [H3](../sources.md#src-h3) (2026-12-14) DiskANN 고급 필터는 메타데이터 조건을 인덱스 탐색 안에서 평가합니다. 같은 테이블의 조건만 대상이고, 조인은 벡터 검색이 끝난 뒤 평가됩니다.
  > “Advanced filtering on HorizonDB pushes those metadata predicates into the DiskANN index itself”
  > “Predicate is evaluated inside the index walk.”
  > “Predicates must reference columns of the same table as the indexed vector.”
  > “The system evaluates joins after the vector search completes.”

</details>

<a id="sec-03"></a>
## SEC-03 · 트랜잭션·행 수준 보안(RLS)을 벡터 검색과 같은 DB에서 적용

**주문이나 계약 버전과 청크를 함께 커밋하고, 조인과 행 수준 보안을 벡터 검색에 그대로 적용해야 합니다. 가능한가요?**

결정 단계: [2단계 필수 기능 G3](../decision-tree.md#g3)

| 서비스 | 판정 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|---|
| AI Search | ❌ 미지원<sup>†</sup> | 문서 | DB와 별개인 색인, 즉 검색 사본입니다. 별도 색인이 허용되지 않으면 AI Search만으로 구성하는 방안은 제외합니다. | 공식 문서는 문자열 기반 OData 필터가 인증이나 인가 기능이 아니라고 명시합니다. |
| PG Flexible | ✅ 지원 | [문서+실측](../results.md#r-rls) | 원문 참조, 권한, 임베딩을 같은 DB에 둡니다. pgvector 인덱스의 결과는 정확 검색을 기준으로 비교합니다. | 테이블 소유자가 아닌 앱 역할로 검증합니다.<br>조인이나 RLS 조건이 같은 테이블 필터와 똑같이 최적화된다는 보장은 없습니다.<br>트랜잭션 밖에서 만드는 임베딩은 준비되었는지를 별도로 관리합니다. |
| HorizonDB | ◐ 부분 지원 | [문서+실측](../results.md#r-rls) | 같은 PostgreSQL 트랜잭션과 RLS를 사용합니다. 6행 표본에서는 RLS와 DiskANN을 함께 써도 결과가 맞았지만, 조건에 맞는 문서가 적은 규모 있는 데이터에서는 확인하지 않았습니다. | RLS나 보안 배리어 뷰를 쓸 때 DiskANN 인덱스 안의 필터링이 유지되는지는 문서에 없습니다.<br>ai.search()가 반환하는 ctid는 물리 행 위치입니다. 같은 SQL 문 안에서 원본 테이블의 ctid와 조인하고, 앱에는 기본키를 반환합니다. ctid를 저장해 두었다가 나중에 조인하지 않습니다. |

<details><summary>근거 원문</summary>

- **AI Search** · 공식 문서 · [A-SEC](../sources.md#src-a-sec) (2026-12-17) 보안 필터는 문자열을 비교하는 필터일 뿐 인증이나 인가 기능이 아닙니다.
  > “There's no authentication or authorization through the security principal.”
  > “The principal is just a string, used in a filter expression, to include or exclude a document from the search results.”
- **AI Search** · 설계 해석 · DB 트랜잭션이나 RLS와 같은 커밋 단위로 묶이지 않는 검색 사본이라는 해석입니다.
- **PG Flexible** · 공식 문서 · [PG-RLS](../sources.md#src-pg-rls) (2026-12-17) PostgreSQL 행 수준 보안 정책 문서입니다.
  > “tables can have row security policies that restrict, on a per-user basis, which rows can be returned by normal queries”
  > “When row security is enabled on a table (with ALTER TABLE ... ENABLE ROW LEVEL SECURITY), all normal access to the table for selecting rows or modifying rows must be allowed by a row security policy.”
- **PG Flexible** · 공식 문서 · [P9](../sources.md#src-p9) (2026-12-17) pgvector 0.8.7로 같은 DB 안에서 정확 검색, HNSW, IVFFlat 벡터 검색을 할 수 있습니다.
  > “By default, pgvector performs exact nearest neighbor search, which provides perfect recall.”
  > “An HNSW index creates a multilayer graph.”
  > “An IVFFlat index divides vectors into lists, and then searches a subset of those lists that are closest to the query vector.”
- **PG Flexible** · Azure 측정으로 확인 · 앱 계정에서 RLS 조건 5개 정답, 커밋과 롤백 결과 정상 ([확인 결과](../results.md#r-rls))
- **HorizonDB** · 공식 문서 · [H3](../sources.md#src-h3) (2026-12-14) 같은 테이블의 조건은 탐색 중에 처리합니다. 조인한 권한 테이블의 조건은 벡터 검색이 끝난 뒤 평가되므로 같은 처리를 보장하지 않습니다.
  > “Predicate is evaluated inside the index walk. The index keeps fetching matching candidates until LIMIT is satisfied.”
  > “The system evaluates joins after the vector search completes.”
- **HorizonDB** · 공식 문서 · [H11](../sources.md#src-h11) (2026-11-17) ai.search()가 반환하는 ctid는 물리 행 위치이며 UPDATE나 테이블 재작성 뒤 바뀔 수 있습니다. 같은 SQL 문에서 원본 테이블의 ctid와 조인하고, 앱에는 기본키를 반환합니다.
  > “ctid identifies a physical row version, not a durable document identifier. It can change after an update or table rewrite.”
  > “Join the returned ctid to the source table's ctid in the same statement to retrieve document fields”
  > “Don't store search-result ctid values for later joins or use them as application keys. Return the table's primary key, such as id, to your application.”
  > “The function returns TABLE(ctid tid, match_type text, score real).”
- **HorizonDB** · Azure 측정으로 확인 · 앱 계정에서 RLS 조건 5개 정답, RLS와 DiskANN을 함께 써도 정답. 규모 있는 데이터는 미측정 ([확인 결과](../results.md#r-rls))

</details>

<a id="sec-04"></a>
## SEC-04 · 앱 보안 필터(그룹 문자열 필터)로 권한 제한

**요청자 그룹을 필터로 넘겨 권한 밖 문서를 걸러도 안전한가요?**

결정 단계: [2단계 필수 기능 G3](../decision-tree.md#g3)

> 클라이언트가 그룹 값을 위조해 보내는 경우를 실패 사례에 넣어 시험합니다.

| 서비스 | 판정 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|---|
| AI Search | ✅ 지원 | [문서+실측](../results.md#r-filter) | 서버가 요청자 그룹을 결정해 $filter에 넣습니다. 순위를 매긴 뒤 결과를 숨기는 방식으로 권한 필터를 대신하지 않습니다. | 문자열 필터는 인증이나 인가가 아니므로 클라이언트가 보낸 그룹 값을 그대로 쓰지 않습니다. |
| PG Flexible | ✅ 지원 | [문서+실측](../results.md#r-filter) | 요청자 그룹은 서버가 정하고, 쿼리 조건 또는 RLS로 적용합니다. 클라이언트가 보낸 그룹 값을 그대로 쓰지 않습니다. | — |
| HorizonDB | ✅ 지원 | [문서+실측](../results.md#r-filter) | 요청자 그룹은 서버가 정합니다. 같은 테이블의 조건이면 DiskANN이 탐색 중에 처리합니다. 조인 조건은 '조인·RLS 권한 조건을 벡터 탐색 중에 처리' 요건을 참조합니다. | — |

<details><summary>근거 원문</summary>

- **AI Search** · 공식 문서 · [A-SEC](../sources.md#src-a-sec) (2026-12-17) 기본 제공 ACL을 쓸 수 없을 때의 보안 필터 패턴입니다. 문자열 필터는 인증이나 인가 기능이 아닙니다.
  > “For search solutions that can't use the built-in access control list (ACL) support for document-level authorization, Foundry IQ (Azure AI Search) supports creating a filter that trims search results based on a string containing a group or user identity.”
  > “There's no authentication or authorization through the security principal.”
- **AI Search** · Azure 측정으로 확인 · 서버 측 권한 필터를 넣은 모든 검색에서 권한 밖 문서 0건 ([확인 결과](../results.md#r-filter))
- **PG Flexible** · 공식 문서 · [PG-RLS](../sources.md#src-pg-rls) (2026-12-17) 행 수준 보안 정책은 명령이나 역할, 또는 둘 다에 맞춰 지정할 수 있습니다.
  > “Row security policies can be specific to commands, or to roles, or to both.”
  > “tables can have row security policies that restrict, on a per-user basis, which rows can be returned by normal queries”
- **PG Flexible** · Azure 측정으로 확인 · 권한 필터를 넣은 모든 검색에서 권한 밖 문서 0건 ([확인 결과](../results.md#r-filter))
- **HorizonDB** · 공식 문서 · [H3](../sources.md#src-h3) (2026-12-14) 같은 테이블의 조건은 인덱스 탐색 안에서 필터링합니다.
  > “Predicate is evaluated inside the index walk. The index keeps fetching matching candidates until LIMIT is satisfied.”
  > “Predicates must reference columns of the same table as the indexed vector.”
- **HorizonDB** · Azure 측정으로 확인 · 권한 필터를 넣은 모든 검색에서 권한 밖 문서 0건 ([확인 결과](../results.md#r-filter))

</details>

<a id="sec-05"></a>
## SEC-05 · 기밀 컴퓨팅(Confidential Compute) 필수

**검색 서비스에 Confidential Compute를 켜야 합니다. 어떤 기능이 제한되나요?**

결정 단계: [2단계 필수 기능 G3](../decision-tree.md#g3)

| 서비스 | 판정 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|---|
| AI Search | ◐ 부분 지원 | 문서 | Confidential Compute를 켜면 semantic ranker(의미 기반 재정렬), agentic retrieval, query rewrite, skillset 실행이 제한됩니다. 이 기능들 없이 설계합니다. | — |
| PG Flexible | ◐ 부분 지원 | 문서 | Azure 기밀 컴퓨팅 문서에서 지원 프로세서, 지원 리전, 기능 제한을 확인했습니다. 기밀 컴퓨팅은 제공되지만 리전과 일부 기능에 제한이 있습니다. | 프로세서는 AMD SEV-SNP만 지원되며 Intel TDX는 지원되지 않습니다.<br>문서는 기밀 컴퓨팅을 UAE North와 West Europe 리전에서만 제공한다고 명시합니다. 한국 중부 리전은 이 목록에 없습니다.<br>문서의 비교표는 원격 증명(Remote attestation)을 기밀 컴퓨팅 VM은 Yes, 이 서비스는 No로 표기합니다.<br>기밀 컴퓨팅이 아닌 버전에서 기밀 버전으로 특정 시점 복원(PITR)을 할 수 없습니다. |
| HorizonDB | ⏳ 추가 확인 필요 | 문서 | HorizonDB 문서에는 기밀 컴퓨팅(Confidential Compute)에 대한 설명이 없습니다. GA 직후라 문서가 보강될 수 있으므로 제품팀 확인 전까지 보류합니다. 문서에서 확인한 보안 기능은 저장 데이터 암호화(SMK, CMK)입니다. | 저장 데이터 암호화는 서비스 관리 키(SMK)와 고객 관리 키(CMK, 미리 보기) 두 방식으로 설명됩니다. |

<details><summary>근거 원문</summary>

- **AI Search** · 공식 문서 · [A10](../sources.md#src-a10) (2026-11-26) Confidential Compute를 켜면 agentic retrieval, semantic ranker, query rewrite, skillset 실행이 비활성화되거나 제한됩니다.
  > “Deploys your Foundry IQ service on confidential VMs to process data in a hardware-based trusted execution environment.”
  > “Confidential computing disables or restricts certain features, including agentic retrieval, semantic ranker, query rewrite, and skillset execution.”
- **PG Flexible** · 공식 문서 · [N-PG-02](../sources.md#src-n-pg-02) (2026-07-14) Flexible Server의 기밀 컴퓨팅은 AMD SEV-SNP 기반 VM SKU로 활성화됩니다. 리전, 프로세서, 복원, 원격 증명에 제한이 있습니다.
  > “Only AMD SEV-SNP processors are supported.”
  > “Intel TDX processors aren't currently supported for Azure Database for PostgreSQL flexible server.”
  > “Confidential Computing is only available in the following regions: UAE North region, and West Europe.”
  > “Remote attestation Yes No”
  > “Point-in-time restore (PITR) from nonconfidential compute versions to confidential ones isn't allowed.”
- **HorizonDB** · 공식 문서 · [N-HZ-04](../sources.md#src-n-hz-04) (2026-11-19) 문서는 저장 데이터 암호화 방식만 설명합니다. 기밀 컴퓨팅이나 처리 중인 데이터의 보호에 대한 문구는 찾지 못했습니다.
  > “Azure HorizonDB supports two modes of data encryption at rest: service-managed keys (SMK) and customer-managed keys (CMK) (preview).”

</details>


---

← [식별자·정확 일치](02-identifier-exact-match.md) · **다음 단계** → [반영 지연·트랜잭션·동기화](04-freshness-sync.md)

문서 근거 기준일 2026-12-17 · Azure 측정 2026-12-18~2026-12-20 · [읽는 법](../reading.md) · [근거 출처](../sources.md)
