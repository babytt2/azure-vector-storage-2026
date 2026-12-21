<!-- 이 파일은 scripts/build.py 가 data/ 에서 생성합니다. 직접 수정하지 말고 data/ 를 고친 뒤 다시 생성하십시오. -->

# 비교 범위와 별도 역할

신규 비정형 문서 RAG의 비교, 결정 트리, PoC는 아래 **비교 대상** 3개 서비스로 한정합니다. 나머지 Azure 서비스는 역할만 구분합니다. 이는 범위 결정이며 해당 서비스의 품질이나 적합성에 대한 판단이 아닙니다.

| 구분 | 서비스 | 이 가이드에서의 역할 |
|---|---|---|
| 비교 대상 | <a id="ai-search"></a>Azure AI Search (Foundry IQ) | 신규 비정형 문서 RAG의 비교·결정 트리·PoC 대상입니다. |
| 비교 대상 | <a id="postgresql-flexible"></a>Azure Database for PostgreSQL Flexible Server | 신규 비정형 문서 RAG의 비교·결정 트리·PoC 대상입니다. |
| 비교 대상 | <a id="horizondb"></a>Azure HorizonDB | 신규 비정형 문서 RAG의 비교·결정 트리·PoC 대상입니다. |
| 별도 역할 | <a id="cosmos-db-nosql"></a>Azure Cosmos DB for NoSQL | 대화 이력·상태 저장 역할로만 구분합니다. 신규 비정형 문서 RAG의 벡터 저장소 비교·결정 트리·PoC 대상이 아닙니다. |
| 기존 DB 활용 예외 | <a id="azure-sql-database"></a>Azure SQL Database | 이미 쓰는 SQL Server(T-SQL) 기반 DB를 유지해야 할 때의 예외 경로입니다. 해당 DB의 벡터 기능을 먼저 확인하며, 이 가이드는 비교·PoC를 제공하지 않습니다. |
| 기존 DB 활용 예외 | <a id="documentdb"></a>Azure DocumentDB (구 Cosmos DB for MongoDB vCore) | 이미 쓰는 MongoDB 호환 DB를 유지해야 할 때의 예외 경로입니다. 해당 DB의 벡터 기능을 먼저 확인하며, 이 가이드는 비교·PoC를 제공하지 않습니다. |
| 별도 역할 | <a id="azure-managed-redis"></a>Azure Managed Redis | 캐시 역할로만 구분합니다. 이 가이드는 캐시 설계와 별도 캐시 가이드를 다루지 않습니다. |

## 기존 DB를 유지해야 할 때

이미 쓰는 SQL Server나 MongoDB 호환 DB의 API를 유지해야 하면 [1단계 범위 확인](decision-tree.md#entry)의 E1에서 기존 DB 활용 예외로 나뉩니다([DB-03 기존 SQL Server(T-SQL) 앱 유지](categories/12-existing-db-path.md#db-03), [DB-02 기존 MongoDB 호환 앱 유지](categories/12-existing-db-path.md#db-02)). 기존 Cosmos DB for NoSQL 유지([DB-01 기존 Cosmos DB for NoSQL 문서·파티션 키 유지](categories/12-existing-db-path.md#db-01))는 E2에서 별도 경로로 나뉩니다. 기존 PostgreSQL + pgvector SQL 유지([DB-04 기존 PostgreSQL + pgvector SQL 유지](categories/12-existing-db-path.md#db-04))는 비교 대상 안에서 충족되므로 2단계 G1에서 판단합니다.

---

**흐름으로 돌아가기** → [결정 트리](decision-tree.md) · [읽는 법](reading.md)

문서 근거 기준일 2026-12-17 · Azure 측정 2026-12-18~2026-12-20 · [읽는 법](reading.md) · [근거 출처](sources.md)
