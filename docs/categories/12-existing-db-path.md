<!-- 이 파일은 scripts/build.py 가 data/ 에서 생성합니다. 직접 수정하지 말고 data/ 를 고친 뒤 다시 생성하십시오. -->

# 기존 DB 활용 예외 — 요건 상세

> 이미 쓰는 SQL Server, MongoDB 호환 DB, Cosmos DB, PostgreSQL의 API를 유지해야 할 때 비교하는 3개 서비스가 맞는지 확인합니다.

요건 4개를 질문, 서비스별 판정과 확인 방법, 적용 방법과 제약, 근거 원문 순서로 정리했습니다. 기호와 확인 방법은 [읽는 법](../reading.md)에 있습니다.

| ID | 요건 | 결정 단계 | AI Search | PG Flexible | HorizonDB |
|---|---|---|---|---|---|
| [DB-01](#db-01) | 기존 Cosmos DB for NoSQL 문서·파티션 키 유지 | E2 | ❌<sup>†</sup> · 문서 | ❌<sup>†</sup> · 문서 | ❌<sup>†</sup> · 문서 |
| [DB-02](#db-02) | 기존 MongoDB 호환 앱 유지 | E1 | ❌<sup>†</sup> · 문서 | ❌<sup>†</sup> · 문서 | ❌<sup>†</sup> · 문서 |
| [DB-03](#db-03) | 기존 SQL Server(T-SQL) 앱 유지 | E1 | ❌<sup>†</sup> · 문서 | ❌<sup>†</sup> · 문서 | ❌<sup>†</sup> · 문서 |
| [DB-04](#db-04) | 기존 PostgreSQL + pgvector SQL 유지 | G1 | ❌<sup>†</sup> · 문서 | ✅ · [문서+실측](../results.md#r-setup) | ✅ · [문서+실측](../results.md#r-setup) |

<a id="db-01"></a>
## DB-01 · 기존 Cosmos DB for NoSQL 문서·파티션 키 유지

**이미 Cosmos DB for NoSQL을 쓰고 있습니다. 데이터 모델을 바꾸지 않고 벡터 검색을 추가할 수 있나요?**

결정 단계: [1단계 범위 확인 E2](../decision-tree.md#e2)

> Cosmos DB for NoSQL은 이 가이드의 벡터 저장소 비교 대상이 아니며, 대화 이력과 상태 저장 역할로만 다룹니다. 기존 Cosmos 앱의 데이터 모델을 반드시 유지해야 한다면 비교 대상 3개 서비스는 모두 해당하지 않으므로, 이 가이드 범위 밖에서 별도로 검토합니다.

| 서비스 | 판정 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|---|
| AI Search | ❌ 미지원<sup>†</sup> | 문서 | API와 데이터 모델이 다릅니다. 검색용 사본을 두어 병행할 수 있습니다. | — |
| PG Flexible | ❌ 미지원<sup>†</sup> | 문서 | API와 데이터 모델이 다릅니다. | — |
| HorizonDB | ❌ 미지원<sup>†</sup> | 문서 | API와 데이터 모델이 다릅니다. | — |

<details><summary>근거 원문</summary>

- **AI Search** · 설계 해석 · 기존 API와 데이터 모델을 유지하는 요건은 해당 서비스 자체만 충족합니다.
- **AI Search** · 공식 문서 · [N-IN-03](../sources.md#src-n-in-03) (2026-11-09) AI Search는 Portal, REST API, SDK로 접근하는 별도 서비스입니다.
  > “You can access Foundry IQ through the Azure portal, REST APIs, and Azure SDKs for .NET, Java, JavaScript, and Python.”
- **AI Search** · 공식 문서 · [C1](../sources.md#src-c1) (2026-11-17) Cosmos DB for NoSQL은 NoSQL API와 스키마리스 문서 모델을 사용합니다.
  > “Azure Cosmos DB for NoSQL now offers efficient vector indexing and search.”
  > “Each document in your database can contain not only traditional schema-free data”
- **AI Search** · 공식 문서 · [A6](../sources.md#src-a6) (2026-11-17) AI Search 인덱서는 Azure Cosmos DB를 데이터 원본으로 읽어 변경을 감지합니다. 검색용 사본을 병행하는 방식의 근거입니다.
  > “For other data sources like Azure SQL or Azure Cosmos DB, change detection must be enabled.”
- **PG Flexible** · 설계 해석 · 기존 API와 데이터 모델을 유지하는 요건은 해당 서비스 자체만 충족합니다.
- **PG Flexible** · 공식 문서 · [N-IN-05](../sources.md#src-n-in-05) (2026-12-18) PostgreSQL은 SQL을 쓰는 객체관계형 DBMS로, Cosmos DB for NoSQL의 문서 모델 및 API와 다릅니다.
  > “PostgreSQL is an object-relational database management system (ORDBMS)”
  > “It supports a large part of the SQL standard and offers many modern features:”
- **PG Flexible** · 공식 문서 · [C1](../sources.md#src-c1) (2026-11-17) Cosmos DB for NoSQL은 NoSQL 문서 모델을 사용합니다.
  > “Azure Cosmos DB for NoSQL now offers efficient vector indexing and search.”
- **HorizonDB** · 설계 해석 · 기존 API와 데이터 모델을 유지하는 요건은 해당 서비스 자체만 충족합니다.
- **HorizonDB** · 공식 문서 · [H1](../sources.md#src-h1) (2026-11-30) HorizonDB는 PostgreSQL 기반 데이터베이스 서비스로, Cosmos DB for NoSQL의 문서 모델과 다릅니다.
  > “Azure HorizonDB is a cloud-native, fully managed, AI-ready database service built on PostgreSQL.”
- **HorizonDB** · 공식 문서 · [C1](../sources.md#src-c1) (2026-11-17) Cosmos DB for NoSQL의 문서는 스키마가 없는 데이터 모델을 씁니다.
  > “Each document in your database can contain not only traditional schema-free data”

</details>

<a id="db-02"></a>
## DB-02 · 기존 MongoDB 호환 앱 유지

**MongoDB 호환 앱을 그대로 두고 벡터 검색만 추가해야 합니다.**

결정 단계: [1단계 범위 확인 E1](../decision-tree.md#e1)

| 서비스 | 판정 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|---|
| AI Search | ❌ 미지원<sup>†</sup> | 문서 | API가 다릅니다. | — |
| PG Flexible | ❌ 미지원<sup>†</sup> | 문서 | API가 다릅니다. | — |
| HorizonDB | ❌ 미지원<sup>†</sup> | 문서 | API가 다릅니다. | — |

<details><summary>근거 원문</summary>

- **AI Search** · 설계 해석 · MongoDB 호환 API가 아닙니다.
- **AI Search** · 공식 문서 · [N-IN-03](../sources.md#src-n-in-03) (2026-11-09) AI Search는 자체 REST API와 SDK로 접근합니다.
  > “You can access Foundry IQ through the Azure portal, REST APIs, and Azure SDKs for .NET, Java, JavaScript, and Python.”
- **AI Search** · 공식 문서 · [D1](../sources.md#src-d1) (2026-12-03) MongoDB 호환 API를 쓰는 앱은 Azure DocumentDB로 대응합니다. AI Search가 이 API를 제공하지 않는다는 점과 대비되는 근거입니다.
  > “You can also use this service to conveniently scale MongoDB applications that are already in production.”
- **PG Flexible** · 설계 해석 · MongoDB 호환 API가 아닙니다.
- **PG Flexible** · 공식 문서 · [N-IN-05](../sources.md#src-n-in-05) (2026-12-18) PostgreSQL은 SQL 언어를 쓰는 객체관계형 DBMS입니다.
  > “PostgreSQL is an object-relational database management system (ORDBMS)”
  > “It supports a large part of the SQL standard and offers many modern features:”
- **PG Flexible** · 공식 문서 · [D1](../sources.md#src-d1) (2026-12-03) MongoDB 호환 앱은 Azure DocumentDB가 제공하는 MongoDB 호환 서비스로 대응합니다.
  > “You can also use this service to conveniently scale MongoDB applications that are already in production.”
- **HorizonDB** · 설계 해석 · MongoDB 호환 API가 아닙니다.
- **HorizonDB** · 공식 문서 · [H1](../sources.md#src-h1) (2026-11-30) HorizonDB는 PostgreSQL 기반 서비스입니다.
  > “Azure HorizonDB is a cloud-native, fully managed, AI-ready database service built on PostgreSQL.”
- **HorizonDB** · 공식 문서 · [D1](../sources.md#src-d1) (2026-12-03) MongoDB 호환 앱은 Azure DocumentDB로 대응합니다.
  > “You can also use this service to conveniently scale MongoDB applications that are already in production.”

</details>

<a id="db-03"></a>
## DB-03 · 기존 SQL Server(T-SQL) 앱 유지

**SQL Server 기반 앱을 유지하면서 벡터 검색을 추가해야 합니다.**

결정 단계: [1단계 범위 확인 E1](../decision-tree.md#e1)

| 서비스 | 판정 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|---|
| AI Search | ❌ 미지원<sup>†</sup> | 문서 | API가 다릅니다. | — |
| PG Flexible | ❌ 미지원<sup>†</sup> | 문서 | SQL 방언이 다릅니다. | — |
| HorizonDB | ❌ 미지원<sup>†</sup> | 문서 | SQL 방언이 다릅니다. | — |

<details><summary>근거 원문</summary>

- **AI Search** · 설계 해석 · T-SQL 엔진이 아닙니다.
- **AI Search** · 공식 문서 · [N-IN-03](../sources.md#src-n-in-03) (2026-11-09) AI Search는 Portal, REST API, SDK로 접근한다고 설명됩니다.
  > “You can access Foundry IQ through the Azure portal, REST APIs, and Azure SDKs for .NET, Java, JavaScript, and Python.”
- **AI Search** · 공식 문서 · [N-IN-08](../sources.md#src-n-in-08) (2026-01-26) T-SQL은 SQL Server 데이터베이스와 통신할 때 쓰는 명령 언어입니다.
  > “All tools and applications that communicate with a SQL Server database do so by sending T-SQL commands.”
- **PG Flexible** · 설계 해석 · T-SQL 엔진이 아닙니다.
- **PG Flexible** · 공식 문서 · [N-IN-08](../sources.md#src-n-in-08) (2026-01-26) T-SQL은 Microsoft SQL 제품이 쓰는 언어입니다.
  > “T-SQL is central to using Microsoft SQL products and services.”
- **PG Flexible** · 공식 문서 · [N-IN-05](../sources.md#src-n-in-05) (2026-12-18) PostgreSQL은 자체 SQL 구현을 쓰며, T-SQL 명령을 받는 SQL Server와 다른 제품입니다.
  > “PostgreSQL is an object-relational database management system (ORDBMS)”
- **HorizonDB** · 설계 해석 · T-SQL 엔진이 아닙니다.
- **HorizonDB** · 공식 문서 · [N-IN-08](../sources.md#src-n-in-08) (2026-01-26) T-SQL은 Microsoft SQL 제품의 언어입니다.
  > “T-SQL is central to using Microsoft SQL products and services.”
- **HorizonDB** · 공식 문서 · [H1](../sources.md#src-h1) (2026-11-30) HorizonDB는 PostgreSQL 기반 서비스이므로 T-SQL이 아닌 PostgreSQL SQL을 씁니다.
  > “Azure HorizonDB is a cloud-native, fully managed, AI-ready database service built on PostgreSQL.”

</details>

<a id="db-04"></a>
## DB-04 · 기존 PostgreSQL + pgvector SQL 유지

**PostgreSQL과 pgvector의 SQL, 거리 연산자를 그대로 유지해야 합니다.**

결정 단계: [2단계 필수 기능 G1](../decision-tree.md#g1)

> 거리 연산자와 연산자 클래스를 짝지어 실행 계획을 확인합니다. cosine은 '<=>'와 vector_cosine_ops, L2는 '<->'와 vector_l2_ops, 음의 내적은 '<#>'와 vector_ip_ops를 짝지어 씁니다.

| 서비스 | 판정 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|---|
| AI Search | ❌ 미지원<sup>†</sup> | 문서 | SQL 인터페이스가 아닙니다. | — |
| PG Flexible | ✅ 지원 | [문서+실측](../results.md#r-setup) | PostgreSQL 버전과 확장 버전을 맞춘 대상에서 SQL을 재생하고, 인덱스는 대상에서 다시 만듭니다. | 확장 허용 목록과 버전을 대조합니다. vector 확장은 0.8.7입니다. |
| HorizonDB | ✅ 지원 | [문서+실측](../results.md#r-setup) | 실제 확장 버전과 실행 계획을 확인한 뒤 SQL을 재생합니다. | — |

<details><summary>근거 원문</summary>

- **AI Search** · 설계 해석 · PostgreSQL SQL을 받지 않는 검색 서비스입니다.
- **AI Search** · 공식 문서 · [A11](../sources.md#src-a11) (2026-12-17) 벡터 쿼리 구성 수단으로 Portal, REST API, SDK를 명시합니다.
  > “You can use the Azure portal, REST APIs, or the Azure SDKs to formulate a vector query.”
- **AI Search** · 공식 문서 · [N-IN-06](../sources.md#src-n-in-06) (2026-11-09) AI Search 필터 식은 OData 구문으로 작성해 filter 파라미터로 넘깁니다. SQL이 아닙니다.
  > “Filter expressions are constructed using OData syntax and passed in a filter parameter in all filterable fields in your index.”
- **PG Flexible** · 공식 문서 · [P1](../sources.md#src-p1) (2026-11-20) 공식 확장 목록의 vector 버전은 0.8.7입니다.
  > “vector is a vector data type and ivfflat and hnsw access methods. 0.8.7”
- **PG Flexible** · 공식 문서 · [P9](../sources.md#src-p9) (2026-12-17) pgvector의 거리 연산자와 연산자 클래스입니다.
  > “- `<->` - L2 distance”
  > “CREATE INDEX ON items USING hnsw (embedding vector_l2_ops);”
- **PG Flexible** · Azure 측정으로 확인 · 업스트림 PostgreSQL과 pgvector의 같은 SQL 검사가 같은 결과 ([확인 결과](../results.md#r-setup))
- **HorizonDB** · 공식 문서 · [H7](../sources.md#src-h7) (2026-11-17) 확장 버전 표에 pgvector가 있습니다.
  > “vector is a vector data type and ivfflat and hnsw access methods.”
- **HorizonDB** · Azure 측정으로 확인 · 업스트림 PostgreSQL과 pgvector의 같은 SQL 검사가 같은 결과 ([확인 결과](../results.md#r-setup))

</details>


---

← [운영·DR](11-operations-dr.md) · **다음 단계** → [도입 전 확인할 항목](../before-adoption.md)

문서 근거 기준일 2026-12-17 · Azure 측정 2026-12-18~2026-12-20 · [읽는 법](../reading.md) · [근거 출처](../sources.md)
