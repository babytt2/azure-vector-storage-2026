<!-- 이 파일은 scripts/build.py 가 data/ 에서 생성합니다. 직접 수정하지 말고 data/ 를 고친 뒤 다시 생성하십시오. -->

# 규모·용량 — 요건 상세

> 기능 요건을 통과한 후보에만 적용하는 용량, 압축, 서버리스 기준입니다.

요건 3개를 질문, 서비스별 판정과 확인 방법, 적용 방법과 제약, 근거 원문 순서로 정리했습니다. 기호와 확인 방법은 [읽는 법](../reading.md)에 있습니다.

| ID | 요건 | 결정 단계 | AI Search | PG Flexible | HorizonDB |
|---|---|---|---|---|---|
| [CAP-01](#cap-01) | 1,536차원 float32 100만 청크(원시 6.144 GB)를 상시 온라인 검색 | 규모·비용 | ◐<sup>†</sup> · 문서 | ◐ · 문서 | ◐ · 문서 |
| [CAP-02](#cap-02) | 테넌트별 작은 인덱스에 간헐적 질의(서버리스) | 규모·비용 | ✅ · [문서+실측](../results.md#r-operations) | ◐ · 문서 | ◐ · 문서 |
| [CAP-03](#cap-03) | 벡터 압축(양자화)으로 저장량 절감 | 규모·비용 | ✅ · [문서+실측](../results.md#r-dimension) | ✅ · [문서+실측](../results.md#r-dimension) | ✅ · [문서+실측](../results.md#r-dimension) |

<a id="cap-01"></a>
## CAP-01 · 1,536차원 float32 100만 청크(원시 6.144 GB)를 상시 온라인 검색

**1,536차원 청크 100만 개를 압축 없이 HNSW로 상시 검색하려면 어떤 구성이 필요한가요?**

결정 단계: [3단계 규모·비용](../decision-tree.md#sizing)

> 산술 예시일 뿐 처리 가능량을 뜻하지 않습니다. 본문, 메타데이터, 그래프, 삭제 여유분, 압축 전 원본은 계산에서 뺐습니다. 측정하지 않은 규모의 QPS와 지연은 추정하지 않습니다.

| 서비스 | 판정 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|---|
| AI Search | ◐ 부분 지원<sup>†</sup> | 문서 | Dedicated 티어의 파티션당 벡터 인덱스 한도로 계산합니다. S1은 35 GB, S2는 150 GB, S3와 L2는 300 GB입니다. Serverless 단일 인덱스는 계산에서 제외합니다. | Serverless는 인덱스당 벡터 3 GB, 저장 10 GB가 한도라서 1,536차원 벡터 100만 개를 압축 없이 단일 인덱스에 담을 수 없습니다.<br>500만 개(30.72 GB)가 S1 한도 35 GB보다 작아 보여도 실제로 들어간다는 뜻은 아닙니다.<br>이 한도는 신규 서비스의 파티션당 값이며, 생성 시기와 리전에 따라 다릅니다. |
| PG Flexible | ◐ 부분 지원 | 문서 | pgvector 0.8.7 README와 Azure pgvector 최적화 문서에서 HNSW 차원 한도와 메모리 관련 설명을 확인했습니다. 1,536차원은 HNSW 한도 안에 있지만, 100만 행 규모의 메모리와 지연은 문서만으로 확정할 수 없습니다. | HNSW 인덱스는 2,000차원 이하 열에만 만들 수 있으므로 1,536차원은 한도 안에 있습니다.<br>HNSW 그래프가 maintenance_work_mem에 들어가면 인덱스 빌드가 크게 빨라집니다.<br>인덱스가 메모리에 다 들어가야 하는 것은 아니지만, 들어가면 성능이 좋아질 가능성이 큽니다. |
| HorizonDB | ◐ 부분 지원 | 문서 | pgvector HNSW의 한도는 2,000차원이므로 1,536차원을 인덱싱할 수 있고, DiskANN 문서는 수백만 벡터 규모를 설명합니다. 그러나 노드 메모리는 vCore당 8 GB라는 것만 명시되어 있습니다. 청크 100만 개를 압축 없이 HNSW로 둘 때의 메모리와 처리량은 실측이 필요합니다. | HNSW는 vector 열 기준 2,000차원까지 인덱싱합니다.<br>컴퓨트 노드는 vCore당 메모리 8 GB와 로컬 NVMe SSD 캐시 32 GB를 제공합니다.<br>DiskANN은 수백만 벡터까지 확장된다고 설명합니다. |

<details><summary>근거 원문</summary>

- **AI Search** · 공식 문서 · [A1](../sources.md#src-a1) (2026-12-11) 티어별로 파티션당 벡터 인덱스 한도와 저장 한도가 있고, Serverless는 인덱스당 벡터 3 GB와 저장 10 GB가 한도입니다.
  > “After May 17, 2024 4 | 5 | 35 | 150 | 300 | 150 | 300”
  > “After February 10, 2025 3 | 15 | 160 | 512 | 1,024 | 2,048 | 4,096 | N/A”
  > “Maximum vector index size per index (Serverless): 3 GB”
  > “Maximum index size 5 | N/A | N/A | N/A | 1.88 TB | 2.34 TB | 100 GB | N/A | N/A | 10 GB”
- **AI Search** · 공식 문서 · [A15](../sources.md#src-a15) (2026-12-17) 벡터 인덱스 크기를 산정하는 방법입니다.
  > “raw size = (number of documents) * (dimensions of vector field) * (size of data type)”
  > “one document would consume 1,536 Edm.Single (floats), or 6,144 bytes since each Edm.Single is 4 bytes.”
  > “To obtain the vector index size, multiply this raw_size by the algorithm overhead and deleted document ratio.”
- **AI Search** · 계산 · 1,536차원 float32 벡터 하나는 6,144바이트이므로 100만 개는 6.144 GB, 500만 개는 30.72 GB입니다(십진 GB 기준).
- **PG Flexible** · 공식 문서 · [P10](../sources.md#src-p10) (2026-07-13) ivfflat과 hnsw 인덱스는 2,000차원 이하 열만 인덱싱할 수 있습니다.
  > “You can only index a column that has up to 2000 dimensions.”
- **PG Flexible** · 공식 문서 · [P9](../sources.md#src-p9) (2026-12-17) HNSW 인덱스 빌드는 그래프가 maintenance_work_mem에 들어갈 때 빨라지며, 인덱스가 메모리에 맞으면 성능이 좋아질 가능성이 큽니다.
  > “Indexes build significantly faster when the graph fits into maintenance_work_mem”
  > “No, but like other index types, you'll likely see better performance if they do.”
- **HorizonDB** · 공식 문서 · [H3](../sources.md#src-h3) (2026-12-14) DiskANN은 수백만 벡터 규모까지 확장된다고 설명합니다. pgvector HNSW는 vector 열 기준 2,000차원까지 인덱싱합니다.
  > “It accepts in-place inserts and updates, scales to millions of vectors”
  > “HNSW in pgvector supports indexing up to 2,000 dimensions for vector columns and 4,000 dimensions for halfvec columns.”
- **HorizonDB** · 공식 문서 · [N-HZ-06](../sources.md#src-n-hz-06) (2026-10-30) 컴퓨트 노드의 메모리와 로컬 SSD 캐시는 vCore에 비례하며, vCore당 각각 8 GB와 32 GB입니다.
  > “Compute nodes are provisioned with 8 GB of memory and 32 GB of local NVMe SSD cache per vCore.”

</details>

<a id="cap-02"></a>
## CAP-02 · 테넌트별 작은 인덱스에 간헐적 질의(서버리스)

**테넌트별로 작은 인덱스를 많이 두고 가끔 질의합니다. 사용량 기반 과금으로 운영할 수 있나요?**

결정 단계: [3단계 규모·비용](../decision-tree.md#sizing)

| 서비스 | 판정 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|---|
| AI Search | ✅ 지원 | [문서+실측](../results.md#r-operations) | Serverless를 검토합니다. 인덱스당 벡터 3 GB와 저장 10 GB까지, 인덱스는 최대 10,000개까지 둘 수 있습니다. | 저장 비용은 계속 발생하고, 인덱서 실행에도 비용이 들 수 있습니다.<br>인덱서가 아웃바운드 공유 프라이빗 링크로 원본에 접근해야 한다면, Serverless는 이를 지원하지 않으므로 Dedicated를 검토합니다. |
| PG Flexible | ◐ 부분 지원 | 문서 | Azure 개요 문서와 서버 중지 문서에서 서버를 중지하고 시작하는 기능과 과금이 멈추는 조건을 확인했습니다. 서버리스나 테넌트별 사용량 과금을 명시한 문구는 찾지 못했습니다. | 서버를 중지하면 컴퓨팅 계층 과금이 즉시 멈춥니다.<br>중지된 서버는 수동으로 시작하지 않으면 7일 후 자동으로 시작됩니다. |
| HorizonDB | ◐ 부분 지원 | 문서 | 스토리지는 사용한 만큼만 과금되지만 컴퓨트는 Provisioned Compute(코어 시간) 기준으로 과금됩니다. 테넌트별 소형 인덱스를 사용량 기반 컴퓨트로 운영하는 방식은 문서에 없으므로, 저장 비용 측면만 부분적으로 충족합니다. | 컴퓨트는 Provisioned Compute(코어 시간) 기준으로 과금됩니다.<br>스토리지는 사용한 만큼만 과금됩니다. |

<details><summary>근거 원문</summary>

- **AI Search** · 공식 문서 · [A1](../sources.md#src-a1) (2026-12-11) Serverless의 인덱스 수와 크기 한도입니다.
  > “Maximum indexes | 3 | 5 or 15 1 | 50 | 200 | 200 | 1,000 per partition or 3,000 per service | 10 | 10 | 10,000”
  > “Maximum vector index size per index (Serverless): 3 GB”
  > “Maximum index size 5 | N/A | N/A | N/A | 1.88 TB | 2.34 TB | 100 GB | N/A | N/A | 10 GB”
- **AI Search** · 공식 문서 · [A16](../sources.md#src-a16) (2026-12-17) Serverless 요금은 CU 시간과 저장량으로 구성되며, 사설 인덱서 실행과 아웃바운드 공유 프라이빗 링크는 지원하지 않습니다.
  > “Compute usage: Measured in Compute Units per hour (CU/h) and charged based on the work performed (queries, indexing, and other operations).”
  > “Indexed storage: Charged per GB per month based on the size of your indexes.”
  > “Serverless doesn't support private indexer execution or outbound shared private links.”
- **AI Search** · Azure 측정으로 확인 · Serverless 서비스에 작은 인덱스를 두고 유휴 뒤 질의 응답 ([확인 결과](../results.md#r-operations))
- **PG Flexible** · 공식 문서 · [N-PG-06](../sources.md#src-n-pg-06) (2026-01-09) 서버를 필요할 때 중지하고 시작해 TCO를 낮출 수 있으며, 중지하면 컴퓨팅 과금이 멈춥니다.
  > “Azure Database for PostgreSQL allows you to stop and start the server on demand to lower your TCO.”
  > “The compute tier billing stops immediately when you stop the server.”
- **PG Flexible** · 공식 문서 · [P-STOP](../sources.md#src-p-stop) (2026-12-17) 서버 중지는 서버 단위로 동작하며, 수동으로 시작하지 않으면 7일 후 자동으로 시작됩니다.
  > “Server will be automatically started after 7 days if you do not perform a manual start operation”
- **HorizonDB** · 공식 문서 · [H1](../sources.md#src-h1) (2026-11-30) 과금 항목은 Provisioned Compute(코어 시간), 사용한 데이터베이스 스토리지, 단기 백업 스토리지입니다. 스토리지는 사용량 기준으로 과금된다고 설명합니다.
  > “Provisioned Compute in core hours”
  > “you pay only for the storage that you use.”

</details>

<a id="cap-03"></a>
## CAP-03 · 벡터 압축(양자화)으로 저장량 절감

**벡터 인덱스 크기를 줄이려고 압축을 허용합니다. 어떤 방식이 있나요?**

결정 단계: [3단계 규모·비용](../decision-tree.md#sizing)

> 벡터 인덱스가 줄어든 비율을 전체 디스크 사용량이나 월 비용이 줄어든 비율로 보지 않습니다.

| 서비스 | 판정 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|---|
| AI Search | ✅ 지원 | [문서+실측](../results.md#r-dimension) | 압축 없음, int8, 이진 양자화(BQ) 순으로 원본 보존, 재채점, oversampling 설정을 하나씩 바꿔 가며 측정합니다. | discardOriginals와 재채점을 함께 쓰는 조합에 대한 설명이 같은 문서 안에서 서로 맞지 않습니다. 스칼라 양자화(SQ)는 원본을 버리면 재채점할 수 없고, 이진 양자화(BQ)는 원본을 버려도 재채점할 수 있다고 해석합니다. 실제 인덱스 생성에서도 SQ에 원본 버리기와 재채점을 함께 설정하면 거부되었고, BQ의 같은 조합은 생성되었습니다. |
| PG Flexible | ✅ 지원 | [문서+실측](../results.md#r-dimension) | halfvec 타입, bit 타입, pg_diskann의 PQ(Preview)를 비교합니다. | PQ는 Preview입니다. |
| HorizonDB | ✅ 지원 | [문서+실측](../results.md#r-dimension) | DiskANN의 spherical quantization(sq_bits)을 비교합니다. | — |

<details><summary>근거 원문</summary>

- **AI Search** · 공식 문서 · [A2](../sources.md#src-a2) (2026-11-17) 스칼라 양자화와 이진 양자화, 재채점, MRL truncation을 지원합니다.
  > “Foundry IQ (Azure AI Search) supports scalar and binary quantization for reducing the size of vectors in a search index.”
  > “Rescoring is an optional technique used to offset information loss due to vector quantization.”
  > “truncationDimension taps inherent capabilities of the text-embedding-3 models”
- **AI Search** · 공식 문서 · [A18](../sources.md#src-a18) (2026-11-17) SQ를 재채점하려면 원본 벡터가 필요하고, BQ는 원본 없이 이진 임베딩의 dot product로 재채점할 수 있습니다.
  > “Rescoring of scalar quantized vectors requires retention of the original full-precision vectors.”
  > “Rescoring of binary quantized vectors can use either the original full-precision vectors, or the dot product of the binary embedding”
- **AI Search** · 공개 측정 · [B-COMP](../sources.md#src-b-comp) (2025-04-17) MS MARCO의 3,072차원 벡터 880만 개에서 BQ에 원본 보존과 재채점(oversampling 10)을 적용하자 벡터 인덱스가 109.13 GB에서 3.88 GB로 줄었습니다. nDCG@10은 0.40219에서 0.40259가 되었고, 지연은 p50이 1.22배, p99가 2.59배였습니다.
  > “Configurations with rescoring use oversampling=10. The dataset used is mteb/msmarco with 8.8M vectors.”
  > “Embeddings: Generated using OpenAI text-embedding-3-large with 3072 dimensions”
  > “No Compression | 109.13 | 112.29 | $1,000 | - | S1 | 4 | SQ (wo/rescoring) | 27.65 | 139.45 | $250 | 75% | S1 | 1 | SQ (w/ rescoring) | 27.65 | 139.45 | $250 | 75% | S1 | 1 | BQ (w/ rescoring) | 3.88”
  > “No Compression | 0.40219 | 1.00 | SQ (w/rescoring) + preserveOriginals | 0.40249 | 1.00 | SQ (wo/rescoring) + preserveOriginals | 0.40188 | 1.00 | SQ (wo/rescoring) + discardOriginals | 0.39999 | 0.99 | BQ (w/rescoring) + preserveOriginals | 0.40259”
  > “BQ (w/rescoring) + preserveOriginals | 1.22 | 2.23 | 2.59”
- **AI Search** · Azure 측정으로 확인 · int8과 이진 압축으로 벡터 인덱스가 24.8 MB에서 6.4 MB, 1.0 MB로 감소 ([확인 결과](../results.md#r-dimension))
- **PG Flexible** · 공식 문서 · [P9](../sources.md#src-p9) (2026-12-17) halfvec 타입과 bit 타입을 제공합니다.
  > “Use the `halfvec` type to store half-precision vectors”
  > “Use the `bit` type to store binary vectors”
- **PG Flexible** · 공식 문서 · [P2](../sources.md#src-p2) (2026-07-13) PQ(Preview)
  > “Scale efficiently with Quantization (Preview)”
  > “DiskANN uses product quantization (PQ) to dramatically reduce the memory footprint of the vectors.”
- **PG Flexible** · Azure 측정으로 확인 · halfvec HNSW 16.4 MB, DiskANN PQ 13.5 MB로 감소 ([확인 결과](../results.md#r-dimension))
- **HorizonDB** · 공식 문서 · [H3](../sources.md#src-h3) (2026-12-14) sq_bits로 spherical quantization의 차원당 비트 수를 정합니다.
  > “DiskANN uses spherical quantization (SQ) to reduce memory usage and improve performance.”
  > “sq_bits: Number of bits per dimension for spherical quantization. The default value is 4. Lower values yield higher compression.”
- **HorizonDB** · Azure 측정으로 확인 · DiskANN SQ 4비트 16.1 MB, 정확 검색과 겹친 비율 1.0 ([확인 결과](../results.md#r-dimension))

</details>


---

← [데이터 처리 리전](09-data-residency-region.md) · **다음 단계** → [운영·DR](11-operations-dr.md)

문서 근거 기준일 2026-12-17 · Azure 측정 2026-12-18~2026-12-20 · [읽는 법](../reading.md) · [근거 출처](../sources.md)
