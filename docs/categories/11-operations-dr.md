<!-- 이 파일은 scripts/build.py 가 data/ 에서 생성합니다. 직접 수정하지 말고 data/ 를 고친 뒤 다시 생성하십시오. -->

# 운영·DR — 요건 상세

> 가용성 복제본, 리전 간 복구, CMK와 지역 중복 백업, 읽기 확장, 네트워크, 업그레이드, 유휴 비용을 다룹니다.

요건 7개를 질문, 서비스별 판정과 확인 방법, 적용 방법과 제약, 근거 원문 순서로 정리했습니다. 기호와 확인 방법은 [읽는 법](../reading.md)에 있습니다.

| ID | 요건 | 결정 단계 | AI Search | PG Flexible | HorizonDB |
|---|---|---|---|---|---|
| [OPS-01](#ops-01) | 읽기·쓰기 SLA를 충족하는 고가용성 구성 | G11 | ✅<sup>†</sup> · 문서 | ✅ · 문서 | ✅ · 문서 |
| [OPS-02](#ops-02) | 리전 간 DR(자동 복제 또는 셀프서비스 복원) | G11 | 🔧 · 문서 | ✅ · 문서 | ◐ · 문서 |
| [OPS-03](#ops-03) | 고객 관리형 키(CMK)와 지역 중복 백업 동시 사용 | G11 | ◐ · 문서 | ✅ · 문서 | ❌ · 문서 |
| [OPS-04](#ops-04) | 읽기 확장(읽기 노드·복제본 추가) | G11 | ✅ · 문서 | ✅ · [문서+실측](../results.md#r-sync) | ✅ · [문서+실측](../results.md#r-sync) |
| [OPS-05](#ops-05) | 메이저 버전 in-place 업그레이드 | G11 | ✅<sup>†</sup> · 문서 | ✅ · 문서 | ❌ · [실측](../results.md#r-operations) |
| [OPS-06](#ops-06) | 유휴 시간 비용 최소화(자동 정지·재개) | 규모·비용 | ◐ · 문서 | 🔧 · 문서 | 🔧 · [문서+실측](../results.md#r-operations) |
| [OPS-07](#ops-07) | VNet 주입·내장 연결 풀러(PgBouncer) | G11 | ❌<sup>†</sup> · [실측](../results.md#r-operations) | ✅ · 문서 | ❌ · 문서 |

<a id="ops-01"></a>
## OPS-01 · 읽기·쓰기 SLA를 충족하는 고가용성 구성

**검색 서비스에 읽기·쓰기 SLA가 필요합니다. 최소 구성은 무엇이고 비용에 어떻게 반영되나요?**

결정 단계: [2단계 필수 기능 G11](../decision-tree.md#g11)

> 개발용 1노드 구성과 운영 HA 구성을 섞어 비교하지 않습니다. 이 가이드에는 SLA % 수치를 적지 않으며, AI Search와 HorizonDB의 수치는 Learn 본문에서 찾지 못했습니다. 판정은 문서에 HA와 SLA 구성 조건이 있는지만 본 것이고, 실제 가용성이나 SLA 충족은 검증하지 않았습니다.

| 서비스 | 판정 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|---|
| AI Search | ✅ 지원<sup>†</sup> | 문서 | Dedicated SLA의 복제본 조건을 맞춥니다. 읽기 SLA는 복제본 2개, 읽기·쓰기 SLA는 3개 이상이 필요합니다. | 예를 들어 S1 1파티션은 복제본 1개일 때 월 $245.28, 3개일 때 월 $735.84입니다. 검색 단위 비용만 계산했으며, Korea Central 정가 $0.336/SU·시간에 730시간을 곱했습니다. |
| PG Flexible | ✅ 지원 | 문서 | HA 대기 서버를 구성하고 그 비용을 반영합니다. | — |
| HorizonDB | ✅ 지원 | 문서 | 쓰기 노드와 읽기 노드로 구성하고, HA 노드의 컴퓨트 비용을 반영합니다. | Learn 본문에서 공식 SLA % 수치를 찾지 못했습니다. |

<details><summary>근거 원문</summary>

- **AI Search** · 공식 문서 · [A17](../sources.md#src-a17) (2026-12-16) SLA를 받으려면 읽기 전용은 복제본 2개, 읽기·쓰기는 3개 이상이 필요합니다.
  > “If you use the Dedicated pricing model, configure at least two replicas for read-only workloads, or at least three replicas for read-write workloads.”
  > “However, you need at least three replicas to receive a read-write SLA.”
- **AI Search** · 공식 문서 · [PRICE](../sources.md#src-price) (2026-12-17) Korea Central의 S1 정가는 $0.336/SU·시간(USD)입니다.
  > “"currencyCode":"USD","tierMinimumUnits":0.0,"retailPrice":0.336,"unitPrice":0.336,"armRegionName":"koreacentral"”
  > “"meterName":"Standard S1 Unit","productId":"DZH318Z0BQKZ","skuId":"DZH318Z0BQKZ/003B","productName":"Azure AI Search","skuName":"Standard S1","serviceName":"Azure Cognitive Search"”
  > “"serviceFamily":"Web","unitOfMeasure":"1 Hour","type":"Consumption"”
- **AI Search** · 계산 · $0.336 × 730시간 × SU 수로 계산합니다.
- **PG Flexible** · 공식 문서 · [P6](../sources.md#src-p6) (2026-11-30) 물리적으로 분리된 대기 서버로 고가용성을 제공합니다.
  > “Azure Database for PostgreSQL supports high availability by provisioning physically separated primary and standby replicas.”
  > “Azure Database for PostgreSQL supports both zone-redundant and zonal models for high availability configurations.”
- **HorizonDB** · 공식 문서 · [H-REL](../sources.md#src-h-rel) (2026-11-18) 풀마다 쓰기 노드 1개와, 장애 조치 후보가 되는 읽기 노드를 최대 15개까지 둘 수 있습니다.
  > “Each pool has one writer node, which accepts writes and reads, and can have up to 15 reader nodes, which serve reads and act as failover candidates for the writer node.”
- **HorizonDB** · 공식 문서 · [H1](../sources.md#src-h1) (2026-11-30) 클러스터는 쓰기 노드 하나와 읽기 노드로 구성되며, 읽기 노드가 장애 조치 대상이 됩니다.
  > “A cluster can have one writer node and up to 15 reader nodes in total, across all its pools.”
  > “Reader nodes in the read-write pool also act as failover target. If the writer node becomes unavailable, Azure HorizonDB promotes one of them to be the new writer node.”
- **HorizonDB** · 공식 문서 · [H8](../sources.md#src-h8) (2026-12-17) vCore와 저장 용량으로 과금하며, HA 노드의 컴퓨트도 과금에 포함됩니다.
  > “Pricing is per vCore and based on the compute you provision for both the primary instance and high availability replicas—ensuring consistent performance across all nodes.”
  > “You are charged for the storage allocated for the data and logs.”

</details>

<a id="ops-02"></a>
## OPS-02 · 리전 간 DR(자동 복제 또는 셀프서비스 복원)

**리전 장애가 나면 다른 리전으로 복구할 수 있어야 합니다.**

결정 단계: [2단계 필수 기능 G11](../decision-tree.md#g11)

| 서비스 | 판정 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|---|
| AI Search | 🔧 대체 구성 | 문서 | 원본을 보관해 두고, 다른 리전의 검색 서비스로 재색인한 뒤 전환하는 경로를 둡니다. 실질 RTO는 전체 재색인에 걸리는 시간으로 측정합니다. | 리전 간 자동 복제나 셀프서비스 복원 기능이 없습니다. |
| PG Flexible | ✅ 지원 | 문서 | 신뢰성 문서와 읽기 복제본 문서에서 두 가지 DR 수단을 확인했습니다. 하나는 비동기로 복제하고 수동으로 승격하는 교차 리전 읽기 복제본입니다. 다른 하나는 페어 리전에 새 서버를 만드는 지역 중복 백업 복원입니다. 두 수단 모두 Flexible Server에서 셀프서비스로 실행합니다. | 교차 리전 복제는 비동기이며, 복제 지연은 보통 수 분 이상이고 더 길어질 수도 있습니다.<br>Azure는 리전 장애가 나도 읽기 복제본을 자동으로 승격하지 않으므로 운영자가 직접 승격해야 합니다.<br>리전 장애 때 강제 승격하면 아직 복제되지 않은 데이터를 영구히 잃을 수 있습니다.<br>주 서버에 직접 연결되는 읽기 복제본은 최대 5개입니다. PostgreSQL 14 이상에서는 계단식 복제본을 포함해 최대 30개까지 둘 수 있습니다.<br>지역 중복 백업은 페어가 있는 리전에서 페어 리전으로 비동기 복제되며, 복원하면 페어 리전에 새 서버가 만들어집니다. |
| HorizonDB | ◐ 부분 지원 | 문서 | 지역 중복 백업을 사용합니다. | 다른 리전에 읽기 노드를 둘 수 없습니다.<br>지역 중복 백업은 CMK와 함께 켤 수 없습니다. 이 제약은 고객 관리형 키와 지역 중복 백업 동시 사용 요건에서 다룹니다. |

<details><summary>근거 원문</summary>

- **AI Search** · 공식 문서 · [A17](../sources.md#src-a17) (2026-12-16) 리전 간 자동 복제와 셀프서비스 복원을 제공하지 않습니다.
  > “Foundry IQ doesn't automatically replicate indexes or fail over between regions.”
  > “Because Foundry IQ isn't a primary data storage solution, it doesn't provide self-service backup and restore options.”
- **PG Flexible** · 공식 문서 · [P11](../sources.md#src-p11) (2026-07-16) 읽기 복제본 수 한도
  > “You can replicate from the primary server to up to five replicas.”
  > “supporting up to 30 read replica servers with the primary server allowing up to five read replicas”
- **PG Flexible** · 공식 문서 · [P11](../sources.md#src-p11) (2026-07-16) 교차 리전 읽기 복제본은 비동기로 복제되며, 리전 장애에는 수동 승격으로 대응합니다. 지역 중복 백업은 페어 리전에 복제되고, 복원하면 새 서버가 만들어집니다.
  > “You can deploy up to five read replicas, which can optionally be in different Azure regions.”
  > “Region support: You can create cross-region read replicas in any region that supports Azure Database for PostgreSQL.”
  > “Replication lag is typically at least several minutes, but it can be longer.”
  > “Azure doesn't promote read replicas automatically, even if there's a region failure.”
  > “During a region outage, you must perform a forced promotion, which results in the permanent loss of any unreplicated data.”
  > “In Azure regions with pairs, you can configure geo-redundant backup storage at server creation time to replicate backups to the Azure paired region for extra protection against region failures.”
  > “When you restore a geo-redundant backup, you create a new server in the paired region.”
- **PG Flexible** · 공식 문서 · [P11](../sources.md#src-p11) (2026-07-16) 읽기 복제본은 다른 리전에 배치한 뒤 재해 복구 시 읽기-쓰기 서버로 승격할 수 있으며, 계단식 복제는 PostgreSQL 14 이상에서 지원됩니다.
  > “You can also deploy read replicas in a different region and promote them to a read-write server if disaster recovery is needed.”
  > “supporting up to 30 read replica servers with the primary server allowing up to five read replicas”
  > “Cascading read replicas are supported on intermediate replicas with PostgreSQL version 14 and above.”
- **HorizonDB** · 공식 문서 · [H-REL](../sources.md#src-h-rel) (2026-11-18) 페어 리전에 있는 클러스터는 리전 전체 장애가 나면 지역 중복 백업으로 다른 리전에 새 클러스터를 만들어 복구할 수 있습니다.
  > “For clusters in paired regions, you can configure geo-redundant backups to recover to a new cluster in any region where Azure HorizonDB is available after a region-wide failure.”
- **HorizonDB** · 공식 문서 · [H1](../sources.md#src-h1) (2026-11-30) 다른 리전에 읽기 노드를 둘 수 없습니다.
  > “Reader nodes in another region aren't supported. For disaster recovery, use geo-redundant backup and restore to the paired region.”
- **HorizonDB** · 공식 문서 · [H12](../sources.md#src-h12) (2026-11-19) 지역 중복 백업은 페어 리전으로 비동기 복제되며, 이를 이용해 geo-restore할 수 있습니다.
  > “When you configure a cluster with geo-redundant backup, backup data and write-ahead log (WAL) records are replicated asynchronously to the paired region.”
  > “Point-in-time restore to the paired region isn't supported.”

</details>

<a id="ops-03"></a>
## OPS-03 · 고객 관리형 키(CMK)와 지역 중복 백업 동시 사용

**금융·공공 기준에 맞추려면 CMK 암호화와 DR용 지역 중복 백업을 함께 켜야 합니다.**

결정 단계: [2단계 필수 기능 G11](../decision-tree.md#g11)

| 서비스 | 판정 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|---|
| AI Search | ◐ 부분 지원 | 문서 | AI Search는 CMK 암호화를 공식 지원합니다. 그러나 자체 백업과 복원 기능, 리전 간 자동 복제와 장애 조치는 없습니다. 백업은 샘플 스크립트로 하고, 다중 리전은 사용자가 직접 구성해야 합니다. CMK와 리전 간 DR 백업을 함께 쓰는 구성은 문서에서 찾지 못했습니다. | CMK 암호화는 되돌릴 수 없으며, 서비스가 키에 접근할 수 없게 되면 인덱스를 사용할 수 없습니다.<br>CMK를 쓰려면 purge protection을 켜야 합니다.<br>자체 백업과 복원 기능이 없어 index-backup-restore 샘플로 사용자가 직접 백업합니다.<br>리전 간 인덱스 자동 복제와 장애 조치가 없으므로 다중 리전 구성과 동기화는 사용자가 맡습니다. |
| PG Flexible | ✅ 지원 | 문서 | Azure 데이터 암호화 문서에서 고객 관리형 키(CMK)를 설정하면서 지역 중복 백업을 함께 켜는 절차와 키 요구사항을 확인했습니다. 문서는 두 기능을 함께 구성할 수 있다고 명시합니다. | 지역 중복 백업을 켜면 주 리전과 페어 리전에 키 저장소와 키가 각각 필요합니다.<br>백업 복사본은 페어 리전 키로 암호화됩니다.<br>데이터 암호화 키 저장소는 서버와 같은 리전에 있어야 합니다.<br>프로비저닝할 때 Data encryption key에서 Customer-managed key를 선택합니다. |
| HorizonDB | ❌ 미지원 | 문서 | 별도의 복제와 백업 아키텍처가 필요합니다. | CMK와 지역 중복 백업은 클러스터를 만들 때만 선택할 수 있고, 둘을 함께 켤 수 없습니다. |

<details><summary>근거 원문</summary>

- **AI Search** · 공식 문서 · [N-AS-05](../sources.md#src-n-as-05) (2026-02-24) 고객 관리형 키(CMK)를 구성해 자체 암호화 키로 데이터를 보호할 수 있습니다.
  > “You can configure customer-managed keys (CMK) to manage your own encryption keys.”
- **AI Search** · 공식 문서 · [N-AS-03](../sources.md#src-n-as-03) (2026-11-09) 2026-03-01-preview API부터는 서비스 수준에서도 CMK를 구성할 수 있습니다.
  > “you can configure a customer-managed key at the service level on the Foundry IQ service itself”
- **AI Search** · 공식 문서 · [N-AS-03](../sources.md#src-n-as-03) (2026-11-09) CMK 암호화는 되돌릴 수 없습니다.
  > “Encryption with a CMK is irreversible.”
- **AI Search** · 공식 문서 · [N-AS-03](../sources.md#src-n-as-03) (2026-11-09) CMK로 암호화한 인덱스는 서비스가 키에 접근할 수 있을 때만 사용할 수 있습니다.
  > “After encryption with CMK, an index is only accessible if the Foundry IQ service has access to the key.”
- **AI Search** · 공식 문서 · [N-AS-03](../sources.md#src-n-as-03) (2026-11-09) CMK를 쓰려면 key vault에 purge protection을 켜야 합니다.
  > “Purge protection isn't enabled by default, but it's required for encryption with a CMK in Foundry IQ.”
- **AI Search** · 공식 문서 · [A17](../sources.md#src-a17) (2026-12-16) 자체 백업과 복원 기능은 제공하지 않습니다.
  > “Because Foundry IQ isn't a primary data storage solution, it doesn't provide self-service backup and restore options.”
- **AI Search** · 공식 문서 · [A17](../sources.md#src-a17) (2026-12-16) index-backup-restore 샘플로 인덱스 정의와 문서를 JSON 파일로 백업할 수 있으며, 복원 절차는 실제로 쓰기 전에 시험해야 합니다.
  > “you can use the index-backup-restore sample for .NET or Python to back up your index definition and its documents to a series of JSON files”
- **AI Search** · 공식 문서 · [A17](../sources.md#src-a17) (2026-12-16) 인덱스는 리전 간에 자동으로 복제되거나 장애 조치되지 않습니다.
  > “Foundry IQ doesn't automatically replicate indexes or fail over between regions.”
- **AI Search** · 공식 문서 · [A17](../sources.md#src-a17) (2026-12-16) 리전 간 복구는 사용자가 여러 리전에 서비스를 배포해 구성해야 합니다.
  > “You can deploy multiple Foundry IQ services in different regions to improve resilience to region-wide failures.”
- **PG Flexible** · 공식 문서 · [N-PG-01](../sources.md#src-n-pg-01) (2026-07-14) CMK 암호화와 지역 중복 백업을 함께 구성할 수 있으며, 백업용 두 번째 키 저장소와 ID를 페어 리전에 둡니다.
  > “If your server has geo-redundant backups enabled, you need one key on each of the key stores.”
  > “By using the second key, you encrypt the copies of the backups that are asynchronously copied over the paired region of your server.”
  > “If your server has geo-redundant backups enabled, you need to create a second key store.”
  > “You must deploy the key store that keeps the data encryption key in the same region as your server.”
  > “For Data encryption key, select the Customer-managed key radio button.”
  > “If your server has geo-redundant backups enabled, you can configure the key used for encryption of geo-redundant backups, and the identity used to access that key.”
- **HorizonDB** · 공식 문서 · [H12](../sources.md#src-h12) (2026-11-19) CMK와 지역 중복 백업은 함께 쓸 수 없고, 지역 중복 백업은 클러스터를 만들 때만 켤 수 있습니다.
  > “A cluster can use geo-redundant backups or customer-managed keys (CMK), but not both.”
  > “You must enable geo-redundant backup when you create the cluster; you can't enable it on an existing cluster.”

</details>

<a id="ops-04"></a>
## OPS-04 · 읽기 확장(읽기 노드·복제본 추가)

**읽기 요청이 많아 읽기 노드를 늘려야 합니다.**

결정 단계: [2단계 필수 기능 G11](../decision-tree.md#g11)

> 노드별 연결 수와 요청량, 커밋 직후 읽기 지연, 재연결 시간을 측정합니다. 읽기 노드 수만 보고 결정하지 않습니다.

| 서비스 | 판정 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|---|
| AI Search | ✅ 지원 | 문서 | 복제본을 추가합니다. | — |
| PG Flexible | ✅ 지원 | [문서+실측](../results.md#r-sync) | 읽기 복제본을 추가하고 복제 지연을 측정합니다. 주 서버에 직접 연결되는 복제본은 최대 5개이고, PG14 이상에서는 계단식 복제본을 포함해 총 30개까지 둘 수 있습니다. | — |
| HorizonDB | ✅ 지원 | [문서+실측](../results.md#r-sync) | 공유 스토리지 위에 읽기 노드를 최대 15개까지 추가합니다. 읽기 엔드포인트가 하나인 구성을 기준으로 설계합니다. | 같은 문서 페이지에 다중 read pool 설명과 미지원 표기가 함께 나옵니다. |

<details><summary>근거 원문</summary>

- **AI Search** · 공식 문서 · [A17](../sources.md#src-a17) (2026-12-16) Dedicated 요금 모델에서는 복제본 수를 구성하며, 추가 복제본은 읽기에 쓰입니다.
  > “In the Dedicated pricing model, you select a service tier and configure the replicas and partitions for your service.”
  > “Standard and Storage Optimized services support up to 12 replicas.”
  > “The other replicas are used for read operations.”
- **PG Flexible** · 공식 문서 · [P11](../sources.md#src-p11) (2026-07-16) 주 서버 직속 복제본은 5개, 계단식 복제본을 포함하면 총 30개까지입니다.
  > “supporting up to 30 read replica servers with the primary server allowing up to five read replicas”
  > “Cascading read replicas are supported on intermediate replicas with PostgreSQL version 14 and above.”
- **PG Flexible** · Azure 측정으로 확인 · 읽기 복제본을 추가해 조회 ([확인 결과](../results.md#r-sync))
- **HorizonDB** · 공식 문서 · [H1](../sources.md#src-h1) (2026-11-30) 읽기 노드는 최대 15개입니다.
  > “A cluster can have one writer node and up to 15 reader nodes in total, across all its pools.”
  > “Add reader nodes to horizontally scale reads across nodes.”
- **HorizonDB** · 공식 문서 · [H1](../sources.md#src-h1) (2026-11-30) Limitations 표는 클러스터당 컴퓨트 풀을 하나만 지원한다고 표시합니다.
  > “Read pools | Not available | Only one compute pool per cluster is supported.”
- **HorizonDB** · Azure 측정으로 확인 · 읽기 노드를 추가해 조회 ([확인 결과](../results.md#r-sync))

</details>

<a id="ops-05"></a>
## OPS-05 · 메이저 버전 in-place 업그레이드

**PostgreSQL 메이저 버전을 같은 서버에서 올려야 합니다.**

결정 단계: [2단계 필수 기능 G11](../decision-tree.md#g11)

| 서비스 | 판정 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|---|
| AI Search | ✅ 지원<sup>†</sup> | 문서 | AI Search에는 고객이 고르는 엔진 메이저 버전이 없고, Microsoft가 패치와 서비스 업데이트를 적용합니다. 같은 서비스를 계속 쓰므로 버전을 올리려고 서비스를 옮길 필요가 없습니다. 고객이 할 일은 REST API 버전을 바꿀 때 코드를 맞추는 것입니다. | 유지 관리 시점을 미리 알 수 없고 예약할 수도 없습니다.<br>복제본이 2개 이상이어야 업데이트 중에도 서비스가 계속됩니다.<br>새 기능은 Preview API 버전에 먼저 나오므로, API 버전 전환은 고객 코드의 책임입니다. |
| PG Flexible | ✅ 지원 | 문서 | 메이저 버전 업그레이드 문서에서 in-place 업그레이드 기능을 확인했습니다. 서버 이름이 유지된다는 점과 되돌리기, 복제본, 확장에 대한 제약도 함께 확인했습니다. | 업그레이드가 성공한 뒤 자동으로 되돌리는 방법은 없습니다. 이전 버전이 필요하면 업그레이드 전 시점으로 PITR 복원해 새 서버로 받아야 합니다.<br>in-place 업그레이드 중에는 지역 복제(Geo-replication)가 지원되지 않으므로, 기본 서버를 업그레이드하기 전에 읽기 복제본을 삭제해야 합니다.<br>in-place 업그레이드는 모든 PostgreSQL 확장을 지원하지는 않으며, 사전 검사에서 차단될 수 있습니다. |
| HorizonDB | ❌ 미지원 | [실측](../results.md#r-operations) | 메이저 버전은 클러스터를 만들 때 정합니다. 실제로 PG17 클러스터의 버전을 18로 바꾸는 요청은 변경할 수 없는 속성이라는 오류로 거부됐습니다. 버전을 올리려면 새 클러스터를 만들어 pg_dump와 pg_restore 등으로 데이터를 옮깁니다. | 개요의 제한 표는 in-place 메이저 업그레이드를 지원하지 않는다고 쓰고, 확장 고려사항 문서는 그 기능이 있는 것처럼 설명합니다. 실제 API는 개요와 같게 동작했습니다.<br>마이너 버전은 정기 유지 관리 중 자동으로 올라갑니다.<br>GA 이후 API 버전에서 업그레이드 기능이 추가되면 다시 확인합니다. |

<details><summary>근거 원문</summary>

- **AI Search** · 공식 문서 · [A17](../sources.md#src-a17) (2026-12-16) 서비스 업그레이드 중에도 복제본이 2개 이상이면 서비스가 계속 사용 가능합니다. 사용자가 고르는 메이저 버전 업그레이드에 대한 설명은 아닙니다.
  > “Service upgrades: With two or more replicas, your service remains available during a service upgrade while one replica is updated.”
- **AI Search** · 공식 문서 · [A-SECBUILTIN](../sources.md#src-a-secbuiltin) (2026-02-24) 인프라 보안, 패치, 서비스 업데이트는 Microsoft가 관리합니다.
  > “Microsoft manages infrastructure security, patching, and service updates.”
- **AI Search** · 공식 문서 · [A17](../sources.md#src-a17) (2026-12-16) 유지 관리는 미리 알리지 않으며 시각을 예약할 수 없습니다.
  > “Foundry IQ doesn't provide advance notification or allow scheduling of maintenance at specific times.”
- **AI Search** · 공식 문서 · [A-REST](../sources.md#src-a-rest) (2026-12-01) 새 기능은 Preview API 버전에 먼저 나온 뒤 stable 버전으로 옮겨집니다.
  > “All new features are introduced in preview APIs before transitioning to a stable version.”
- **AI Search** · 설계 해석 · 고객이 관리하는 엔진 버전이 없고 서비스 업데이트를 Microsoft가 적용하므로, 같은 서비스에서 버전을 올려야 한다는 요건의 목적은 충족된다고 해석합니다.
- **PG Flexible** · 공식 문서 · [N-PG-03](../sources.md#src-n-pg-03) (2026-12-15) Flexible Server는 같은 서버에서 메이저 버전을 in-place로 올릴 수 있으며 서버 이름과 설정을 유지합니다. 되돌리기와 복제본, 확장에 제약이 있습니다.
  > “Your Azure Database for PostgreSQL flexible server has a feature that performs an in-place major version upgrade of the server.”
  > “In-place upgrades retain the server name and other settings of the current server after the upgrade of a major version.”
  > “After an in-place major version upgrade is successful, there are no automated ways to revert to the earlier version.”
  > “You can perform a point-in-time recovery (PITR) to a time before the upgrade to restore the previous version on a new server.”
  > “Geo-replication in Azure Database for PostgreSQL isn't supported during in-place upgrades.”
  > “You must delete the read replica (including any cascading read replica) before upgrading the primary server.”
  > “In-place major version upgrades don't support all PostgreSQL extensions.”
- **HorizonDB** · 공식 문서 · [H1](../sources.md#src-h1) (2026-11-30) Limitations 표는 in-place 메이저 버전 업그레이드를 Not available로 표시합니다.
  > “In-place major version upgrade | Not available | You select the PostgreSQL major version when you create the cluster. In-place upgrades to a later major version aren't supported.”
- **HorizonDB** · 공식 문서 · [H-EXTC](../sources.md#src-h-extc) (2026-11-19) in-place major version update를 쓸 때의 확장 주의사항을 설명합니다.
  > “The extensions anon, Apache AGE, dblink, orafce, postgres_fdw, and timescaledb aren't supported for all Azure HorizonDB instance versions when you use the in-place major version update feature.”
- **HorizonDB** · 공식 문서 · [H1](../sources.md#src-h1) (2026-11-30) Limitations 표는 in-place 메이저 버전 업그레이드를 미지원으로 표시하고 설명합니다.
  > “In-place upgrades to a later major version aren't supported.”
- **HorizonDB** · 공식 문서 · [N-HZ-11](../sources.md#src-n-hz-11) (2026-11-17) 버전 정책 문서는 마이너 버전의 자동 업그레이드를 설명하며 메이저 업그레이드 절차는 제시하지 않습니다.
  > “An Azure HorizonDB cluster automatically upgrades minor versions to the Azure preferred PostgreSQL version during periodic maintenance.”
- **HorizonDB** · 공식 문서 · [N-HZ-10](../sources.md#src-n-hz-10) (2026-11-11) 문서화된 이전 경로는 pg_dump로 덤프를 만들고 pg_restore로 복원하는 방식입니다.
  > “Use pg_dump to extract a PostgreSQL database into a dump file.”
- **HorizonDB** · Azure 측정 · ARM으로 postgreSqlVersion 18을 요청하자 ImmutablePropertyOnUpdate 오류로 거부됐고, CLI 도움말도 이 API 버전이 in-place 메이저 버전 업그레이드를 지원하지 않는다고 적었습니다. ([확인 결과](../results.md#r-operations))

</details>

<a id="ops-06"></a>
## OPS-06 · 유휴 시간 비용 최소화(자동 정지·재개)

**업무 시간 외에는 거의 쓰지 않습니다. 유휴 시간의 비용을 0에 가깝게 줄일 수 있나요?**

결정 단계: [3단계 규모·비용](../decision-tree.md#sizing)

| 서비스 | 판정 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|---|
| AI Search | ◐ 부분 지원 | 문서 | Serverless를 검토합니다. Serverless는 유휴 상태에서 컴퓨트 요금이 없고, 요청을 처리하지 않는 동안에는 색인 저장량만 과금됩니다. | 저장 요금은 유휴 상태에서도 계속 발생합니다.<br>오류로 끝난 인덱서 실행도 과금됩니다. |
| PG Flexible | 🔧 대체 구성 | 문서 | 업무 시간이 고정된 개발 DB라면 정지와 시작을 예약해 둡니다. | 정지는 사용자가 직접 실행하는 작업이며, 시작하지 않으면 7일 후 자동으로 시작됩니다. 요청이 들어올 때 자동으로 재개되는 방식이 아닙니다. |
| HorizonDB | 🔧 대체 구성 | [문서+실측](../results.md#r-operations) | 풀을 정지하면 컴퓨트가 할당 해제되어 정지 중에는 컴퓨트 요금이 없습니다. 업무 시간이 고정되어 있다면 풀의 정지와 시작을 예약합니다. 정지와 시작은 풀 단위 작업이며 클러스터 단위 정지는 없습니다. | 정지와 시작은 ARM의 풀 작업으로 실행하며, 측정에서는 정지와 시작에 각각 약 4분이 걸렸습니다.<br>Fabric HorizonDB(Public Preview)의 자동 일시중지는 다른 제품의 기능이므로 GA 후 재확인합니다. |

<details><summary>근거 원문</summary>

- **AI Search** · 공식 문서 · [A16](../sources.md#src-a16) (2026-12-17) Serverless는 CU 시간과 저장량으로 과금하며, 미리 확보해 두는 유휴 용량이 없습니다.
  > “In the Serverless pricing model, there's no compute charge when idle. You pay only for indexed storage while the service isn't processing requests.”
  > “Indexer runs that end in an error are billed.”
  > “Compute usage: Measured in Compute Units per hour (CU/h) and charged based on the work performed (queries, indexing, and other operations).”
  > “Indexed storage: Charged per GB per month based on the size of your indexes.”
  > “The Serverless pricing model charges based on usage, with no pre-provisioned or idle capacity.”
- **PG Flexible** · 공식 문서 · [P-STOP](../sources.md#src-p-stop) (2026-12-17) 서버는 명령으로 정지하며, 수동으로 시작하지 않으면 7일 후 자동으로 시작됩니다.
  > “Server will be automatically started after 7 days if you do not perform a manual start operation”
  > “Use the az postgres flexible-server stop command to stop the compute of a started server.”
- **HorizonDB** · 공식 문서 · [H1](../sources.md#src-h1) (2026-11-30) 과금 항목은 Provisioned Compute(코어 시간)이며, 이 문서에는 정지나 재개 기능이 나오지 않습니다.
  > “Provisioned Compute in core hours”
- **HorizonDB** · 공식 문서 · [H-WAF](../sources.md#src-h-waf) (2026-11-17) 풀을 정지하면 컴퓨트가 할당 해제되어 정지 중에는 컴퓨트 요금이 없고, 쓰지 않는 개발·시험 풀은 업무 시간 외에 정지하라고 권장합니다.
  > “Stopping a pool deallocates its compute, so you don't pay for compute while it's stopped.”
  > “Stop development and test pools when they aren't in use, for example outside working hours.”
- **HorizonDB** · 공식 문서 · [H-POOLSTOP](../sources.md#src-h-poolstop) (2026-10-23) 정지와 시작은 풀 단위 작업이며, 이 API 버전에는 클러스터 단위 정지·시작이 없습니다.
  > “Stops a running HorizonDB pool and deallocates compute. Power operations are supported only at pool scope in this API version; there is no cluster-level stop action.”
- **HorizonDB** · 공식 문서 · [H-POOLSTART](../sources.md#src-h-poolstart) (2026-10-23) 시작도 풀 단위 작업이며 클러스터 단위 시작은 없습니다.
  > “Starts a stopped HorizonDB pool. Power operations are supported only at pool scope in this API version; there is no cluster-level start action.”
- **HorizonDB** · 공식 문서 · [F-HZ-COMPUTE](../sources.md#src-f-hz-compute) (2026-11-06) Fabric HorizonDB는 Public Preview이며, scale to zero를 켜면 유휴 시 자동 일시중지되고 같은 엔드포인트로 연결하면 재개됩니다. Azure HorizonDB와는 다른 제품입니다.
  > “Fabric HorizonDB is in public preview.”
  > “Where scale to zero is enabled, an idle database can pause automatically.”
  > “A connection through the same endpoint resumes a paused database.”
- **HorizonDB** · Azure 측정으로 확인 · ARM의 풀 정지와 시작 작업으로 약 3분 40초 뒤 정지, 약 4분 20초 뒤 준비 상태 ([확인 결과](../results.md#r-operations))

</details>

<a id="ops-07"></a>
## OPS-07 · VNet 주입·내장 연결 풀러(PgBouncer)

**DB를 고객 VNet에 직접 주입하고 내장 PgBouncer를 써야 합니다.**

결정 단계: [2단계 필수 기능 G11](../decision-tree.md#g11)

| 서비스 | 판정 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|---|
| AI Search | ❌ 미지원<sup>†</sup> | [실측](../results.md#r-operations) | AI Search는 고객 VNet 밖에서 운영되는 PaaS이며, VNet 주입과 내장 연결 풀러 개념이 없습니다. 들어오는 연결은 프라이빗 엔드포인트로, 검색 서비스가 원본에 나가는 연결은 공유 사설 링크로 격리합니다. | 프라이빗 엔드포인트는 VNet의 클라이언트가 Private Link로 접근하는 방식이며 VNet 주입과 다릅니다.<br>인덱서가 VNet 안의 원본을 읽으려면 공유 사설 링크와 대상 리소스의 연결 승인이 필요합니다. |
| PG Flexible | ✅ 지원 | 문서 | VNet 주입(프라이빗 액세스) 문서와 내장 PgBouncer 문서에서 두 기능의 지원 조건을 확인했습니다. 두 기능은 함께 쓸 수 있으며, PgBouncer는 Burstable 계층에서 지원되지 않습니다. | PgBouncer는 General Purpose와 Memory Optimized 계층에서 지원되며 Burstable 계층에서는 지원되지 않습니다.<br>PgBouncer는 선택 기능이며 서버마다 켭니다.<br>VNet 주입으로 고객 가상 네트워크에 Flexible Server를 배포할 수 있습니다.<br>PgBouncer는 공개 연결과 비공개 연결을 모두 지원합니다. |
| HorizonDB | ❌ 미지원 | 문서 | VNet 주입 대신 프라이빗 엔드포인트(Private Link)로 연결하고, 연결 풀은 앱 쪽 외부 연결 풀러로 둡니다. | VNet 주입과 내장 PgBouncer를 지원하지 않습니다. |

<details><summary>근거 원문</summary>

- **AI Search** · 공식 문서 · [N-AS-04](../sources.md#src-n-as-04) (2026-08-05) 프라이빗 엔드포인트로 VNet의 클라이언트가 Private Link를 통해 검색 서비스에 접근합니다. 이는 서비스의 VNet 주입과 같은 기능이 아닙니다.
  > “Private endpoints for Foundry IQ allow a client on a virtual network to securely access data in a search index over a Private Link.”
- **AI Search** · 공식 문서 · [N-AS-04](../sources.md#src-n-as-04) (2026-08-05) 검색 서비스의 프라이빗 엔드포인트는 들어오는 클라이언트 연결만 제어합니다.
  > “This private endpoint controls inbound client connections only.”
- **AI Search** · 공식 문서 · [A-NSP](../sources.md#src-a-nsp) (2026-11-09) 네트워크 보안 경계 문서는 AI Search를 가상 네트워크 밖에 배포하는 PaaS 리소스로 설명합니다.
  > “A network security perimeter is a logical network boundary around your platform as a service (PaaS) resources that you deploy outside of a virtual network.”
- **AI Search** · Azure 측정 · 서비스를 만드는 CLI 인자와 서비스의 네트워크 규칙 항목에는 VNet이나 서브넷 설정이 없었습니다. 네트워크 규칙은 IP 규칙과 우회(bypass) 설정뿐이었습니다. ([확인 결과](../results.md#r-operations))
- **AI Search** · 설계 해석 · VNet 밖에 배포하는 PaaS이고 VNet이나 서브넷을 지정하는 설정이 없으므로 VNet 주입은 지원하지 않는다고 판단합니다.
- **PG Flexible** · 공식 문서 · [N-PG-04](../sources.md#src-n-pg-04) (2026-07-13) Flexible Server를 고객 Azure 가상 네트워크에 VNet 주입 방식으로 배포합니다.
  > “You can deploy an Azure Database for PostgreSQL flexible server into your Azure virtual network by using virtual network injection.”
- **PG Flexible** · 공식 문서 · [N-PG-05](../sources.md#src-n-pg-05) (2026-11-11) 내장 PgBouncer는 선택 기능입니다. General Purpose와 Memory Optimized 계층에서 공개 네트워크와 비공개 네트워크 모두 지원하며, Burstable에서는 지원하지 않습니다.
  > “PgBouncer is an optional feature that you can enable on a per-database-server basis.”
  > “It's supported on General Purpose and Memory Optimized compute tiers in both public access and private access networks.”
  > “The PgBouncer feature currently doesn't support the Burstable server compute tier.”
  > “PgBouncer in Azure Database for PostgreSQL provides support for both public and private connections.”
- **HorizonDB** · 공식 문서 · [H1](../sources.md#src-h1) (2026-11-30) VNet 주입과 내장 PgBouncer를 지원하지 않습니다.
  > “Virtual network injection | Not available | Azure Private Link is supported. Virtual network integration isn't supported.”
  > “Connection Pooling (PgBouncer) | Not available | You can use an external connection pooler.”

</details>


---

← [규모·용량](10-scale-capacity.md) · **다음 단계** → [기존 DB 활용 예외](12-existing-db-path.md)

문서 근거 기준일 2026-12-17 · Azure 측정 2026-12-18~2026-12-20 · [읽는 법](../reading.md) · [근거 출처](../sources.md)
