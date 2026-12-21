<!-- 이 파일은 scripts/build.py 가 data/ 에서 생성합니다. 직접 수정하지 말고 data/ 를 고친 뒤 다시 생성하십시오. -->

# 키워드·하이브리드·재정렬 — 요건 상세

> DB 안에서 BM25와 벡터 검색을 결합하는 방법, 점수 결합 방식, 관리형 재정렬, 구절·퍼지 검색을 다룹니다.

요건 5개를 질문, 서비스별 판정과 확인 방법, 적용 방법과 제약, 근거 원문 순서로 정리했습니다. 기호와 확인 방법은 [읽는 법](../reading.md)에 있습니다.

| ID | 요건 | 결정 단계 | AI Search | PG Flexible | HorizonDB |
|---|---|---|---|---|---|
| [HYB-01](#hyb-01) | 같은 저장소 안에서 BM25로 키워드 순위를 매기는 하이브리드 검색 | G7 | ✅ · [문서+실측](../results.md#r-rerank) | ❌ · [실측](../results.md#r-setup) | ✅ · [문서+실측](../results.md#r-rerank) |
| [HYB-02](#hyb-02) | 기존 점수 정규화·가중합·최소 점수 컷오프 방식 유지 | G1 | 🔧 · 문서 | 🔧<sup>†</sup> · 문서 | 🔧 · 문서 |
| [HYB-03](#hyb-03) | 관리형 재정렬(reranker)로 상위 결과 순위 개선 | G7 | ✅ · [문서+실측](../results.md#r-rerank) | ✅<sup>P</sup> · 문서 | ✅ · 문서 |
| [HYB-04](#hyb-04) | 구절(phrase)·퍼지(오타) 검색 | G7 | ◐ · 문서 | ✅ · [문서+실측](../results.md#r-phrase) | ✅ · [실측](../results.md#r-phrase) |
| [HYB-05](#hyb-05) | 같은 저장소 안에서 키워드와 벡터 하이브리드 검색 | G7 | ✅ · [문서+실측](../results.md#r-rerank) | ✅ · [문서+실측](../results.md#r-rerank) | ✅ · [문서+실측](../results.md#r-rerank) |

![하이브리드 검색에서 두 순위를 합치는 방식](../figures/hybrid.svg)

*그림. 하이브리드 검색에서 두 순위를 합치는 방식* — 질의는 키워드 경로와 벡터 경로로 나뉘고, 두 순위 목록을 RRF로 합친 뒤 필요하면 재정렬합니다. HYB-05는 두 경로를 한 저장소에서 합칠 수 있는지를, HYB-01은 키워드 순위를 BM25로 매기는지를 봅니다. 근거: 공식 문서, Azure 실측, 이 가이드의 측정 설정. 관련 요건: [HYB-05](05-hybrid-ranking.md#hyb-05), [HYB-01](05-hybrid-ranking.md#hyb-01), [HYB-03](05-hybrid-ranking.md#hyb-03), [KO-01](01-korean-search.md#ko-01).

<a id="hyb-01"></a>
## HYB-01 · 같은 저장소 안에서 BM25로 키워드 순위를 매기는 하이브리드 검색

**키워드 순위를 BM25로 매겨야 하나요? 그렇다면 BM25 키워드 검색과 벡터 검색을 한 저장소에서 결합할 수 있나요?**

결정 단계: [2단계 필수 기능 G7](../decision-tree.md#g7)

> BM25는 흔한 단어의 가중치를 낮추고(IDF), 같은 단어가 반복돼도 점수가 끝없이 오르지 않게 하며(단어 빈도 포화), 문서 길이를 보정하는 키워드 순위 방식입니다. 기존 검색 엔진과 같은 순위 방식이 조건일 때 고릅니다. BM25가 아니어도 되는 하이브리드는 [HYB-05](05-hybrid-ranking.md#hyb-05)에 있습니다. 근거: [H5](../sources.md#src-h5)

| 서비스 | 판정 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|---|
| AI Search | ✅ 지원 | [문서+실측](../results.md#r-rerank) | BM25 결과와 벡터 결과의 순위를 RRF로 합칩니다. | RRF는 점수가 아니라 순위를 합치는 방식입니다. |
| PG Flexible | ❌ 미지원 | [실측](../results.md#r-setup) | 키워드와 벡터 하이브리드는 [HYB-05](05-hybrid-ranking.md#hyb-05) 방식으로 되지만, 키워드 순위를 BM25로 매기는 확장(pg_textsearch)은 만들 수 없습니다. 이 확장은 공식 확장 목록에 없고, 실제 서버(PG17, PG18)의 `azure.extensions` 허용 값 78개에도 없었습니다. Microsoft 문서에 Flexible Server의 BM25 지원 여부를 직접 밝힌 문장은 없고, Ignite 2026 발표의 주요 확장 목록에도 없었습니다. | ts_rank와 pg_trgm 유사도는 BM25가 아니므로 이 요건의 대안으로 보지 않습니다. 키워드 순위가 BM25가 아니어도 되면 [HYB-05](05-hybrid-ranking.md#hyb-05)를 봅니다. |
| HorizonDB | ✅ 지원 | [문서+실측](../results.md#r-rerank) | pg_textsearch의 BM25 순위와 벡터 순위를 SQL에서 RRF로 합칩니다. 이 방식은 실측으로 동작을 확인했습니다. 함수 하나로 하이브리드 검색을 실행하는 `ai.search`는 문서로만 확인했고 시험하지 않았습니다. | 키워드 검색용 한국어 분석 설정이 없어 한국어 키워드 쪽에는 [KO-01](01-korean-search.md#ko-01)의 제약이 적용됩니다.<br>ai.search가 의존하는 모델의 이름과 추가 비용도 확인이 필요합니다.<br>영문 확장 버전 표에는 pg_textsearch 1.5.1로, 번역본에는 1.3.1로 적혀 있습니다. |

<details><summary>근거 원문</summary>

- **AI Search** · 공식 문서 · [A3](../sources.md#src-a3) (2026-11-17) BM25 결과와 벡터 결과를 RRF로 결합합니다.
  > “Reciprocal Rank Fusion (RRF) is an algorithm that evaluates search scores from multiple previously ranked results to produce a single, unified result set.”
  > “RRF is used when two or more queries execute in parallel, such as hybrid queries and multiple vector queries.”
- **AI Search** · 공급자 발표 · [CS-BILH](../sources.md#src-cs-bilh) (2025-02) AI Search의 벡터 검색과 하이브리드 검색, Document Intelligence를 함께 쓴 고객 사례입니다. 정확도 수치는 측정 방법이 공개되지 않아 인용하지 않습니다.
  > “Using Azure OpenAI Service, Azure AI Search, and Azure AI Document Intelligence, BILH’s Innovation Lab team built an app so staff could request immediate document guidance in natural language.”
  > “Azure AI Search helped us provide both vector and hybrid search, which significantly improved the usability of the service and provided the right context for searches.”
- **AI Search** · Azure 측정으로 확인 · 같은 인덱스에서 키워드와 벡터 하이브리드 검색 실행 ([확인 결과](../results.md#r-rerank))
- **PG Flexible** · 공식 문서 · [P1](../sources.md#src-p1) (2026-11-20) 공식 확장 목록의 범위를 밝힌 문구입니다. 목록에서 pg_textsearch라는 이름은 찾을 수 없었습니다. 없다는 사실은 인용으로 증명할 수 없습니다.
  > “The following extensions and modules are available for the Azure Database for the PostgreSQL service.”
- **PG Flexible** · 공식 문서 · [PG-TSCTL](../sources.md#src-pg-tsctl) (2026-12-19) PostgreSQL 17의 텍스트 검색 제어 문서입니다. 파서와 사전 구성, ts_rank, 구절 질의를 다룹니다.
  > “ts_rank([ weights float4[], ] vector tsvector, query tsquery [, normalization integer ]) returns float4”
  > “Ranks vectors based on the frequency of their matching lexemes.”
- **PG Flexible** · 공식 문서 · [P-IGN26](../sources.md#src-p-ign26) (2026-11-17) Ignite 2026 발표의 주요 확장 목록입니다. BM25나 pg_textsearch는 이 발표에 나오지 않습니다. 없다는 사실은 인용으로 증명할 수 없습니다.
  > “Key extensions, including pgvector, azure_ai, DiskANN, PostGIS, and pg_duckdb, are available alongside PostgreSQL 19.”
- **PG Flexible** · Azure 측정 · 실제 서버에서 pg_textsearch는 사용 가능 확장 목록에 보였지만 azure.extensions 허용 값에 없어 생성이 거부됐습니다. ([확인 결과](../results.md#r-setup))
- **HorizonDB** · 공식 문서 · [H5](../sources.md#src-h5) (2026-11-17) pg_textsearch로 BM25 순위의 전문 검색을 제공합니다.
  > “The pg_textsearch extension adds BM25-ranked full-text search to Azure HorizonDB.”
- **HorizonDB** · 공식 문서 · [H11](../sources.md#src-h11) (2026-11-17) ai.search 함수 하나로 벡터 검색, 전문 검색, 하이브리드 검색을 실행합니다.
  > “The ai.search() function in the azure_ai extension provides one SQL interface for vector, full-text, and hybrid search over a PostgreSQL table.”
- **HorizonDB** · 공식 문서 · [H7](../sources.md#src-h7) (2026-11-17) 영문 확장 버전 표에는 pg_textsearch 1.5.1로 나와 있습니다.
  > “pg_textsearch adds BM25-ranked full-text search to PostgreSQL.”
  > “17 | 1.5.1 * | 18 (Preview) | 1.5.1 *”
- **HorizonDB** · Azure 측정으로 확인 · pg_textsearch BM25와 벡터 순위를 SQL RRF로 결합 ([확인 결과](../results.md#r-rerank))

</details>

<a id="hyb-02"></a>
## HYB-02 · 기존 점수 정규화·가중합·최소 점수 컷오프 방식 유지

**지금은 키워드 점수와 벡터 점수를 정규화해 가중합한 뒤 최소 점수 아래를 잘라 냅니다. 이 결합식을 그대로 유지할 수 있나요?**

결정 단계: [2단계 필수 기능 G1](../decision-tree.md#g1)

> 기존 점수 임계값을 옮겼을 때 정답이 빠지거나, 임계값을 다시 조정해도 관련성과 지연 기준에 못 미치면 대체를 보류합니다. 제품 사이에서 원시 점수를 직접 비교하지 않습니다.

| 서비스 | 판정 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|---|
| AI Search | 🔧 대체 구성 | 문서 | RRF 순위를 기준으로 관련성 기준과 컷오프를 새로 정하고, 같은 정답 집합으로 다시 측정합니다. | RRF는 순위를 합치는 방식이므로 기존의 점수 가중합이나 컷오프와 같지 않습니다. |
| PG Flexible | 🔧 대체 구성<sup>†</sup> | 문서 | 결합식을 앱이나 SQL에서 직접 구현합니다. | — |
| HorizonDB | 🔧 대체 구성 | 문서 | BM25 순위와 벡터 순위를 SQL로 직접 결합합니다. | — |

<details><summary>근거 원문</summary>

- **AI Search** · 공식 문서 · [A3](../sources.md#src-a3) (2026-11-17) 하이브리드 결과는 RRF로 순위를 합칩니다.
  > “RRF is used when two or more queries execute in parallel, such as hybrid queries and multiple vector queries.”
  > “RRF works by taking the search results from multiple methods, assigning a reciprocal rank score to each document in the results, and then combining the scores to create a new ranking.”
- **PG Flexible** · 설계 해석 · 결합 순위를 DB 안에서 SQL로 직접 계산하는 구현입니다.
- **PG Flexible** · 공식 문서 · [P9](../sources.md#src-p9) (2026-12-17) pgvector 문서는 하이브리드 검색에 PostgreSQL 전문 검색을 함께 쓰라고 안내하고, 결과를 합치는 예로 Reciprocal Rank Fusion과 cross-encoder를 듭니다.
  > “Use together with Postgres”
  > “Reciprocal Rank Fusion”
  > “to combine results.”
- **HorizonDB** · 공식 문서 · [H11](../sources.md#src-h11) (2026-11-17) 전문 검색과 벡터 검색, RRF를 SQL 한 문장으로 결합하는 예시가 있습니다.
  > “Use explicit SQL when you need control over candidate limits, retrieval predicates, or fusion logic. The following query combines BM25, vector search, and RRF in a single statement:”

</details>

<a id="hyb-03"></a>
## HYB-03 · 관리형 재정렬(reranker)로 상위 결과 순위 개선

**하이브리드 검색의 상위 후보를 모델로 다시 정렬하고 싶습니다. 관리형 기능으로 제공되나요?**

결정 단계: [2단계 필수 기능 G7](../decision-tree.md#g7)

> 재정렬은 후보 안에 정답이 있을 때만 효과가 있고, 후보 밖의 정답을 찾아 주지는 않습니다. 처리 리전에 제한이 있으면 '재정렬(reranker)을 Korea Central에서 처리' 요건을 함께 봅니다.

| 서비스 | 판정 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|---|
| AI Search | ✅ 지원 | [문서+실측](../results.md#r-rerank) | semantic ranker(의미 기반 재정렬)를 하이브리드 결과의 상위 후보에 적용합니다. 후보는 최대 50개입니다. | 요약 모델은 문서당 2,000토큰까지 입력받고, 랭커로 넘어가는 요약 문자열은 최대 2,048토큰입니다.<br>한국어의 긴 표나 조문이 이 한도에서 잘릴 때의 영향은 공개되지 않았습니다.<br>한국어만 따로 잰 벤치마크는 공개되지 않았습니다.<br>Confidential Compute를 켜면 사용할 수 없습니다. '기밀 컴퓨팅(Confidential Compute) 필수' 요건을 함께 봅니다. |
| PG Flexible | ✅ 지원<sup>P</sup> | 문서 | azure_ai.rank 함수를 사용하며, 기본 모델은 cohere-rerank-v3.5입니다. | azure_ai의 AI 함수는 Preview입니다.<br>모델이 처리되는 리전은 '재정렬(reranker)을 Korea Central에서 처리' 요건에서 다룹니다. |
| HorizonDB | ✅ 지원 | 문서 | AI Model Management가 기본으로 제공하는 리랭커(Cohere-rerank-v4.0-fast)나 다른 모델로 바꾼 리랭커를 사용합니다. | Cohere-rerank-v4.0-fast는 Korea Central에서 GlobalStandard 배포로만 제공됩니다.<br>AI Model Management를 public preview로 보도한 제3자 기사가 있으므로, 정식 출시(GA) 범위는 확인이 필요합니다. |

<details><summary>근거 원문</summary>

- **AI Search** · 공식 문서 · [A4](../sources.md#src-a4) (2026-11-17) semantic ranker는 다국어 모델을 쓰고, 상위 50개 후보에만 적용되며, 입력 토큰 한도가 있습니다.
  > “This secondary ranking uses multilingual, deep learning models adapted from Microsoft Bing to promote the most semantically relevant results.”
  > “Even if results include more than 50 results, only the top 50 results progress to semantic ranking.”
  > “For each document in the search result, the summarization model accepts up to 2,000 tokens, where a token is approximately 10 characters.”
- **AI Search** · 공개 측정 · [B-RANK](../sources.md#src-b-rank) (2024-11-19) Microsoft가 text-embedding-3-large와 1,024토큰 청크로 평가한 결과, MIRACL 다국어 평균 nDCG@10이 70.5에서 79.3으로 올랐습니다. 한국어만 따로 잰 값은 아닙니다.
  > “Table 1: Summary Metrics across benchmarks. Beir and Miracl use NDCG@10, Internal use NDCG@3.”
  > “The reported metric is the average across ar, bn, de, en, es, fa, fi, fr, hi, id, ja, ko, ru, sw, te, th, yo, zh languages.”
  > “For ANN vector retrieval, each document was indexed using text-embedding-ada-002 or text-embedding-3-large (chunks were 1024 tokens, which was sufficient for 99.3% of documents).”
  > “Hybrid | 53.0 | 70.5 | 48.5 | 58.2”
  > “Hybrid + SR (new) | 56.3 | 79.3 | 69.4”
- **AI Search** · Azure 측정으로 확인 · semantic ranker 적용 뒤 질의 6개 모두 정답 1위 ([확인 결과](../results.md#r-rerank))
- **PG Flexible** · 공식 문서 · [P7](../sources.md#src-p7) (2026-12-16) azure_ai.rank의 기본 모델은 cohere-rerank-v3.5이고, AI 함수는 Preview입니다.
  > “AI functions in the azure_ai extension (Preview)”
  > “azure_ai.rank(): Reranks a list of documents based on relevance to a given query.”
  > “It defaults to the cross encoder Cohere-rerank-v3.5.”
- **HorizonDB** · 공식 문서 · [H6](../sources.md#src-h6) (2026-11-18) AI Model Management의 기본 리랭커는 Cohere-rerank-v4.0-fast입니다.
  > “AI Model Management provisions three default AI models, one for each core AI task:”
  > “default-reranker | Cohere-rerank-v4.0-fast | Reranking”
- **HorizonDB** · 공식 문서 · [M1](../sources.md#src-m1) (2026-10-19) Cohere-rerank-v4.0-fast는 Korea Central에서 GlobalStandard로만 제공됩니다.
  > “Model | Version | australiaeast | japaneast | japanwest | koreacentral | southeastasia | southindia”
  > “Cohere-rerank-v4.0-fast | 1 | ✅ | ✅ | ✅ | ✅ | | ✅”
  > “Availability for other Foundry Models sold by Azure”
- **HorizonDB** · 공급자 발표 · [PRESS-INFOQ](../sources.md#src-press-infoq) (2026-12-04) 제3자 매체인 InfoQ는 AI Model Management를 public preview로 보도했습니다.
  > “Not all of it is generally available: AI Model Management and knowledge graphs are in public preview”

</details>

<a id="hyb-04"></a>
## HYB-04 · 구절(phrase)·퍼지(오타) 검색

**정확한 구절 일치 검색과 오타를 허용하는 검색을 모두 쓸 수 있나요?**

결정 단계: [2단계 필수 기능 G7](../decision-tree.md#g7)

| 서비스 | 판정 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|---|
| AI Search | ◐ 부분 지원 | 문서 | 구절(phrase) 검색은 단순 쿼리 구문과 전체 Lucene 구문에서 모두 지원됩니다. 퍼지 검색(~)은 전체 Lucene 구문에서만 지원되고, 단어 하나씩에만 적용됩니다. 따옴표 구절 검색과 퍼지 검색을 한 쿼리에서 함께 쓰는 방법은 문서에서 찾을 수 없습니다. | 단순 쿼리 구문에는 퍼지 검색이 없으므로 전체 Lucene 구문을 써야 합니다.<br>퍼지 검색은 따옴표로 묶은 구절에는 적용되지 않고 단어 단위로만 적용됩니다.<br>와일드카드 쿼리와 퍼지 쿼리의 검색어는 분석기를 거치지 않으므로 일반 전문 검색과 처리 방식이 다릅니다. |
| PG Flexible | ✅ 지원 | [문서+실측](../results.md#r-phrase) | 구절 일치는 PostgreSQL 텍스트 검색의 phraseto_tsquery나 websearch_to_tsquery의 따옴표 구절로 처리합니다. 오타 허용은 pg_trgm 유사도 연산자로 처리합니다. 두 기능 모두 Flexible Server에서 쓸 수 있습니다. | 구절 검색은 단어 순서를 확인하는 <-> 연산자로 구현됩니다.<br>pg_trgm으로 오타를 얼마나 허용할지는 유사도 임계값으로 정하며, 기본값은 0.3입니다.<br>pg_trgm은 Flexible Server 확장 목록에 있어 쓸 수 있습니다. |
| HorizonDB | ✅ 지원 | [실측](../results.md#r-phrase) | PostgreSQL 기본 전문 검색의 구절 질의(`phraseto_tsquery`, `websearch_to_tsquery`)는 어순을 지켜 동작했고, 오타는 pg_trgm 유사도로 찾았습니다. pg_textsearch BM25 자체는 구절과 오타를 처리하지 않았으므로, 이 기능은 기본 전문 검색과 pg_trgm으로 구성합니다. | 개요 문서는 pg_textsearch가 퍼지 검색과 구절 근접 검색을 제공한다고 쓰고, 전문 검색 문서는 둘 다 지원하지 않는다고 씁니다. 실제 서버는 전문 검색 문서와 같게 동작했습니다.<br>BM25 순위와 구절 조건을 함께 쓰려면 SQL로 결합합니다.<br>품번처럼 한 글자 차이가 다른 대상을 뜻하는 값은 오타 허용이 아니라 정확 일치로 찾습니다. |

<details><summary>근거 원문</summary>

- **AI Search** · 공식 문서 · [N-AS-02](../sources.md#src-n-as-02) (2026-11-09) 단순 쿼리 구문은 따옴표로 묶은 정확한 구절 검색을 지원합니다.
  > “A phrase search is an exact phrase enclosed in quotation marks”
- **AI Search** · 공식 문서 · [N-AS-02](../sources.md#src-n-as-02) (2026-11-09) 단순 쿼리 구문에는 퍼지 검색이 없으며, 필요하면 전체 Lucene 구문을 쓰라고 안내합니다.
  > “its implementation in Foundry IQ excludes fuzzy search. If you need fuzzy search, consider the alternative full Lucene query syntax instead.”
- **AI Search** · 공식 문서 · [N-AS-01](../sources.md#src-n-as-01) (2026-11-09) 전체 Lucene 구문에서 단어 끝에 ~ 기호를 붙여 퍼지 검색을 수행합니다.
  > “To do a fuzzy search, use the tilde ~ symbol at the end of a single word”
- **AI Search** · 공식 문서 · [N-AS-01](../sources.md#src-n-as-01) (2026-11-09) 퍼지 검색은 따옴표로 묶은 구절에 적용할 수 없습니다. 구절 안의 단어마다 ~를 붙이는 방식만 쓸 수 있습니다.
  > “Fuzzy search can only be applied to terms, not quotation-enclosed phrases”
  > “but you can append the tilde to each term individually in a multi-part name or phrase”
- **AI Search** · 공식 문서 · [N-AS-01](../sources.md#src-n-as-01) (2026-11-09) 와일드카드나 퍼지 쿼리의 검색어는 분석기를 거치지 않으므로, 분석기 설정에 따라 결과가 달라질 수 있습니다.
  > “terms in queries using wildcards or fuzzy search aren't analyzed at all”
- **AI Search** · 공식 문서 · [N-AS-01](../sources.md#src-n-as-01) (2026-11-09) 단어가 정해진 순서로 붙어 있어야 할 때는 따옴표로 구절을 묶습니다.
  > “Use quotation marks when the words must be next to each other and in a specific order.”
- **PG Flexible** · 공식 문서 · [PG-TSCTL](../sources.md#src-pg-tsctl) (2026-12-19) PostgreSQL 17의 텍스트 검색 제어 문서입니다. 파서와 사전 구성, ts_rank, 구절 질의를 다룹니다.
  > “phraseto_tsquery behaves much like plainto_tsquery, except that it inserts the <-> (FOLLOWED BY) operator between surviving words instead of the & (AND) operator.”
  > “This function is useful when searching for exact lexeme sequences, since the FOLLOWED BY operators check lexeme order not just the presence of all the lexemes.”
  > “text inside quote marks will be converted to terms separated by <-> operators, as if processed by phraseto_tsquery.”
- **PG Flexible** · 공식 문서 · [N-PG-08](../sources.md#src-n-pg-08) (2026-12-18) pg_trgm은 트라이그램 유사도로 철자가 비슷한 단어를 찾는 연산자와 인덱스를 제공합니다. 유사도 임계값은 설정으로 조정합니다.
  > “The pg_trgm module provides functions and operators for determining the similarity of alphanumeric text based on trigram matching, as well as index operator classes that support fast searching for similar strings.”
  > “This sets the minimum similarity between two words for them to be considered similar enough to be misspellings of each other, for example.”
  > “The threshold must be between 0 and 1 (default is 0.3).”
- **PG Flexible** · 공식 문서 · [P1](../sources.md#src-p1) (2026-11-20) Flexible Server 확장 목록에 pg_trgm이 있습니다.
  > “pg_trgm provides text similarity measurement and index searching based on trigrams.”
- **PG Flexible** · Azure 측정으로 확인 · 구절 질의가 어순을 지켜 동작하고, 한 글자 오타는 pg_trgm으로 검색 ([확인 결과](../results.md#r-phrase))
- **HorizonDB** · 공식 문서 · [H4](../sources.md#src-h4) (2026-11-17) 개요 문서는 pg_textsearch가 퍼지 검색과 구절 근접 검색을 제공한다고 씁니다.
  > “Azure HorizonDB offers full-text search through pg_textsearch, which provides BM25 ranking, fuzzy matching, phrase proximity search, and CJK language analyzer support.”
- **HorizonDB** · 공식 문서 · [H5](../sources.md#src-h5) (2026-11-17) Full-text 문서는 구절 질의를 기본 지원하지 않는다고 명시합니다.
  > “No native phrase queries. BM25 indexes store term statistics, not term positions.”
- **HorizonDB** · 공식 문서 · [H5](../sources.md#src-h5) (2026-11-17) Full-text 문서는 내장 퍼지 연산자가 없으며 pg_trgm을 쓰라고 안내합니다.
  > “No built-in fuzzy or typo operator. Use PostgreSQL features such as pg_trgm when you need typo-tolerant matching.”
- **HorizonDB** · 공식 문서 · [H5](../sources.md#src-h5) (2026-11-17) Full-text 문서는 구절 질의와 내장 퍼지 연산자를 지원하지 않는다고 명시하고, 오타 허용에는 pg_trgm을 쓰라고 안내합니다.
  > “No native phrase queries. BM25 indexes store term statistics, not term positions.”
  > “No built-in fuzzy or typo operator. Use PostgreSQL features such as pg_trgm when you need typo-tolerant matching.”
- **HorizonDB** · 공식 문서 · [H7](../sources.md#src-h7) (2026-11-17) 확장 목록에 pg_trgm이 있어 오타 허용 수단이 될 수 있습니다. 이 근거만으로 판정을 올리지는 않았습니다.
  > “The pg_trgm extension provides text similarity measurement and index searching based on trigrams.”
- **HorizonDB** · Azure 측정 · 구절 질의는 어순을 지켜 찾고 뒤집으면 0건이었으며, 한 글자 오타는 pg_trgm으로 정답을 찾았습니다. pg_textsearch는 따옴표 구절과 뒤집은 질의가 같은 결과였고 오타와 물결표 질의는 0건이었습니다. ([확인 결과](../results.md#r-phrase))

</details>

<a id="hyb-05"></a>
## HYB-05 · 같은 저장소 안에서 키워드와 벡터 하이브리드 검색

**키워드 검색과 벡터 검색을 한 저장소에서 결합할 수 있나요? 키워드 순위는 BM25가 아니어도 됩니다.**

결정 단계: [2단계 필수 기능 G7](../decision-tree.md#g7)

> 키워드 순위 방식은 묻지 않습니다. 키워드 순위가 BM25여야 하면 [HYB-01](05-hybrid-ranking.md#hyb-01)도 함께 고릅니다.

| 서비스 | 판정 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|---|
| AI Search | ✅ 지원 | [문서+실측](../results.md#r-rerank) | 같은 인덱스에서 BM25 키워드 결과와 벡터 결과의 순위를 RRF로 합칩니다. | RRF는 점수가 아니라 순위를 합치는 방식입니다. |
| PG Flexible | ✅ 지원 | [문서+실측](../results.md#r-rerank) | PostgreSQL 기본 전문 검색(ts_rank)이나 pg_trgm 글자 유사도 결과와 pgvector 벡터 결과를 SQL에서 RRF로 합칩니다. 측정은 pg_trgm 글자 유사도와 벡터 결과를 합치는 방식으로 했습니다. | 키워드 순위는 BM25가 아닙니다. PostgreSQL 순위 함수는 문서 집합 전체의 통계(IDF처럼 흔한 단어의 가중치를 낮추는 정보)를 쓰지 않습니다. BM25 점수가 필요하면 [HYB-01](05-hybrid-ranking.md#hyb-01)을 봅니다.<br>Flexible Server 문서에는 하이브리드를 한 함수로 실행하는 기능이 나오지 않습니다. 결합은 SQL이나 앱에서 직접 작성합니다.<br>한국어 키워드 쪽에는 [KO-01](01-korean-search.md#ko-01)의 제약(키워드 검색용 한국어 분석 설정 없음)이 그대로 적용됩니다. |
| HorizonDB | ✅ 지원 | [문서+실측](../results.md#r-rerank) | pg_textsearch의 BM25 순위나 pg_trgm 글자 유사도와 벡터 순위를 SQL에서 RRF로 합칩니다. 함수 하나로 하이브리드 검색을 실행하는 `ai.search`도 문서에 있지만 시험하지 않았습니다. | 한국어 키워드 쪽에는 [KO-01](01-korean-search.md#ko-01)의 제약(키워드 검색용 한국어 분석 설정 없음)이 그대로 적용됩니다. |

<details><summary>근거 원문</summary>

- **AI Search** · 공식 문서 · [A3](../sources.md#src-a3) (2026-11-17) 키워드 결과와 벡터 결과를 RRF로 결합합니다.
  > “Reciprocal Rank Fusion (RRF) is an algorithm that evaluates search scores from multiple previously ranked results to produce a single, unified result set.”
  > “RRF is used when two or more queries execute in parallel, such as hybrid queries and multiple vector queries.”
- **AI Search** · Azure 측정으로 확인 · 같은 인덱스에서 한국어 분석기 키워드와 벡터 하이브리드 검색 실행. 질의 6개 중 5개 정답 1위 ([확인 결과](../results.md#r-rerank))
- **PG Flexible** · 공식 문서 · [P9](../sources.md#src-p9) (2026-12-17) pgvector 문서는 하이브리드 검색에 PostgreSQL 전문 검색을 함께 쓰라고 안내하고, 결과를 합치는 예로 Reciprocal Rank Fusion과 cross-encoder를 듭니다.
  > “Use together with Postgres [full-text search](https://www.postgresql.org/docs/current/textsearch-intro.html) for hybrid search.”
  > “You can use [Reciprocal Rank Fusion](https://github.com/pgvector/pgvector-python/blob/master/examples/hybrid_search/rrf.py) or a [cross-encoder](https://github.com/pgvector/pgvector-python/blob/master/examples/hybrid_search/cross_encoder.py) to combine results.”
- **PG Flexible** · 공식 문서 · [PG-TSCTL](../sources.md#src-pg-tsctl) (2026-12-19) PostgreSQL 기본 순위 함수는 단어 빈도, 근접도, 위치를 보지만 문서 집합 전체의 통계는 쓰지 않습니다.
  > “PostgreSQL provides two predefined ranking functions, which take into account lexical, proximity, and structural information; that is, they consider how often the query terms appear in the document, how close together the terms are in the document, and how important is the part of the document where they occur.”
  > “It is important to note that the ranking functions do not use any global information, so it is impossible to produce a fair normalization to 1% or 100% as sometimes desired.”
- **PG Flexible** · 공식 문서 · [P1](../sources.md#src-p1) (2026-11-20) pg_trgm은 Azure Database for PostgreSQL 확장 목록에 있습니다.
  > “pg_trgm provides text similarity measurement and index searching based on trigrams.”
- **PG Flexible** · Azure 측정으로 확인 · pg_trgm 글자 유사도와 벡터 순위를 SQL RRF로 결합. PG17과 PG18에서 질의 6개 모두 정답 1위 ([확인 결과](../results.md#r-rerank))
- **HorizonDB** · 공식 문서 · [H5](../sources.md#src-h5) (2026-11-17) pg_textsearch로 BM25 순위의 전문 검색을 제공합니다.
  > “The pg_textsearch extension adds BM25-ranked full-text search to Azure HorizonDB.”
- **HorizonDB** · 공식 문서 · [H11](../sources.md#src-h11) (2026-11-17) ai.search 함수 하나로 벡터 검색, 전문 검색, 하이브리드 검색을 실행합니다.
  > “The ai.search() function in the azure_ai extension provides one SQL interface for vector, full-text, and hybrid search over a PostgreSQL table.”
- **HorizonDB** · Azure 측정으로 확인 · BM25와 벡터, pg_trgm과 벡터 순위를 각각 SQL RRF로 결합. 각각 질의 6개 중 5개, 6개 모두 정답 1위 ([확인 결과](../results.md#r-rerank))

</details>


---

← [반영 지연·트랜잭션·동기화](04-freshness-sync.md) · **다음 단계** → [벡터 알고리즘·필터](06-vector-algorithms-filters.md)

문서 근거 기준일 2026-12-17 · Azure 측정 2026-12-18~2026-12-20 · [읽는 법](../reading.md) · [근거 출처](../sources.md)
