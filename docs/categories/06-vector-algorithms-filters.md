<!-- 이 파일은 scripts/build.py 가 data/ 에서 생성합니다. 직접 수정하지 말고 data/ 를 고친 뒤 다시 생성하십시오. -->

# 벡터 알고리즘·필터 — 요건 상세

> 정확 검색, HNSW, IVFFlat, DiskANN 알고리즘과 조건에 맞는 문서가 적은 필터, 조인 조건을 다룹니다.

요건 6개를 질문, 서비스별 판정과 확인 방법, 적용 방법과 제약, 근거 원문 순서로 정리했습니다. 기호와 확인 방법은 [읽는 법](../reading.md)에 있습니다.

| ID | 요건 | 결정 단계 | AI Search | PG Flexible | HorizonDB |
|---|---|---|---|---|---|
| [ALG-01](#alg-01) | 정확 검색(전수, exact kNN) | G8 | ✅ · [문서+실측](../results.md#r-filter) | ✅ · [문서+실측](../results.md#r-filter) | ✅ · [문서+실측](../results.md#r-filter) |
| [ALG-02](#alg-02) | HNSW 인덱스 지정 | G8 | ✅ · [문서+실측](../results.md#r-filter) | ✅ · [문서+실측](../results.md#r-filter) | ✅ · [문서+실측](../results.md#r-filter) |
| [ALG-03](#alg-03) | IVFFlat 계열 인덱스(lists·probes) | G8 | ❌ · 문서 | ✅ · 문서 | ✅ · 문서 |
| [ALG-04](#alg-04) | DiskANN 알고리즘 지정(메모리 예산 내 대용량) | G8 | ❌ · 문서 | ✅ · [문서+실측](../results.md#r-dimension) | ✅ · [문서+실측](../results.md#r-dimension) |
| [ALG-05](#alg-05) | 조건에 맞는 문서가 0.1~1%인 필터에서 k건 확보 | G8 | ✅ · [문서+실측](../results.md#r-filter) | ✅ · [문서+실측](../results.md#r-filter) | ◐ · [문서+실측](../results.md#r-filter) |
| [ALG-06](#alg-06) | 조인·RLS 권한 조건을 벡터 탐색 중에 처리 | G8 | 🔧<sup>†</sup> · 문서 | ◐ · [문서+실측](../results.md#r-rls) | ◐ · [문서+실측](../results.md#r-rls) |

![권한 필터와 벡터 탐색의 순서](../figures/filter.svg)

*그림. 권한 필터와 벡터 탐색의 순서* — 조건에 맞는 문서가 적을 때 결과 수는 필터를 벡터 탐색 앞에 두는지, 뒤에 두는지, 모자라면 더 탐색하는지에 따라 달라집니다. 근거: 공식 문서, Azure 실측. 관련 요건: [ALG-05](06-vector-algorithms-filters.md#alg-05), [ALG-06](06-vector-algorithms-filters.md#alg-06), [SEC-04](03-access-control-security.md#sec-04).

![벡터 인덱스가 후보를 찾는 방식](../figures/index.svg)

*그림. 벡터 인덱스가 후보를 찾는 방식* — 정확 검색은 모든 벡터와 거리를 비교하고, 근사 인덱스는 일부만 탐색해 후보를 찾습니다. 서비스마다 쓸 수 있는 인덱스가 다릅니다. 근거: 공식 문서. 관련 요건: [ALG-01](06-vector-algorithms-filters.md#alg-01), [ALG-02](06-vector-algorithms-filters.md#alg-02), [ALG-03](06-vector-algorithms-filters.md#alg-03), [ALG-04](06-vector-algorithms-filters.md#alg-04).

<a id="alg-01"></a>
## ALG-01 · 정확 검색(전수, exact kNN)

**접근이 허용된 문서 가운데 거리가 가장 가까운 k개를 빠짐없이 받을 수 있나요?**

결정 단계: [2단계 필수 기능 G8](../decision-tree.md#g8)

> 압축된 벡터로 검색하거나 ANN 상위 후보만 다시 정렬하는 방식은 원본 전체를 전수 검색하는 것과 다릅니다. 또한 상위 k개(top-k)를 구한다고 해서 관련 문서를 모두 찾는다는 뜻은 아닙니다.

| 서비스 | 판정 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|---|
| AI Search | ✅ 지원 | [문서+실측](../results.md#r-filter) | HNSW로 색인한 필드에도 질의에 `exhaustive:true`를 지정할 수 있으며, preFilter(검색 전 필터)를 명시해 함께 씁니다. | `discardOriginals`를 쓴 필드에 `exhaustive:true`로 질의하면 400 오류가 났습니다. `stored:false` 필드의 동작은 문서에 없고, 결과 파일에도 질의 모드가 남지 않아 확인되지 않았습니다. |
| PG Flexible | ✅ 지원 | [문서+실측](../results.md#r-filter) | 권한과 기간 조건을 건 뒤 정확한 거리 순으로 정렬합니다. ANN 인덱스를 쓰지 않았는지는 `EXPLAIN (ANALYZE, BUFFERS)`로 확인합니다. | — |
| HorizonDB | ✅ 지원 | [문서+실측](../results.md#r-filter) | PG Flexible과 같은 SQL로 정확 검색을 합니다. | — |

<details><summary>근거 원문</summary>

- **AI Search** · 공식 문서 · [A11](../sources.md#src-a11) (2026-12-17) 벡터 쿼리에 exhaustive:true를 지정하면 전수 검색을 수행합니다.
  > “vectorQueries.exhaustive (optional) invokes exhaustive KNN at query time, even if the field is indexed for HNSW.”
  > “Exhaustive K-Nearest Neighbors (KNN), which performs a brute-force scan of the entire vector space.”
- **AI Search** · Azure 측정으로 확인 · exhaustive와 preFilter 조합이 정확한 상위 10건과 같음 ([확인 결과](../results.md#r-filter))
- **PG Flexible** · 공식 문서 · [P9](../sources.md#src-p9) (2026-12-17) pgvector는 인덱스 없이 거리 순으로 정렬해 정확한 최근접 검색을 합니다.
  > “By default, pgvector performs exact nearest neighbor search, which provides perfect recall.”
  > “SELECT * FROM items ORDER BY embedding <-> '[3,1,2]' LIMIT 5;”
- **PG Flexible** · Azure 측정으로 확인 · 정확 검색으로 질의 6개 정답 1위 ([확인 결과](../results.md#r-filter))
- **HorizonDB** · 공식 문서 · [H7](../sources.md#src-h7) (2026-11-17) 확장 버전 표에 pgvector가 있습니다.
  > “vector is a vector data type and ivfflat and hnsw access methods.”
- **HorizonDB** · Azure 측정으로 확인 · 정확 검색으로 질의 6개 정답 1위 ([확인 결과](../results.md#r-filter))

</details>

<a id="alg-02"></a>
## ALG-02 · HNSW 인덱스 지정

**HNSW 알고리즘을 쓸 수 있나요? 알고리즘 자체보다 HNSW로 얻던 낮은 지연과 높은 재현율이 목적일 수도 있습니다.**

결정 단계: [2단계 필수 기능 G8](../decision-tree.md#g8)

> 알고리즘 이름 자체가 필수인지, 재현율 95%처럼 그 알고리즘으로 얻던 결과가 필수인지 먼저 구분합니다. 제품마다 기본 탐색 폭이 다르므로 같은 재현율에서 비교합니다.

| 서비스 | 판정 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|---|
| AI Search | ✅ 지원 | [문서+실측](../results.md#r-filter) | HNSW 벡터 프로필을 사용합니다. | — |
| PG Flexible | ✅ 지원 | [문서+실측](../results.md#r-filter) | pgvector의 HNSW 인덱스를 사용합니다. IVFFlat과 달리 학습 단계가 없어 데이터를 넣기 전에도 만들 수 있습니다. | vector 타입 인덱스는 2,000차원까지입니다. 차원 한도는 임베딩 차원 요건에서 자세히 다룹니다. |
| HorizonDB | ✅ 지원 | [문서+실측](../results.md#r-filter) | pgvector의 HNSW 인덱스를 사용합니다. | — |

<details><summary>근거 원문</summary>

- **AI Search** · 공식 문서 · [A11](../sources.md#src-a11) (2026-12-17) AI Search는 ANN 알고리즘으로 HNSW를 씁니다.
  > “Foundry IQ (Azure AI Search) uses HNSW for its ANN algorithm.”
  > “Hierarchical Navigable Small World (HNSW), which performs an Approximate Nearest Neighbor (ANN) search.”
- **AI Search** · Azure 측정으로 확인 · HNSW 인덱스를 정의해 검색, 결과가 정확 검색과 같음 ([확인 결과](../results.md#r-filter))
- **PG Flexible** · 공식 문서 · [P9](../sources.md#src-p9) (2026-12-17) pgvector는 HNSW를 지원하고, vector 타입 인덱스는 2,000차원까지입니다.
  > “- `vector` - up to 2,000 dimensions”
  > “An HNSW index creates a multilayer graph.”
  > “an index can be created without any data in the table since there isn't a training step like IVFFlat.”
- **PG Flexible** · Azure 측정으로 확인 · HNSW 인덱스로 검색하고 반복 탐색 설정별 결과 확인 ([확인 결과](../results.md#r-filter))
- **HorizonDB** · 공식 문서 · [H7](../sources.md#src-h7) (2026-11-17) pgvector 확장을 제공합니다.
  > “vector is a vector data type and ivfflat and hnsw access methods.”
- **HorizonDB** · Azure 측정으로 확인 · HNSW 인덱스로 검색하고 반복 탐색 설정별 결과 확인 ([확인 결과](../results.md#r-filter))

</details>

<a id="alg-03"></a>
## ALG-03 · IVFFlat 계열 인덱스(lists·probes)

**기존 pgvector ivfflat 인덱스와 lists, probes 설정을 그대로 쓸 수 있나요?**

결정 단계: [2단계 필수 기능 G8](../decision-tree.md#g8)

| 서비스 | 판정 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|---|
| AI Search | ❌ 미지원 | 문서 | AI Search는 HNSW와 정확 검색만 제공하므로 IVFFlat 인덱스를 옮길 경로가 없습니다. | — |
| PG Flexible | ✅ 지원 | 문서 | 대표 데이터를 먼저 적재한 뒤 IVFFlat 인덱스를 만듭니다. | 데이터 분포가 바뀌면 목록(list)별 쏠림과 재현율을 다시 점검합니다. |
| HorizonDB | ✅ 지원 | 문서 | 실제 서버의 확장 버전과 실행 계획을 확인한 뒤 같은 DDL을 실행합니다. | 실제 서버의 pgvector 버전과 실행 계획을 먼저 확인해야 합니다. |

<details><summary>근거 원문</summary>

- **AI Search** · 공식 문서 · [A11](../sources.md#src-a11) (2026-12-17) 벡터 검색 알고리즘으로 HNSW와 exhaustive KNN을 제공합니다.
  > “Vector search algorithms include:”
  > “Exhaustive K-Nearest Neighbors (KNN), which performs a brute-force scan of the entire vector space.”
  > “Hierarchical Navigable Small World (HNSW), which performs an Approximate Nearest Neighbor (ANN) search.”
- **PG Flexible** · 공식 문서 · [P1](../sources.md#src-p1) (2026-11-20) vector 0.8.7 확장을 제공합니다.
  > “vector is a vector data type and ivfflat and hnsw access methods. 0.8.7”
- **PG Flexible** · 공식 문서 · [P9](../sources.md#src-p9) (2026-12-17) pgvector IVFFlat은 벡터를 lists개 목록으로 나누고 질의 벡터에 가까운 일부 목록만 탐색합니다. lists와 probes로 조정하며, 데이터를 넣은 뒤에 만들라고 안내합니다.
  > “An IVFFlat index divides vectors into lists, and then searches a subset of those lists that are closest to the query vector.”
  > “1. Create the index *after* the table has some data”
  > “Choose an appropriate number of lists - a good place to start is `rows / 1000` for up to 1M rows and `sqrt(rows)` for over 1M rows”
  > “Specify the number of probes (1 by default)”
- **HorizonDB** · 공식 문서 · [H7](../sources.md#src-h7) (2026-11-17) pgvector 확장을 제공합니다.
  > “vector is a vector data type and ivfflat and hnsw access methods.”

</details>

<a id="alg-04"></a>
## ALG-04 · DiskANN 알고리즘 지정(메모리 예산 내 대용량)

**HNSW의 메모리와 빌드 비용이 예산을 넘어 DiskANN을 쓰고 싶습니다. 지원되나요?**

결정 단계: [2단계 필수 기능 G8](../decision-tree.md#g8)

> 청크 수만 보고 전환하지 않습니다. 탐색량과 I/O, 캐시가 덜 찬 상태의 첫 쿼리까지 측정합니다. 압축을 허용한다면 AI Search의 양자화도 후보가 되며, '벡터 압축(양자화)으로 저장량 절감' 요건에서 다룹니다.

| 서비스 | 판정 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|---|
| AI Search | ❌ 미지원 | 문서 | DiskANN은 제공하지 않습니다. 메모리를 줄이는 것이 목적이라면 양자화를 대안으로 검토합니다. | — |
| PG Flexible | ✅ 지원 | [문서+실측](../results.md#r-dimension) | pg_diskann을 사용하며, 인덱스를 만들 때 `l_value_ib` 값을 생략하지 않고 적습니다. | `l_value_ib` 기본값이 문서마다 다릅니다. pg_diskann 사용법 문서는 100, pgvector 성능 최적화 문서는 50으로 적습니다.<br>실측에서도 값을 지정하지 않은 인덱스는 `pg_class.reloptions`가 비어 있어 실제 값을 알 수 없었습니다. 재현성을 위해 값을 명시하는 것을 권장합니다.<br>PQ(제품 양자화)는 Preview입니다.<br>PQ를 쓰지 않을 때의 최대 차원은 문서에 없습니다.<br>발표 자료의 '최대 96배'는 3,072차원 벡터를 PQ로 압축했을 때의 산술값이라 인용하지 않습니다. |
| HorizonDB | ✅ 지원 | [문서+실측](../results.md#r-dimension) | 구면 양자화(SQ)를 쓰는 DiskANN을 사용하며, 압축 정도는 `sq_bits`로 정합니다. | PG Flexible과는 양자화 방식과 매개변수가 다릅니다. |

<details><summary>근거 원문</summary>

- **AI Search** · 공식 문서 · [A11](../sources.md#src-a11) (2026-12-17) 벡터 검색 알고리즘으로 HNSW와 exhaustive KNN을 제공합니다.
  > “Vector search algorithms include:”
  > “Exhaustive K-Nearest Neighbors (KNN), which performs a brute-force scan of the entire vector space.”
  > “Hierarchical Navigable Small World (HNSW), which performs an Approximate Nearest Neighbor (ANN) search.”
- **AI Search** · 공식 문서 · [A2](../sources.md#src-a2) (2026-11-17) 스칼라 양자화와 이진 양자화를 지원합니다.
  > “Foundry IQ (Azure AI Search) supports scalar and binary quantization for reducing the size of vectors in a search index.”
- **PG Flexible** · 공식 문서 · [P2](../sources.md#src-p2) (2026-07-13) pg_diskann 사용법 문서는 l_value_ib 기본값을 100으로 적고, PQ를 Preview로 표시합니다.
  > “The pg_diskann extension adds support for using DiskANN for efficient vector indexing and searching.”
  > “l_value_ib: Size of the search list during index build. The default value is 100.”
  > “Scale efficiently with Quantization (Preview)”
- **PG Flexible** · 공식 문서 · [P10](../sources.md#src-p10) (2026-07-13) 이 문서는 l_value_ib 기본값을 50으로 적어 사용법 문서와 다릅니다.
  > “l_value_ib: The size of the search list during index build (Defaults to 50)”
- **PG Flexible** · 공급자 발표 · [P3](../sources.md#src-p3) (2025-05-19) 768차원 벡터 3,500만 개를 8코어, 32GB 장비에서 시험해 HNSW보다 메모리는 약 1/32, 재현율 95%에서 지연은 최대 1/10이라고 발표했습니다.
  > “In our internal testing, we use pg_diskann on Azure Postgres to build an index of 35 million 768D vectors and ran benchmarking queries on an 8-core 32GB machine.”
  > “The results were: 32x lower memory footprint than using pgvector's HNSW”
  > “Also, compared to standard HSNW, pg_diskann delivers up to 10x lower latency @ 95% recall”
- **PG Flexible** · Azure 측정으로 확인 · pg_diskann DiskANN 인덱스를 만들어 권한 조건 5개 정답 ([확인 결과](../results.md#r-dimension))
- **HorizonDB** · 공식 문서 · [H3](../sources.md#src-h3) (2026-12-14) DiskANN 인덱스를 제공하며, 구면 양자화의 차원당 비트 수를 sq_bits로 정합니다.
  > “The pg_diskann extension adds support for using DiskANN for efficient vector indexing and searching.”
  > “sq_bits: Number of bits per dimension for spherical quantization. The default value is 4. Lower values yield higher compression.”
- **HorizonDB** · 공개 측정 · [H-BENCH](../sources.md#src-h-bench) (2026-11) VectorDBBench의 Cohere 데이터 100만 건과 1,000만 건으로 DiskANN SQ와 HNSW를 같은 재현율에서 비교한 방법을 공개했습니다. 벡터는 768차원, 거리는 cosine, 검색 건수는 top-100입니다. GA 발표의 배수와 같은 실험인지 알 수 없어 수치는 인용하지 않습니다.
  > “Our latest benchmarks used VectorDBBench with Cohere datasets of 768-dimensional vectors, cosine distance, and top-100 retrieval, comparing the two at matched recall.”
  > “DiskANN Spherical Quantization (SQ) versus HNSW at one and ten million vectors”
- **HorizonDB** · Azure 측정으로 확인 · pg_diskann DiskANN 인덱스를 만들어 권한 조건 5개 정답 ([확인 결과](../results.md#r-dimension))

</details>

<a id="alg-05"></a>
## ALG-05 · 조건에 맞는 문서가 0.1~1%인 필터에서 k건 확보

**부서나 테넌트 조건에 맞는 문서가 전체의 0.1~1%뿐입니다. 이런 필터를 걸어도 요청한 건수를 모자람 없이 받을 수 있나요?**

결정 단계: [2단계 필수 기능 G8](../decision-tree.md#g8)

> 권한 조건에 맞는 문서가 k개 이상 있다는 전제의 요건입니다. 정확 검색과 근사 검색은 나누어 판단합니다. 결과 건수를 채우는 것과 그 결과가 정확 검색과 같은 문서인지(재현율)는 별개입니다. 어떤 조건에서도 k건을 보장하는 서비스는 없습니다.

| 서비스 | 판정 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|---|
| AI Search | ✅ 지원 | [문서+실측](../results.md#r-filter) | 정확 검색(exhaustive)이나 HNSW에 preFilter(검색 전에 필터 적용)를 써서 허용된 문서 가운데 상위 k건을 구합니다. 측정에서는 조건에 맞는 문서가 0.1%일 때도 두 방식 모두 10건을 반환했고, 정확한 상위 10건과 같았습니다. | 공개 벤치마크에서 조건에 맞는 문서가 2% 미만일 때 preFilter의 처리량(QPS)은 postFilter(검색 후 필터)의 약 1/7이었습니다.<br>문서는 preFilter를 쓰면 조건에 맞는 문서가 색인에 있는 한 k건을 반환한다고 설명합니다.<br>운영 코드는 응답 상태와 결과 수를 함께 기록하고, 결과가 k건보다 적으면 정확 검색으로 다시 묻습니다. |
| PG Flexible | ✅ 지원 | [문서+실측](../results.md#r-filter) | 인덱스 없이 거리 순으로 정렬하는 정확 검색으로 허용된 문서 가운데 상위 k건을 구합니다. 근사 검색에서는 반복 탐색(iterative scan)을 켜서 결과가 모자라는 문제를 줄입니다. 반복 탐색도 `hnsw.max_scan_tuples`(기본 20,000) 같은 상한에 닿으면 멈추므로 k건보다 적게 나올 수 있습니다. | pgvector 0.8.7 소스 코드에서 `hnsw.iterative_scan` 기본값은 off이며, README에는 기본값이 적혀 있지 않습니다.<br>10건을 채웠더라도 정확 검색과 같은 문서인지(재현율)는 별도로 측정해야 합니다.<br>공개 사례에서 조건에 맞는 행이 0.7%일 때 LIMIT 10 질의가 2행만 반환했고, 다른 사례에서는 0행을 반환했습니다. |
| HorizonDB | ◐ 부분 지원 | [문서+실측](../results.md#r-filter) | 같은 테이블의 조건은 DiskANN이 인덱스를 탐색하는 중에 처리합니다. | 조인한 권한 테이블의 조건은 인덱스 안에서 처리된다고 가정하지 않습니다. 이 내용은 '조인·RLS 권한 조건을 벡터 탐색 중에 처리' 요건에서 다룹니다.<br>문서에는 플래너가 자동으로 쓴다는 설명과 `SET diskann.enable_filter_hook`을 켜라는 안내가 함께 있습니다.<br>실측에서 이 설정의 기본값은 켜져 있었고, 켠 상태에서는 같은 테이블 조건의 결과가 설정을 끈 경우보다 정확 검색과 덜 겹쳤습니다. |

<details><summary>근거 원문</summary>

- **AI Search** · 공식 문서 · [A9](../sources.md#src-a9) (2026-11-19) 필터를 적용하는 시점에 따라 preFilter와 postFilter 두 방식을 제공합니다.
  > “In Foundry IQ (Azure AI Search), you can use a filter expression to add inclusion or exclusion criteria to a vector query. You can also specify a filtering mode that applies the filter:”
  > “Before query execution, known as prefiltering.”
  > “After query execution, known as postfiltering.”
  > “Prefiltering guarantees that k results are returned if they exist in the index.”
- **AI Search** · 공개 측정 · [A9](../sources.md#src-a9) (2026-11-19) 문서 100만 건과 1,536차원 벡터를 S2 서비스의 1파티션, 1복제본에서 시험했습니다. 조건에 맞는 문서가 2% 미만이면 preFilter 처리량이 약 1/7로 떨어졌고, 절대 QPS는 제시하지 않았습니다.
  > “Medium (1 million documents, 25-GB index, 1,536 dimensions)”
  > “For the small and medium workloads, we used a Standard 2 (S2) service with one partition and one replica.”
  > “When filtering less than 2% of the dataset, prefiltering was about seven times slower.”
- **AI Search** · Azure 측정으로 확인 · 조건에 맞는 문서 0.1%와 1%에서 preFilter가 7회 모두 10건 반환 ([확인 결과](../results.md#r-filter))
- **PG Flexible** · 공식 문서 · [P9](../sources.md#src-p9) (2026-12-17) 근사 인덱스에서는 필터가 인덱스 탐색 뒤에 적용되어 결과가 모자랄 수 있으며, 반복 탐색으로 이를 보완합니다.
  > “With approximate indexes, queries with filtering can return less results since filtering is applied *after* the index is scanned.”
  > “Starting with 0.8.0, you can enable iterative index scans, which will automatically scan more of the index until enough results are found”
  > “Specify the max number of tuples to visit (20,000 by default)”
- **PG Flexible** · 공식 문서 · [P9-SRC](../sources.md#src-p9-src) (2026-12-17) 소스 코드 src/hnsw.c에서 hnsw.iterative_scan 기본값은 off입니다.
  > “NULL, &hnsw_iterative_scan, HNSW_ITERATIVE_SCAN_OFF, hnsw_iterative_scan_options, PGC_USERSET, 0, NULL, NULL, NULL);”
  > “HNSW_ITERATIVE_SCAN_OFF, false},”
- **PG Flexible** · 공식 문서 · [P2](../sources.md#src-p2) (2026-07-13) pg_diskann도 원하는 건수가 찰 때까지 그래프를 반복 탐색합니다.
  > “diskann.iterative_search: Controls the search behavior.”
  > “relaxed_order (default): Lets diskann iteratively search the graph in batches of diskann.l_value_is, until the desired number of tuples, possibly limited by LIMIT clause, are yielded.”
- **PG Flexible** · 비공식 사례 · [U-PGV-UNDER1](../sources.md#src-u-pgv-under1) (2026-09-28) 청크 48만 개 중 조건에 맞는 행이 0.7%일 때 결과가 모자랐고, 반복 탐색(iterative scan)으로 해결했습니다.
  > “On a PostgreSQL 17 document retrieval table holding roughly 480,000 embedded chunks”
  > “Because 'radiology' accounts for 0.7% of all chunks, 38 of those 40 candidates belong to other departments and get discarded—leaving only 2 rows when the index scan halts.”
  > “pgvector 0.8.0 added iterative HNSW index scans that keep expanding discarded graph neighborhoods until LIMIT is satisfied or max_scan_tuples is reached.”
- **PG Flexible** · 비공식 사례 · [U-PGV-UNDER2](../sources.md#src-u-pgv-under2) (2026-12-04) WHERE 필터를 쓰자 반환 행이 모자랐던 사례입니다.
  > “I asked PostgreSQL for the ten nearest vectors in one category. Five hundred two rows were in that category, and it returned zero rows.”
  > “The filter runs after the index. An HNSW index scan hands over a fixed list of candidates (hnsw.ef_search, default 40), and the WHERE is applied to that list.”
- **PG Flexible** · Azure 측정으로 확인 · 반복 탐색을 켜면 조건에 맞는 문서가 1%여도 10건을 채움 ([확인 결과](../results.md#r-filter))
- **HorizonDB** · 공식 문서 · [H3](../sources.md#src-h3) (2026-12-14) 같은 테이블 조건은 인덱스 탐색 중에 평가하며, enable_filter_hook 설정을 안내합니다.
  > “SET diskann.enable_filter_hook = 'true';”
  > “Predicate is evaluated inside the index walk. The index keeps fetching matching candidates until LIMIT is satisfied.”
- **HorizonDB** · Azure 측정으로 확인 · DiskANN filter hook 기본값에서 1% 조건의 정확 검색과 겹친 비율 0.72 ([확인 결과](../results.md#r-filter))

</details>

<a id="alg-06"></a>
## ALG-06 · 조인·RLS 권한 조건을 벡터 탐색 중에 처리

**권한 정보가 별도 테이블이나 RLS 정책에 있습니다. 조인이나 RLS 조건을 벡터 탐색 중에 적용할 수 있나요?**

결정 단계: [2단계 필수 기능 G8](../decision-tree.md#g8)

| 서비스 | 판정 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|---|
| AI Search | 🔧 대체 구성<sup>†</sup> | 문서 | 권한 정보를 검색 문서의 필터 가능(filterable) 필드에 복사해 두고 preFilter(검색 전 필터)로 적용합니다. | — |
| PG Flexible | ◐ 부분 지원 | [문서+실측](../results.md#r-rls) | pgvector 0.8.7 README에 따르면 근사 인덱스에서는 필터가 인덱스 탐색이 끝난 뒤 적용됩니다. PostgreSQL 행 수준 보안(RLS)은 사용자별로 반환할 행을 제한합니다. DiskANN 인덱스와 RLS를 함께 쓴 실측에서 RLS 조건은 실행 계획에 Filter로 표시됐지만, 이것만으로는 인덱스 탐색 중에 평가되는지 알 수 없었습니다. 권한 표를 조인한 조건은 반복 탐색(strict_order)을 켠 HNSW에서 같은 테이블 조건과 같은 결과였습니다. | pgvector에서 근사 인덱스를 쓸 때 WHERE 필터는 인덱스 스캔 후에 적용됩니다.<br>0.8.0부터는 반복 탐색(iterative index scan)을 켜면 필터 뒤 결과가 모자랄 때 인덱스를 더 탐색합니다.<br>RLS 정책은 일반 질의가 반환할 행을 사용자별로 제한하는 기능입니다. |
| HorizonDB | ◐ 부분 지원 | [문서+실측](../results.md#r-rls) | DiskANN 고급 필터는 같은 테이블의 조건을 인덱스 탐색 중에 평가하고, 조인 조건은 벡터 검색이 끝난 뒤 평가합니다. 행 수준 보안(RLS)은 문서에 나오지만, DiskANN 탐색과 함께 쓸 때의 평가 순서는 문서에 없습니다. 실측에서 RLS를 건 테이블을 DiskANN 인덱스로 검색한 결과는 정답과 같았지만, 실행 계획만으로는 RLS 조건이 탐색 중에 평가되는지 알 수 없었습니다. 권한 표를 조인한 조건은 규모를 키운 실측에서, 같은 테이블 조건에 `diskann.enable_filter_hook` 기본값을 쓴 경우보다 정확 검색과 더 많이 겹쳤습니다. 조건에 맞는 문서가 적은 RLS에서 결과가 모자라는지는 규모 있는 데이터로 측정해야 합니다. | DiskANN 필터 조건은 인덱스된 벡터와 같은 테이블의 컬럼을 참조해야 합니다.<br>조인은 벡터 검색이 끝난 뒤 평가됩니다.<br>행 수준 보안은 PostgreSQL RLS 정책으로 정의하라고 안내합니다. |

<details><summary>근거 원문</summary>

- **AI Search** · 설계 해석 · 검색용 사본에 권한 필드를 두고 필터링하는 설계입니다.
- **AI Search** · 공식 문서 · [A9](../sources.md#src-a9) (2026-11-19) 벡터 쿼리 필터는 인덱스의 filterable 비벡터 필드에만 적용되며, 벡터 필드 자체는 필터할 수 없습니다.
  > “Filters apply to filterable nonvector fields, either string or numeric, to include or exclude search documents based on filter criteria.”
  > “Vector fields themselves aren't filterable, but you can use filters on other fields in the same index to narrow the documents considered for vector search.”
- **AI Search** · 공식 문서 · [A-SEC](../sources.md#src-a-sec) (2026-12-17) 권한 식별자를 filterable 필드에 두고, 그 권한으로 볼 수 있는 내용을 같은 문서에 넣는 보안 필터 패턴입니다. 권한 조건을 검색 문서에 복사해 두는 방식의 근거입니다.
  > “Set the field's filterable attribute set to true.”
  > “Other fields in the same document should provide the content that's accessible to that group or user.”
  > “Your application must authenticate users, obtain trusted principal and grant values, apply filters to every query, and prevent bypasses.”
- **PG Flexible** · 공식 문서 · [P9](../sources.md#src-p9) (2026-12-17) pgvector 근사 인덱스에서 WHERE 필터는 인덱스 스캔 뒤에 적용되며, 0.8.0부터는 반복 탐색(iterative index scan)으로 보완할 수 있습니다.
  > “With approximate indexes, filtering is applied *after* the index is scanned.”
  > “Starting with 0.8.0, you can enable iterative index scans, which will automatically scan more of the index until enough results are found”
- **PG Flexible** · 공식 문서 · [PG-RLS](../sources.md#src-pg-rls) (2026-12-17) PostgreSQL 행 수준 보안 정책은 사용자별로 반환되는 행을 제한합니다.
  > “tables can have row security policies that restrict, on a per-user basis, which rows can be returned by normal queries”
- **PG Flexible** · 공식 문서 · [P1](../sources.md#src-p1) (2026-11-20) Flexible Server 확장 목록에 vector 0.8.7이 있습니다. 이 행이 어느 PostgreSQL 버전에 해당하는지는 추출 과정에서 빠졌습니다.
  > “vector is a vector data type and ivfflat and hnsw access methods. 0.8.7”
- **PG Flexible** · Azure 측정으로 확인 · RLS 조건이 실행 계획에 Filter로만 표시되고, 조인 조건은 HNSW strict_order에서 같은 테이블 조건과 같은 결과 ([확인 결과](../results.md#r-rls))
- **HorizonDB** · 공식 문서 · [H3](../sources.md#src-h3) (2026-12-14) DiskANN 필터는 같은 테이블 조건만 인덱스 탐색에 반영하고, 조인은 벡터 검색이 끝난 뒤 평가한다고 명시합니다.
  > “Predicates must reference columns of the same table as the indexed vector.”
  > “The system evaluates joins after the vector search completes.”
- **HorizonDB** · 공식 문서 · [N-HZ-05](../sources.md#src-n-hz-05) (2026-11-19) 권한이 행 단위로 정해질 때 PostgreSQL RLS 정책을 정의하도록 안내합니다.
  > “Define PostgreSQL row-level security policies when authorization depends on row ownership, tenant boundaries, or classified data access.”
- **HorizonDB** · Azure 측정으로 확인 · RLS 조건은 실행 계획에 Filter로만 표시, 조인 조건은 탐색 뒤 평가 ([확인 결과](../results.md#r-rls))

</details>


---

← [키워드·하이브리드·재정렬](05-hybrid-ranking.md) · **다음 단계** → [차원·임베딩](07-dimensions-embeddings.md)

문서 근거 기준일 2026-12-17 · Azure 측정 2026-12-18~2026-12-20 · [읽는 법](../reading.md) · [근거 출처](../sources.md)
