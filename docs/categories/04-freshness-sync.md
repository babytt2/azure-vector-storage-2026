<!-- 이 파일은 scripts/build.py 가 data/ 에서 생성합니다. 직접 수정하지 말고 data/ 를 고친 뒤 다시 생성하십시오. -->

# 반영 지연·트랜잭션·동기화 — 요건 상세

> 커밋 직후 반영, 권한 회수, 청크 축소와 삭제의 동기화, 부분 갱신을 다룹니다.

요건 4개를 질문, 서비스별 판정과 확인 방법, 적용 방법과 제약, 근거 원문 순서로 정리했습니다. 기호와 확인 방법은 [읽는 법](../reading.md)에 있습니다.

| ID | 요건 | 결정 단계 | AI Search | PG Flexible | HorizonDB |
|---|---|---|---|---|---|
| [SYNC-01](#sync-01) | 원본 커밋을 즉시 검색 결과에 반영 | G4 | ❌<sup>†</sup> · [문서+실측](../results.md#r-sync) | ✅ · [문서+실측](../results.md#r-sync) | ✅ · [문서+실측](../results.md#r-sync) |
| [SYNC-02](#sync-02) | 검색 사본 갱신 전에도 권한 회수 즉시 적용 | G4 | 🔧<sup>†</sup> · 문서 | ✅ · [문서+실측](../results.md#r-sync) | ✅ · [문서+실측](../results.md#r-sync) |
| [SYNC-03](#sync-03) | 청크 수 감소·원본 삭제 시 구버전 청크 잔존 0건 | G4 | ◐ · [문서+실측](../results.md#r-sync) | ✅<sup>†</sup> · [문서+실측](../results.md#r-sync) | ✅<sup>†</sup> · [문서+실측](../results.md#r-sync) |
| [SYNC-04](#sync-04) | 메타데이터만 자주 부분 갱신하면서 벡터 비저장(stored:false)으로 디스크 절감 | G4 | 🔧 · [문서+실측](../results.md#r-sync) | 🔧 · [실측](../results.md#r-sync) | 🔧 · [실측](../results.md#r-sync) |

![원본 DB의 변경이 검색 결과에 보이는 시점](../figures/sync.svg)

*그림. 원본 DB의 변경이 검색 결과에 보이는 시점* — AI Search는 원본 DB와 별도인 검색 사본이라 인덱서나 앱 푸시가 반영해야 검색됩니다. PG Flexible과 HorizonDB는 원문, 청크, 권한, 벡터를 한 트랜잭션으로 커밋하면 쓰기 노드에서 바로 검색됩니다. 읽기 복제본이나 읽기 노드에서 조회하면 권한 회수나 삭제 직후 잠시 이전 상태가 보일 수 있습니다. 근거: 공식 문서, Azure 실측. 관련 요건: [SYNC-01](04-freshness-sync.md#sync-01), [SYNC-02](04-freshness-sync.md#sync-02), [SYNC-03](04-freshness-sync.md#sync-03).

<a id="sync-01"></a>
## SYNC-01 · 원본 커밋을 즉시 검색 결과에 반영

**결재 상태나 문서를 고치는 트랜잭션이 끝나면 그 즉시 검색 결과가 반드시 달라져야 합니다. 가능한가요?**

결정 단계: [2단계 필수 기능 G4](../decision-tree.md#g4)

> 먼저 원본을 고친 직후 어떤 검색 결과가 반드시 달라져야 하는지 정합니다. 몇 분 뒤 색인이 갱신되어도 되는 문서 포털과는 선택이 달라집니다.

| 서비스 | 판정 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|---|
| AI Search | ❌ 미지원<sup>†</sup> | [문서+실측](../results.md#r-sync) | 인덱서나 push로 비동기 색인하는 검색 사본입니다. 커밋 즉시 검색되어야 한다면 DB 경로가 필요합니다. | DB 원장에서 다시 인가하면 권한 밖 노출은 막을 수 있지만, 아직 색인되지 않은 새 문서는 찾지 못합니다. |
| PG Flexible | ✅ 지원 | [문서+실측](../results.md#r-sync) | 원문, 청크, 권한, 임베딩을 같은 트랜잭션으로 커밋합니다. 즉시 반영은 쓰기 노드에서 커밋 뒤 새 스냅샷으로 조회할 때에 한정합니다. | 트랜잭션 밖에서 만드는 임베딩은 준비되었는지를 별도로 관리합니다. 임베딩이 아직 없는 버전을 검색 대상에 넣을지도 정해야 합니다.<br>읽기 복제본에는 복제 지연이 있으므로 쓰기 노드와 읽기 노드에서 각각 확인합니다.<br>즉시 반영은 함께 커밋한 쓰기 노드에서 커밋 뒤 새 스냅샷으로 조회하는 경로에 한정합니다. 읽기 복제본, 읽기 노드, 캐시, 트랜잭션 밖에서 만드는 임베딩은 여기에 포함되지 않습니다.<br>실측에서 읽기 복제본은 커밋 직후 30회 모두 새 값을 반환했습니다. 부하 없이 관측한 결과이고 복제가 비동기이므로 보장으로 보지 않습니다. |
| HorizonDB | ✅ 지원 | [문서+실측](../results.md#r-sync) | 같은 PostgreSQL 트랜잭션으로 커밋하고, 커밋 직후 조회는 쓰기 엔드포인트로 보냅니다. 읽기 노드에서는 커밋 직후 잠시 이전 값이 보일 수 있습니다. | 실측에서 읽기 엔드포인트는 커밋 직후 30회 모두 이전 값을 반환했고, 새 값이 보이기까지 중앙값 0.14초가 걸렸습니다. 부하 없이 관측한 값이며 지연 시간을 보장하지 않습니다. |

<details><summary>근거 원문</summary>

- **AI Search** · 공식 문서 · [A6](../sources.md#src-a6) (2026-11-17) 인덱서나 push 방식으로 별도 인덱스에 색인합니다.
  > “An indexer in Foundry IQ (Azure AI Search) is a crawler that extracts textual data from cloud data sources and populates a search index using field-to-field mappings between source data and a search index.”
  > “You can run indexers on demand or on a recurring data refresh schedule that runs as often as every five minutes.”
  > “More frequent updates preclude the use of indexers, requiring that you implement a 'push model' that simultaneously pushes data to both Foundry IQ and your external data source for data synchronization.”
- **AI Search** · 설계 해석 · 원본 트랜잭션과 같은 커밋 단위로 묶이지 않는다는 해석입니다.
- **AI Search** · Azure 측정으로 확인 · 푸시 응답 뒤 검색 반영까지 중앙값 0.85~0.87초로 원본 커밋과 동시에 반영되지 않음 ([확인 결과](../results.md#r-sync))
- **PG Flexible** · 공식 문서 · [PG-RLS](../sources.md#src-pg-rls) (2026-12-17) 행 보안 정책으로 사용자별로 접근할 수 있는 행을 제한합니다.
  > “Policy expressions are run as part of the query and with the privileges of the user running the query”
  > “tables can have row security policies that restrict, on a per-user basis, which rows can be returned by normal queries”
- **PG Flexible** · 공식 문서 · [P11](../sources.md#src-p11) (2026-07-16) 읽기 복제본은 비동기로 갱신되므로 복제 지연이 생길 수 있습니다.
  > “Replicas are updated asynchronously by using the PostgreSQL engine's native physical replication technology.”
  > “While the data on the replica eventually becomes consistent with the primary, there might be a delay, which typically ranges from a few seconds to minutes”
- **PG Flexible** · Azure 측정으로 확인 · 커밋한 변경이 같은 트랜잭션 경계로 보이고, 읽기 복제본도 30회 모두 바로 새 값 ([확인 결과](../results.md#r-sync))
- **HorizonDB** · 공식 문서 · [H1](../sources.md#src-h1) (2026-11-30) 클러스터의 모든 노드가 데이터 사본 하나를 공유하며, 쓰기 노드 하나와 여러 읽기 노드로 구성됩니다.
  > “All nodes in the cluster share a single copy of your data.”
  > “A cluster can have one writer node and up to 15 reader nodes in total, across all its pools.”
- **HorizonDB** · Azure 측정으로 확인 · 쓰기 노드에서는 커밋 즉시 반영, 읽기 노드는 중앙값 0.14초 뒤 반영 ([확인 결과](../results.md#r-sync))

</details>

<a id="sync-02"></a>
## SYNC-02 · 검색 사본 갱신 전에도 권한 회수 즉시 적용

**원본에서 권한을 회수하면 검색 사본이 늦게 갱신되더라도 사용자와 LLM에 내용이 전달되지 않아야 합니다. 가능한가요?**

결정 단계: [2단계 필수 기능 G4](../decision-tree.md#g4)

> 검색 결과뿐 아니라 캐시, 하이라이트, 인용 링크, LLM 문맥까지 검사합니다.

| 서비스 | 판정 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|---|
| AI Search | 🔧 대체 구성<sup>†</sup> | 문서 | 검색 단계부터 권한을 제한합니다. 회수가 즉시 적용되어야 한다면 후보 ID를 최신 원장에서 다시 인가한 뒤 본문과 인용을 반환합니다. 원장에 접근할 수 없으면 본문, 요약, 인용을 반환하지 않습니다. | SharePoint 상속 권한 변경이 반영되는 시점과 일반 Blob RBAC의 캐시 지연을 고려해야 합니다. |
| PG Flexible | ✅ 지원 | [문서+실측](../results.md#r-sync) | 권한과 청크가 같은 DB에 있으므로, 쓰기 노드에서 커밋 뒤 새 스냅샷으로 조회하면 RLS나 쿼리 조건이 바로 적용됩니다. 비동기인 읽기 복제본에서는 이를 보장하지 않습니다. | 실측에서 읽기 복제본은 커밋 직후 30회 모두 새 값을 반환했습니다. 부하 없이 관측한 결과이고 복제가 비동기이므로 보장으로 보지 않습니다. |
| HorizonDB | ✅ 지원 | [문서+실측](../results.md#r-sync) | 쓰기 엔드포인트에서 커밋 뒤 새 스냅샷으로 조회하면 같은 DB의 권한 조건이 바로 적용됩니다. 읽기 노드는 커밋 직후 이전 값을 보였으므로, 권한 회수 직후의 조회는 쓰기 엔드포인트로 보내거나 최신 권한을 다시 확인합니다. RLS와 DiskANN을 함께 쓸 때의 제약은 '전체 허용 후 특정 사용자·그룹 제외 규칙 유지' 요건을 참조합니다. | 실측에서 읽기 엔드포인트는 커밋 직후 30회 모두 이전 값을 반환했고, 새 값이 보이기까지 중앙값 0.14초가 걸렸습니다. 부하 없이 관측한 값이며 지연 시간을 보장하지 않습니다. |

<details><summary>근거 원문</summary>

- **AI Search** · 공식 문서 · [A7](../sources.md#src-a7) (2026-12-17) 질의 시점에는 저장된 권한 메타데이터를 쓰며, 권한이 반영되는 시점은 원본과 권한 종류에 따라 다릅니다.
  > “Query-time enforcement uses stored permission metadata, but freshness depends on the type of permission.”
  > “ADLS user and group ACLs are indexed snapshots: ACL-only changes use default-enabled, roughly daily automatic refresh on eligible normal runs, or an explicit permissions resync.”
  > “For SharePoint, incremental processing covers detected item-level changes and supported non-root folder permission changes, including unchanged descendants.”
- **AI Search** · 설계 해석 · 검색 사본과 함께 DB 원장에서 다시 인가하는 설계입니다.
- **PG Flexible** · 공식 문서 · [PG-RLS](../sources.md#src-pg-rls) (2026-12-17) 행 수준 보안 정책의 조건식은 사용자 질의의 조건보다 먼저 각 행에 평가됩니다.
  > “To specify which rows are visible or modifiable according to a policy, an expression is required that returns a Boolean result. This expression will be evaluated for each row prior to any conditions or functions coming from the user's query.”
- **PG Flexible** · Azure 측정으로 확인 · 권한 회수를 포함한 동기화 6단계가 커밋 직후 바로 반영 ([확인 결과](../results.md#r-sync))
- **HorizonDB** · 공식 문서 · [H3](../sources.md#src-h3) (2026-12-14) 필터 조건은 인덱스된 벡터와 같은 테이블의 열을 참조해야 합니다.
  > “Predicates must reference columns of the same table as the indexed vector.”
- **HorizonDB** · Azure 측정으로 확인 · 쓰기 엔드포인트 조회는 즉시 반영, 읽기 노드는 커밋 직후 이전 값 ([확인 결과](../results.md#r-sync))

</details>

<a id="sync-03"></a>
## SYNC-03 · 청크 수 감소·원본 삭제 시 구버전 청크 잔존 0건

**문서를 고쳐 청크가 2개에서 1개로 줄거나 원본을 삭제했을 때, 구버전 청크가 검색에 남거나 늦게 온 이벤트로 되살아나면 안 됩니다. 이를 막을 수 있나요?**

결정 단계: [2단계 필수 기능 G4](../decision-tree.md#g4)

| 서비스 | 판정 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|---|
| AI Search | ◐ 부분 지원 | [문서+실측](../results.md#r-sync) | 인덱스 프로젝션으로 부모 문서와의 연결을 유지합니다. 또는 앱 push 경로에서 원본 ID, 버전, 청크 ID 목록을 관리하고 명시적으로 삭제합니다. 삭제 추적은 첫 수집 전에 설계합니다. | Blob 변경·삭제 추적 문서는 1:N 파싱에 삭제 정책이 적용되지 않는다고 설명합니다. 반면 인덱스 프로젝션 문서는 부모를 삭제하면 자식 청크도 삭제할 수 있다고 설명하므로, 경로마다 실측해야 합니다.<br>인덱스 프로젝션에서는 원문이 짧아져 청크가 줄면 해당 자식 문서가 삭제됩니다. 부모 문서 전체가 삭제되면 데이터 원본의 dataDeletionDetectionPolicy가 삭제를 감지할 때만 자식 문서가 삭제됩니다.<br>문서 지침에 따라 부모 키 필드에는 필드 매핑을 만들지 않습니다.<br>HTTP 207 부분 성공이면 실패한 항목만 다시 보냅니다. 늦게 도착한 구버전이 삭제된 문서를 되살리지 않도록 막아야 합니다. |
| PG Flexible | ✅ 지원<sup>†</sup> | [문서+실측](../results.md#r-sync) | 같은 트랜잭션에서 이전 청크를 삭제하거나 비활성화하고 새 청크를 넣습니다. | — |
| HorizonDB | ✅ 지원<sup>†</sup> | [문서+실측](../results.md#r-sync) | PostgreSQL Flexible과 같습니다. | — |

<details><summary>근거 원문</summary>

- **AI Search** · 공식 문서 · [A-BLOBDEL](../sources.md#src-a-blobdel) (2026-12-17) 변경·삭제 추적 정책 문서입니다. 1:N 색인에는 삭제 정책이 적용되지 않으며, ADLS의 네이티브 삭제는 허용됩니다.
  > “Neither native blob soft delete nor soft delete via custom metadata applies when using one-to-many indexing scenarios.”
  > “Blobs must be in an Azure Blob Storage container, including ADLS Gen2 Blob container.”
- **AI Search** · 공식 문서 · [A-PROJ](../sources.md#src-a-proj) (2026-12-17) 인덱스 프로젝션은 원문이 짧아져 줄어든 청크를 삭제합니다. 부모 문서 전체가 삭제되면 dataDeletionDetectionPolicy가 감지할 때만 자식을 삭제합니다. 부모 키 필드는 매핑하지 않습니다.
  > “If the source content no longer exists (for example, if text is shortened to have fewer chunks), the corresponding child document in the search index is deleted.”
  > “Don't create a field mapping for the parent key field.”
  > “If a parent document is completely deleted from the datasource, the corresponding child documents only get deleted if the deletion is detected by a dataDeletionDetectionPolicy defined on the datasource definition.”
- **AI Search** · 공식 문서 · [A-LARGE](../sources.md#src-a-large) (2026-12-17) 인덱싱 응답 HTTP 207은 일부 문서만 성공했다는 뜻입니다.
  > “207 Multi-Status: This error means that some documents succeeded, but at least one failed.”
- **AI Search** · 공식 문서 · [A-DEL](../sources.md#src-a-del) (2026-12-17) delete 동작으로 검색 인덱스에서 문서를 명시적으로 삭제합니다.
  > “Use the Documents - Index REST API with a delete @search.action to remove it from the search index.”
- **AI Search** · 비공식 사례 · [Q-DUP](../sources.md#src-q-dup) (2025-04) 삭제 감지를 설정하지 않아 원본에 없는 문서가 인덱스에 남은 사례입니다.
  > “the document index count is over 2000 but the blob storage is only 46 pdfs”
  > “could please enable deletion tracking and re-run the indexer.”
  > “Azure AI Search Does Not Automatically Delete Indexed Documents When a Blob is Deleted”
- **AI Search** · 공급자 발표 · [TC-SELFRAG](../sources.md#src-tc-selfrag) (2026-10-22) 원본 삭제와 인덱스 삭제는 별개입니다. 검색 경로에서 애플리케이션이 문서 상태를 확인해야 합니다.
  > “deleting the original PDF from storage does not automatically delete the corresponding records from Azure AI Search.”
  > “Physical cleanup and retrieval eligibility are separate responsibilities.”
  > “The retrieval path must check that status before using retrieved content.”
- **AI Search** · Azure 측정으로 확인 · 앱의 버전 비교와 삭제 계산을 거친 동기화는 6단계 모두 정상. 서비스 자체는 버전을 비교하지 않음 ([확인 결과](../results.md#r-sync))
- **PG Flexible** · 설계 해석 · 원장과 청크가 같은 DB에 있어 버전 교체를 한 트랜잭션으로 처리할 수 있다는 해석입니다.
- **PG Flexible** · 공식 문서 · [N-IN-02](../sources.md#src-n-in-02) (2026-12-18) 트랜잭션으로 묶인 변경은 전부 반영되거나 전혀 반영되지 않습니다(원자성).
  > “A transaction is said to be atomic: from the point of view of other transactions, it either happens completely or not at all.”
  > “Grouping the updates into a transaction gives us this guarantee.”
- **PG Flexible** · 공식 문서 · [N-IN-04](../sources.md#src-n-in-04) (2026-01-09) Flexible Server가 PostgreSQL 커뮤니티 버전을 지원하므로 PostgreSQL 트랜잭션 의미를 따릅니다.
  > “The service supports various major community versions of PostgreSQL.”
- **PG Flexible** · Azure 측정으로 확인 · 트랜잭션으로 반영하는 동기화에서 구버전 청크 잔존 0건 ([확인 결과](../results.md#r-sync))
- **HorizonDB** · 설계 해석 · 원장과 청크가 같은 DB에 있어 버전 교체를 한 트랜잭션으로 처리할 수 있다는 해석입니다.
- **HorizonDB** · 공식 문서 · [H1](../sources.md#src-h1) (2026-11-30) HorizonDB 노드가 PostgreSQL 엔진으로 트랜잭션을 처리하며, 트랜잭션은 WAL이 영속 저장된 뒤에만 확정됩니다.
  > “A node is a server that runs the PostgreSQL database engine and processes your queries and transactions.”
  > “Azure HorizonDB acknowledges a transaction to your application only after WAL storage durably stores the transaction's WAL.”
- **HorizonDB** · 공식 문서 · [N-IN-02](../sources.md#src-n-in-02) (2026-12-18) PostgreSQL 트랜잭션의 원자성 정의입니다. HorizonDB가 PostgreSQL과 호환된다는 문서 인용과 함께 봅니다.
  > “A transaction is said to be atomic: from the point of view of other transactions, it either happens completely or not at all.”
- **HorizonDB** · Azure 측정으로 확인 · 트랜잭션으로 반영하는 동기화에서 구버전 청크 잔존 0건 ([확인 결과](../results.md#r-sync))

</details>

<a id="sync-04"></a>
## SYNC-04 · 메타데이터만 자주 부분 갱신하면서 벡터 비저장(stored:false)으로 디스크 절감

**권한(acl)이나 활성 상태만 자주 바꾸면서, 디스크를 줄이려고 벡터 원본을 저장하지 않는 옵션도 쓰고 싶습니다. 두 가지를 함께 쓸 수 있나요?**

결정 단계: [2단계 필수 기능 G4](../decision-tree.md#g4)

| 서비스 | 판정 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|---|
| AI Search | 🔧 대체 구성 | [문서+실측](../results.md#r-sync) | stored:false를 쓰지 않습니다. 쓴다면 부분 갱신을 금지하고, 벡터를 포함한 전체 문서를 다시 보내는 래퍼를 반드시 거치게 합니다. | stored:false 필드가 있는 문서를 merge나 mergeOrUpload로 갱신할 때 벡터를 함께 보내지 않으면, 기존 벡터가 오류나 경고 없이 사라집니다.<br>stored:false는 필드를 만들 때만 지정할 수 있고 retrievable:false와 함께 써야 합니다. 시맨틱 청킹 가이드의 예시 JSON은 이 조건과 맞지 않으므로 그대로 복사하지 않습니다. |
| PG Flexible | 🔧 대체 구성 | [실측](../results.md#r-sync) | 메타데이터만 UPDATE하면 TOAST에 따로 저장된 벡터는 다시 쓰지 않으므로 벡터 저장량이 늘지 않습니다. 벡터를 저장하지 않는 옵션은 없으며, 디스크를 줄이려면 halfvec으로 저장해 벡터 크기를 절반으로 줄입니다. | UPDATE마다 힙에 새 행 버전이 생기므로 VACUUM이 필요합니다.<br>halfvec은 정밀도가 낮아지므로 고객 데이터로 재현율을 확인합니다. |
| HorizonDB | 🔧 대체 구성 | [실측](../results.md#r-sync) | 메타데이터만 UPDATE하면 TOAST에 따로 저장된 벡터는 다시 쓰지 않으므로 벡터 저장량이 늘지 않습니다. 벡터를 저장하지 않는 옵션은 없으며, 디스크를 줄이려면 halfvec으로 저장합니다. | UPDATE마다 새 행 버전이 생기므로 VACUUM이 필요합니다.<br>이번 시험 전체(적재, 인덱스 생성, 갱신)가 PG Flexible보다 오래 걸렸고 단계별 시간은 남기지 않았으므로, 적재, 인덱스 생성, 갱신 시간을 단계별로 나눠 고객 규모로 측정합니다. |

<details><summary>근거 원문</summary>

- **AI Search** · 공식 문서 · [A18](../sources.md#src-a18) (2026-11-17) stored:false 필드는 부분 갱신에서 벡터를 생략하면 경고 없이 사라집니다. retrievable:false가 필수입니다.
  > “If your indexing strategy uses partial document updates, such as merge or mergeOrUpload on an existing document, setting "stored": false prevents Foundry IQ from preserving the existing vector when the vector field is omitted from the update request.”
  > “Otherwise, the vector data is lost without an error or warning.”
  > “When stored is false, retrievable must be false and can't be changed.”
- **AI Search** · 공식 문서 · [A-SCHUNK](../sources.md#src-a-schunk) (2026-12-17) 시맨틱 청킹 가이드의 예시 JSON은 벡터 필드에 retrievable:true와 stored true, stored false를 함께 적었습니다.
  > “"retrievable": true, "stored": true, "sortable": false, "facetable": false, "key": false, "dimensions": 1536, "stored": false”
- **AI Search** · 비공식 사례 · [U-STOREDFALSE](../sources.md#src-u-storedfalse) (2026-12-15) 같은 현상을 보고한 커뮤니티 글입니다.
  > “One trap: if a vector field has stored set to false, include the vector in every partial update, even when it didn't change, or it gets dropped.”
  > “If your vector fields are not stored, include the vector in the partial update; otherwise, it's dropped on reindexing.”
- **AI Search** · Azure 측정으로 확인 · stored:false 필드는 부분 갱신 뒤 벡터 검색에서 빠지고, stored:true 필드는 유지 ([확인 결과](../results.md#r-sync))
- **PG Flexible** · 공식 문서 · [PG-TOAST](../sources.md#src-pg-toast) (2026-12-20) UPDATE에서 바뀌지 않은 TOAST 값은 그대로 두므로, 벡터를 바꾸지 않는 UPDATE는 TOAST 비용이 없습니다.
  > “During an UPDATE operation, values of unchanged fields are normally preserved as-is; so an UPDATE of a row with out-of-line values incurs no TOAST costs if none of the out-of-line values change.”
- **PG Flexible** · 공식 문서 · [P9](../sources.md#src-p9) (2026-12-17) vector는 차원당 4바이트, halfvec은 차원당 2바이트를 씁니다.
  > “Each vector takes 4 * dimensions + 8 bytes of storage.”
  > “Each half vector takes 2 * dimensions + 8 bytes of storage.”
- **PG Flexible** · 공식 문서 · [P9-SQL](../sources.md#src-p9-sql) (2026-12-20) pgvector는 vector와 halfvec 형식의 저장 방식을 external로 정의합니다.
  > “STORAGE = external”
- **PG Flexible** · Azure 측정 · 메타데이터만 5회 UPDATE해도 TOAST 크기는 16,384,000바이트 그대로였고, halfvec 표의 TOAST와 인덱스는 약 절반이었습니다. ([확인 결과](../results.md#r-sync))
- **HorizonDB** · 공식 문서 · [H11](../sources.md#src-h11) (2026-11-17) 두 인덱스 모두 삽입과 갱신을 제자리에서 반영하므로 별도의 갱신 작업이 필요 없다고 설명합니다.
  > “Both pg_textsearch and DiskANN apply inserts and updates in place.”
- **HorizonDB** · 공식 문서 · [H3](../sources.md#src-h3) (2026-12-14) DiskANN은 제자리 삽입과 갱신을 지원하며 수백만 벡터 규모로 확장된다고 설명합니다.
  > “It accepts in-place inserts and updates, scales to millions of vectors”
- **HorizonDB** · 공식 문서 · [N-HZ-01](../sources.md#src-n-hz-01) (2026-12-08) ai.embed 결과는 real[]이므로 pgvector에 저장하려면 vector로 캐스팅해야 합니다. 문서는 벡터를 열에 저장해 쓰는 방식을 기본으로 설명합니다.
  > “Cast it to vector (or vector(<dimensions>)) for pgvector storage, distance operators, or pgvector/pg_diskann helper functions.”
- **HorizonDB** · 공식 문서 · [PG-TOAST](../sources.md#src-pg-toast) (2026-12-20) UPDATE에서 바뀌지 않은 TOAST 값은 그대로 두므로, 벡터를 바꾸지 않는 UPDATE는 TOAST 비용이 없습니다.
  > “During an UPDATE operation, values of unchanged fields are normally preserved as-is; so an UPDATE of a row with out-of-line values incurs no TOAST costs if none of the out-of-line values change.”
- **HorizonDB** · Azure 측정 · 메타데이터만 5회 UPDATE해도 TOAST 크기는 그대로였고, halfvec 표의 TOAST와 인덱스는 약 절반이었습니다. ([확인 결과](../results.md#r-sync))

</details>


---

← [권한·보안](03-access-control-security.md) · **다음 단계** → [키워드·하이브리드·재정렬](05-hybrid-ranking.md)

문서 근거 기준일 2026-12-17 · Azure 측정 2026-12-18~2026-12-20 · [읽는 법](../reading.md) · [근거 출처](../sources.md)
