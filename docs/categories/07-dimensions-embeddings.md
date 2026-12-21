<!-- 이 파일은 scripts/build.py 가 data/ 에서 생성합니다. 직접 수정하지 말고 data/ 를 고친 뒤 다시 생성하십시오. -->

# 차원·임베딩 — 요건 상세

> 3,072차원 유지, 원본 정밀도 인덱스, 차원 축소(MRL)를 다룹니다.

요건 3개를 질문, 서비스별 판정과 확인 방법, 적용 방법과 제약, 근거 원문 순서로 정리했습니다. 기호와 확인 방법은 [읽는 법](../reading.md)에 있습니다.

| ID | 요건 | 결정 단계 | AI Search | PG Flexible | HorizonDB |
|---|---|---|---|---|---|
| [DIM-01](#dim-01) | 3,072차원 벡터 인덱싱(정밀도 변경 허용) | G9 | ✅ · [문서+실측](../results.md#r-dimension) | 🔧 · [문서+실측](../results.md#r-dimension) | ✅ · [문서+실측](../results.md#r-dimension) |
| [DIM-02](#dim-02) | 3,072차원 + 원본 float32 정밀도 인덱스 필수 | G9 | ✅ · [문서+실측](../results.md#r-dimension) | ❌ · [문서+실측](../results.md#r-dimension) | ❌ · [문서+실측](../results.md#r-dimension) |
| [DIM-03](#dim-03) | 임베딩 차원 축소(MRL) 사용 | G9 | ✅ · 문서 | ✅ · 문서 | ◐ · 문서 |

<a id="dim-01"></a>
## DIM-01 · 3,072차원 벡터 인덱싱(정밀도 변경 허용)

**text-embedding-3-large의 3,072차원 벡터를 차원을 줄이지 않고 인덱싱할 수 있나요? half 정밀도나 양자화는 허용합니다.**

결정 단계: [2단계 필수 기능 G9](../decision-tree.md#g9)

> 벡터를 저장할 수 있는지와 인덱스를 만들 수 있는지는 나누어 봅니다. 차원 수가 같아도 정밀도가 달라지므로, 원본 벡터로 재정렬하기 전후에 빠지는 결과를 측정합니다.

| 서비스 | 판정 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|---|
| AI Search | ✅ 지원 | [문서+실측](../results.md#r-dimension) | 문서상 필드당 한도는 4,096차원입니다. 3,072차원 float32 필드에 HNSW 인덱스를 만들 수 있음은 실측으로 확인했습니다. 원본 정밀도로 시작하고 압축은 측정한 뒤 적용합니다. | — |
| PG Flexible | 🔧 대체 구성 | [문서+실측](../results.md#r-dimension) | 원본은 vector 타입으로 두고 halfvec으로 변환하는 식 인덱스를 만듭니다. halfvec 인덱스는 차원 수 4,000까지 인덱싱할 수 있습니다. Preview를 허용한다면 pg_diskann PQ도 쓸 수 있습니다. | vector 타입의 HNSW와 IVFFlat 인덱스는 2,000차원까지입니다.<br>pg_diskann PQ(최대 16,000차원)는 Preview입니다. |
| HorizonDB | ✅ 지원 | [문서+실측](../results.md#r-dimension) | DiskANN에서 `sq_bits=4`로 최대 4,000차원, `sq_bits=1`로 최대 16,000차원까지 인덱싱합니다. | 양자화와 거리 연산자 때문에 생기는 손실은 같은 원본 벡터를 기준으로 측정합니다. |

<details><summary>근거 원문</summary>

- **AI Search** · 공식 문서 · [A1](../sources.md#src-a1) (2026-12-11) 벡터 필드 하나에 최대 4,096차원까지 쓸 수 있습니다.
  > “Maximum dimensions per vector field | 4096 | 4096 | 4096 | 4096 | 4096 | 4096”
- **AI Search** · Azure 측정으로 확인 · 3,072차원 float32 필드에 HNSW 인덱스 생성 ([확인 결과](../results.md#r-dimension))
- **PG Flexible** · 공식 문서 · [P9](../sources.md#src-p9) (2026-12-17) vector 인덱스는 2,000차원, halfvec 인덱스는 4,000차원까지입니다.
  > “- `vector` - up to 2,000 dimensions”
  > “- `halfvec` - up to 4,000 dimensions”
- **PG Flexible** · 공식 문서 · [P2](../sources.md#src-p2) (2026-07-13) PQ를 쓰면 최대 16,000차원까지 인덱싱하며, 이 기능은 Preview입니다.
  > “Starting in pg_diskann v0.6 and later, DiskANN supports indexing vectors with up to 16,000 dimensions”
  > “Turn on Product Quantization to leverage high-dimensional support.”
  > “Scale efficiently with Quantization (Preview)”
- **PG Flexible** · Azure 측정으로 확인 · 3,072차원은 halfvec HNSW와 DiskANN PQ로만 인덱스 생성 ([확인 결과](../results.md#r-dimension))
- **HorizonDB** · 공식 문서 · [H3](../sources.md#src-h3) (2026-12-14) 최대 차원은 sq_bits=4이면 4,000, sq_bits=1이면 16,000차원입니다.
  > “sq_bits: Set to 4 for dimensions up to 4,000, or 1 for dimensions up to 16,000.”
  > “The maximum supported dimensions depend on the sq_bits setting:”
- **HorizonDB** · Azure 측정으로 확인 · 3,072차원을 DiskANN SQ와 halfvec HNSW로 인덱싱 ([확인 결과](../results.md#r-dimension))

</details>

<a id="dim-02"></a>
## DIM-02 · 3,072차원 + 원본 float32 정밀도 인덱스 필수

**3,072차원을 유지하면서 인덱스도 원본 float32 정밀도로 만들 수 있나요? half 정밀도와 양자화는 허용하지 않습니다.**

결정 단계: [2단계 필수 기능 G9](../decision-tree.md#g9)

| 서비스 | 판정 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|---|
| AI Search | ✅ 지원 | [문서+실측](../results.md#r-dimension) | 압축하지 않은 float32 HNSW 필드를 씁니다. 필드당 최대 4,096차원입니다. | — |
| PG Flexible | ❌ 미지원 | [문서+실측](../results.md#r-dimension) | 문서상 pgvector의 HNSW와 IVFFlat은 2,000차원까지입니다. pg_diskann은 차원 수 16,000까지 지원하지만, Product Quantization(Preview)을 켜는 경우에 한합니다. 3,072차원을 원본 float32 정밀도로 인덱싱하는 경로는 문서에 없습니다. | 실측에서 PQ를 쓰지 않은 pg_diskann 인덱스는 `vector(3072)` 열에 만들어지지 않았고, 차원 한도 오류가 났습니다. |
| HorizonDB | ❌ 미지원 | [문서+실측](../results.md#r-dimension) | 문서에 나온 고차원 DiskANN은 구면 양자화(SQ)를 켜야 쓸 수 있습니다. pgvector HNSW는 vector 열에서 2,000차원까지입니다. 따라서 3,072차원을 양자화 없이 원본 float32로 인덱싱하는 경로는 문서에 없습니다. | pgvector HNSW는 vector 열에서 2,000차원까지 인덱싱합니다.<br>고차원을 지원하려면 구면 양자화를 켜야 합니다.<br>문서의 3,072차원 예시도 SQ 인덱스(`sq_bits = 4`)로 만듭니다. |

<details><summary>근거 원문</summary>

- **AI Search** · 공식 문서 · [A1](../sources.md#src-a1) (2026-12-11) 벡터 필드 하나에 최대 4,096차원까지 쓸 수 있습니다.
  > “Maximum dimensions per vector field | 4096 | 4096 | 4096 | 4096 | 4096 | 4096”
- **AI Search** · Azure 측정으로 확인 · 3,072차원 float32 HNSW 결과가 정확 검색과 같음 ([확인 결과](../results.md#r-dimension))
- **PG Flexible** · 공식 문서 · [P9](../sources.md#src-p9) (2026-12-17) vector 인덱스는 2,000차원까지입니다.
  > “- `vector` - up to 2,000 dimensions”
- **PG Flexible** · 공식 문서 · [P2](../sources.md#src-p2) (2026-07-13) pg_diskann은 v0.6 이상에서 최대 16,000차원을 지원하지만, PQ를 켜야 하고 PQ 기본값은 false입니다.
  > “traditional indexing methods like HNSW in pgvector are limited to vectors with up to 2,000 dimensions”
  > “Starting in pg_diskann v0.6 and later, DiskANN supports indexing vectors with up to 16,000 dimensions”
  > “Turn on Product Quantization to leverage high-dimensional support.”
  > “product_quantized: Enables product quantization for more efficient search. The default value is false.”
  > “To use the pg_diskann extension on your Azure Database for PostgreSQL flexible server, you need to allow the extension at the server level.”
- **PG Flexible** · 공식 문서 · [P10](../sources.md#src-p10) (2026-07-13) vector 타입의 ivfflat 인덱스와 hnsw 인덱스는 2,000차원 이하 열만 인덱싱할 수 있습니다.
  > “You can only index a column that has up to 2000 dimensions.”
- **PG Flexible** · Azure 측정으로 확인 · 3,072차원 vector 열의 HNSW와 압축 없는 DiskANN이 2,000차원 한도 오류 ([확인 결과](../results.md#r-dimension))
- **HorizonDB** · 공식 문서 · [H3](../sources.md#src-h3) (2026-12-14) DiskANN의 최대 차원은 sq_bits 설정에 따라 정해집니다.
  > “DiskANN supports indexing vectors with up to 16,000 dimensions, significantly expanding the scope for high-accuracy AI workloads.”
  > “The maximum supported dimensions depend on the sq_bits setting:”
  > “Spherical quantization must be enabled to use high-dimensional support.”
- **HorizonDB** · 공식 문서 · [P9](../sources.md#src-p9) (2026-12-17) pgvector의 vector 인덱스는 2,000차원까지입니다.
  > “- `vector` - up to 2,000 dimensions”
- **HorizonDB** · 공식 문서 · [H3](../sources.md#src-h3) (2026-12-14) pgvector HNSW는 vector 열에서 2,000차원까지입니다. 고차원 DiskANN은 SQ를 켜야 하며, 3,072차원 예시도 SQ 인덱스입니다.
  > “HNSW in pgvector supports indexing up to 2,000 dimensions for vector columns and 4,000 dimensions for halfvec columns.”
  > “DiskANN uses spherical quantization (SQ) to reduce memory usage and improve performance.”
  > “Spherical quantization must be enabled to use high-dimensional support.”
  > “Create the DiskANN index with SQ enabled. Use sq_bits = 4 because 3,072 dimensions fit within the 4,000-dimension limit:”
- **HorizonDB** · Azure 측정으로 확인 · 3,072차원 vector 열의 HNSW와 압축 없는 DiskANN이 2,000차원 한도 오류 ([확인 결과](../results.md#r-dimension))

</details>

<a id="dim-03"></a>
## DIM-03 · 임베딩 차원 축소(MRL) 사용

**저장량을 줄이기 위해 임베딩 차원을 줄이는 MRL 방식을 쓸 수 있나요?**

결정 단계: [2단계 필수 기능 G9](../decision-tree.md#g9)

> 모델이 출력 차원 변경을 지원하고 고객이 허용할 때만, 문서와 질의를 같은 설정으로 다시 임베딩합니다. 차원 수가 같더라도 다른 모델의 벡터는 섞지 않습니다.

| 서비스 | 판정 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|---|
| AI Search | ✅ 지원 | 문서 | MRL 차원 절단(truncation)을 양자화와 함께 설정합니다. | text-embedding-3 계열 모델에서만 쓸 수 있습니다. |
| PG Flexible | ✅ 지원 | 문서 | azure_openai.create_embeddings의 dimensions 인자로 출력 차원을 지정합니다. | — |
| HorizonDB | ◐ 부분 지원 | 문서 | ai.embed()는 dimensions 인자로 원하는 차원을 지정할 수 있습니다. 이 값은 모델이 지원할 때만 적용되며, 문서에 나온 임베딩 모델은 3종입니다. MRL이라는 용어나 모델별 차원 축소 지원 여부는 문서에 없습니다. | 요청 차원은 모델이 지원할 때만 적용됩니다.<br>ai.embed() 문서에 나온 임베딩 모델은 text-embedding-3-small, text-embedding-3-large, text-embedding-ada-002입니다.<br>저장 임베딩과 질의 임베딩은 같은 모델과 차원을 써야 합니다. |

<details><summary>근거 원문</summary>

- **AI Search** · 공식 문서 · [CH-5](../sources.md#src-ch-5) (2026-01-31) MRL 차원 절단은 text-embedding-3 모델에서만 쓸 수 있고, 다른 양자화 방식과 함께 설정합니다.
  > “Exercise the ability to use fewer dimensions on text-embedding-3 models.”
  > “A text-embedding-3 model, such as text-embedding-3-small or text-embedding-3-large.”
  > “In Foundry IQ, MRL support is only offered together with another method of quantization.”
- **PG Flexible** · 공식 문서 · [CH-6](../sources.md#src-ch-6) (2026-01-20) azure_openai.create_embeddings는 출력 차원을 정하는 dimensions 인자를 지원합니다.
  > “integer DEFAULT NULL The number of dimensions the resulting output embeddings should have. Only supported in text-embedding-3 and later models.”
- **HorizonDB** · 공식 문서 · [N-HZ-01](../sources.md#src-n-hz-01) (2026-12-08) ai.embed의 dimensions 값은 모델이 지원할 때만 적용됩니다. 지원 모델 목록과 함께, 저장과 질의에 같은 모델과 차원을 쓰라는 원칙도 나옵니다.
  > “Requested embedding dimensions, when supported by the model.”
  > “text-embedding-3-small, text-embedding-3-large, text-embedding-ada-002.”
  > “Use the same model and dimensions for stored embeddings and queries.”

</details>


---

← [벡터 알고리즘·필터](06-vector-algorithms-filters.md) · **다음 단계** → [청킹·수집](08-chunking.md)

문서 근거 기준일 2026-12-17 · Azure 측정 2026-12-18~2026-12-20 · [읽는 법](../reading.md) · [근거 출처](../sources.md)
