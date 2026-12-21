<!-- 이 파일은 scripts/build.py 가 data/ 에서 생성합니다. 직접 수정하지 말고 data/ 를 고친 뒤 다시 생성하십시오. -->

# 청킹·수집 — 요건 상세

> 관리형 청킹, 토큰 기준 청크 크기, 장문 추출 한도, 표와 레이아웃 보존을 다룹니다.

요건 4개를 질문, 서비스별 판정과 확인 방법, 적용 방법과 제약, 근거 원문 순서로 정리했습니다. 기호와 확인 방법은 [읽는 법](../reading.md)에 있습니다.

| ID | 요건 | 결정 단계 | AI Search | PG Flexible | HorizonDB |
|---|---|---|---|---|---|
| [CHK-01](#chk-01) | 관리형 청킹(문장 경계·토큰 길이·overlap) | G10 | ✅ · 문서 | ◐ · [실측](../results.md#r-chunk-function) | ◐<sup>P</sup> · 문서 |
| [CHK-02](#chk-02) | 한국어 청크 크기를 토큰 기준으로 제어 | G10 | ◐<sup>†</sup> · 문서 | 🔧 · [실측](../results.md#r-chunk-function) | 🔧 · [실측](../results.md#r-chunk-function) |
| [CHK-03](#chk-03) | 장문 문서(수백만 자) 전체를 인덱서로 청킹·임베딩 | G10 | ◐ · 문서 | 🔧<sup>†</sup> · 문서 | ◐<sup>P</sup> · 문서 |
| [CHK-04](#chk-04) | 표·레이아웃을 보존하는 청킹 | G10 | ◐ · [문서+실측](../results.md#r-layout) | 🔧 · [실측](../results.md#r-layout) | 🔧 · [실측](../results.md#r-layout) |

![문서 수집에서 검색까지의 처리 경로와 처리 위치](../figures/pipeline.svg)

*그림. 문서 수집에서 검색까지의 처리 경로와 처리 위치* — AI Search는 인덱서와 스킬셋이 레이아웃 추출, 청킹, 임베딩을 처리합니다. PG Flexible과 HorizonDB는 앱이 추출한 뒤 청크와 임베딩을 만들어 적재합니다. 각 단계의 표시는 그 단계를 Korea Central에서 처리하는 요건의 판정입니다. 근거: 공식 문서, Azure 실측. 관련 요건: [REG-03](09-data-residency-region.md#reg-03), [REG-01](09-data-residency-region.md#reg-01), [REG-04](09-data-residency-region.md#reg-04), [REG-02](09-data-residency-region.md#reg-02), [CHK-01](08-chunking.md#chk-01), [CHK-04](08-chunking.md#chk-04).

<a id="chk-01"></a>
## CHK-01 · 관리형 청킹(문장 경계·토큰 길이·overlap)

**수집 파이프라인에서 한국어 문서를 문장 경계와 토큰 길이에 맞춰 자동으로 청킹할 수 있나요? 시작값은 얼마로 두면 되나요?**

결정 단계: [2단계 필수 기능 G10](../decision-tree.md#g10)

> 공개 실험값은 Ada-002 모델로 잰 값이고 원문에 데이터 언어가 나오지 않으므로, 한국어 데이터로 다시 측정합니다.

| 서비스 | 판정 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|---|
| AI Search | ✅ 지원 | 문서 | Text Split 스킬로 청킹합니다. 문서가 권장하는 시작값은 청크 512토큰에 overlap 25%(128토큰)입니다. `defaultLanguageCode`에는 ko를 지정할 수 있습니다. | 토큰 단위 분할(`unit=azureOpenAITokens`)은 Preview입니다.<br>문자 단위로 자르면 '한국어 청크 크기를 토큰 기준으로 제어' 요건의 한국어 환산을 따릅니다. |
| PG Flexible | ◐ 부분 지원 | [실측](../results.md#r-chunk-function) | 공식 문서의 azure_ai 함수 목록에는 청킹 함수가 없습니다. 그러나 실제 서버에는 `azure_ai.chunk` 함수가 있어, 문장, 문단, 재귀 방식과 겹침(overlap)을 지정해 DB 안에서 청크를 나눴습니다. 크기 단위가 임베딩 토큰이 아니므로 토큰 길이 기준은 앱에서 맞춥니다. | 공식 문서에 없는 함수라 동작과 유지 여부를 보장받을 수 없으므로, 운영에 쓰기 전에 제품팀 확인이 필요합니다.<br>수집, 청킹, 임베딩을 이어서 실행하는 관리형 파이프라인은 아닙니다. |
| HorizonDB | ◐ 부분 지원<sup>P</sup> | 문서 | ai.chunk_step()은 긴 텍스트 열을 서로 겹치는 청크로 나누는 관리형 파이프라인 단계입니다. 크기와 겹침은 `chunk_size`와 `overlap` 인자로 정합니다. 문장 경계나 토큰 단위를 지정하는 옵션은 문서에 나오지 않습니다. | 청킹은 긴 텍스트 열을 겹치는 청크로 나누는 파이프라인 단계입니다.<br>청킹 단계는 동기 AI 함수가 아니라 파이프라인 전용입니다.<br>청킹 방식은 method 인자로 정하며, 기본값은 'recursive'입니다.<br>overlap 기본값은 64입니다.<br>실제 서버에는 공식 함수 목록에 없는 `azure_ai.chunk`도 있었고 PG Flexible과 같은 방식으로 청크를 나눴습니다(확인 결과의 DB 안의 청킹 함수). |

<details><summary>근거 원문</summary>

- **AI Search** · 공식 문서 · [CH-1](../sources.md#src-ch-1) (2026-11-09) 시작값으로 512토큰과 overlap 25%(128토큰)를 권장합니다.
  > “We recommend starting with a chunk size of 512 tokens (approximately 2,000 characters) and an initial overlap of 25%, which equals 128 tokens.”
- **AI Search** · 공식 문서 · [CH-3](../sources.md#src-ch-3) (2026-01-07) Text Split의 defaultLanguageCode는 ko를 지원하고, unit=azureOpenAITokens는 Preview입니다.
  > “One of the following language codes: am, bs, cs, da, de, en, es, et, fr, he, hi, hr, hu, fi, id, is, it, ja, ko, lv, no, nl, pl, pt-PT, pt-BR, ru, sk, sl, sr, sv, tr, ur, zh-Hans.”
  > “unit (preview) | Only applies if textSplitMode is set to pages. Specifies whether to chunk by characters (default) or azureOpenAITokens.”
- **AI Search** · 공개 측정 · [CH-2](../sources.md#src-ch-2) (2023-09) 2023-09에 게시된 Microsoft 실험으로, Ada-002 모델을 썼습니다. Recall@50은 512토큰 청크가 42.4로 1,024토큰의 37.5보다 높았고, 25% overlap을 더하면 43.9였습니다. 문장 경계를 지키면 42.4, 토큰 경계에서 자르면 40.9였습니다. 데이터 언어는 원문에 나오지 않습니다.
  > “Sep 18, 2023”
  > “512 input tokens per vector | 42.4 | 1024 input tokens per vector | 37.5”
  > “512 tokens, break at token boundary | 40.9 | 512 tokens, preserve sentence boundaries | 42.4”
  > “512 tokens with 25% overlapping chunks | 43.9”
- **PG Flexible** · 공식 문서 · [P7](../sources.md#src-p7) (2026-12-16) azure_ai 확장 함수 목록에는 추출과 재정렬 함수 등이 있고, 청킹 함수는 없습니다.
  > “azure_ai.extract(): Extracts structured features or entities from text.”
  > “azure_ai.rank(): Reranks a list of documents based on relevance to a given query.”
- **PG Flexible** · Azure 측정 · 모델 없이 azure_ai.chunk로 한국어 합성 문서를 sentence, paragraph, recursive, token 방식으로 나눴고, overlap을 주면 이웃 청크가 겹쳤습니다. ([확인 결과](../results.md#r-chunk-function))
- **HorizonDB** · 공식 문서 · [N-HZ-02](../sources.md#src-n-hz-02) (2026-11-11) ai.chunk_step은 긴 텍스트를 서로 겹치는 청크로 나누는 파이프라인 전용 단계이며, 동기 호출 방식은 없습니다. 방식, 청크 크기, overlap 인자가 있습니다.
  > “Split a long text column into overlapping chunks.”
  > “No synchronous equivalent”
  > “Pipeline-only step.”
  > “ai.chunk_step(input text, method text DEFAULT 'recursive', chunk_size integer DEFAULT 512,”
  > “overlap integer DEFAULT 64)”

</details>

<a id="chk-02"></a>
## CHK-02 · 한국어 청크 크기를 토큰 기준으로 제어

**문자 수로 청크를 자르면 한국어에서는 토큰 수가 얼마나 되나요? 토큰 기준으로 크기를 정할 수도 있나요?**

결정 단계: [2단계 필수 기능 G10](../decision-tree.md#g10)

| 서비스 | 판정 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|---|
| AI Search | ◐ 부분 지원<sup>†</sup> | 문서 | 토큰 단위 분할(Preview)을 쓰거나, 문자 단위로 자를 때는 한국어의 문자당 토큰 비율로 환산해 크기를 정합니다. | cl100k 토크나이저로 재면 한국어 규정 문장은 토큰당 약 1.0자였고, 영어는 5.2자였습니다.<br>따라서 문자 단위 2,000자가 한국어에서는 약 2,000토큰이 될 수 있습니다.<br>표본이 1개이므로 고객 문서로 다시 계산합니다. |
| PG Flexible | 🔧 대체 구성 | [실측](../results.md#r-chunk-function) | `azure_ai.chunk`의 chunk_size는 문자 수나 cl100k 토큰 수가 아니라 단어 수에 가깝게 동작했습니다. 임베딩 모델의 토큰 수로 크기를 정하려면 앱에서 토크나이저로 토큰을 세어 청크를 만듭니다. | 이 가이드의 한국어 표본에서는 cl100k 기준 약 1자가 1토큰이었으므로, 문자 수로 정한 크기를 토큰 한도로 바로 옮기지 않습니다.<br>정확한 크기 단위는 문서에 없고 측정으로도 확정하지 못했습니다. |
| HorizonDB | 🔧 대체 구성 | [실측](../results.md#r-chunk-function) | ai.chunk_step의 chunk_size 단위는 문서에 없고, 실제 서버에서도 파이프라인 단계 정의만 반환해 단위를 확인할 수 없었습니다. 함께 있는 `azure_ai.chunk` 함수는 단어 수에 가깝게 나눴습니다. 임베딩 토큰 기준이 필요하면 앱에서 토큰을 세어 청크를 만듭니다. | ai.chunk_step은 Preview 기능이므로 GA 후 재확인합니다.<br>azure_ai.chunk는 공식 문서에 없는 함수입니다. |

<details><summary>근거 원문</summary>

- **AI Search** · 공식 문서 · [CH-3](../sources.md#src-ch-3) (2026-01-07) unit=azureOpenAITokens 설정은 Preview입니다.
  > “unit (preview) | Only applies if textSplitMode is set to pages. Specifies whether to chunk by characters (default) or azureOpenAITokens.”
- **AI Search** · 계산 · cl100k로 로컬에서 계산한 값입니다. 한국어 규정 문장은 토큰당 약 1.0자, 영어는 5.2자이며 표본은 1개입니다. Azure에서 실행한 값이 아닙니다.
- **PG Flexible** · Azure 측정 · chunk_size 100에서 청크가 약 78~96단어였지만 326~400자, cl100k 327~400토큰이어서 문자나 임베딩 토큰 단위가 아니었습니다. ([확인 결과](../results.md#r-chunk-function))
- **HorizonDB** · 공식 문서 · [N-HZ-02](../sources.md#src-n-hz-02) (2026-11-11) chunk_size는 정수 인자로만 정의되어 있고, 단위가 토큰인지 문자인지는 설명하지 않습니다.
  > “ai.chunk_step(input text, method text DEFAULT 'recursive', chunk_size integer DEFAULT 512,”
- **HorizonDB** · 공식 문서 · [H-DATAPREP](../sources.md#src-h-dataprep) (2026-11-11) 데이터 준비 문서는 청크 시작 크기를 문자 수로 제시합니다.
  > “A common starting point is 512-2,000 characters.”
- **HorizonDB** · Azure 측정 · azure_ai.chunk의 chunk_size 100에서 청크가 약 78~96단어, 326~400자, cl100k 327~400토큰이었고, ai.chunk_step은 청크를 만들지 않고 단계 정의만 반환했습니다. ([확인 결과](../results.md#r-chunk-function))

</details>

<a id="chk-03"></a>
## CHK-03 · 장문 문서(수백만 자) 전체를 인덱서로 청킹·임베딩

**수백 쪽짜리 사규집 PDF를 한 번에 넣어도 끝까지 청킹과 임베딩이 되나요?**

결정 단계: [2단계 필수 기능 G10](../decision-tree.md#g10)

| 서비스 | 판정 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|---|
| AI Search | ◐ 부분 지원 | 문서 | 티어별 추출 문자 상한 안에서 수집하고, 상한을 넘는 문서는 앱에서 미리 나누거나 티어를 올립니다. 청크 크기는 설계 단계에서 임베딩 스킬 입력 한도인 8,000토큰 안으로 맞춥니다. 넘으면 오류가 납니다. | UTF-16 기준 추출 문자 상한은 Free 256K자, Basic 512K자, S1·L1·L2 4M자, S2 8M자, S3와 Serverless 16M자입니다.<br>파일 크기 한도는 Basic 16 MB, S1 128 MB, S2 이상과 Serverless 256 MB입니다.<br>상한을 넘으면 인덱서는 'Truncated extracted text' 경고를 내고, 잘린 부분은 색인하지 않습니다.<br>이 내용을 다룬 오류·경고 문서는 Free 32,000자, Basic 64,000자로 적어 한도 페이지의 256,000자, 512,000자와 다릅니다.<br>추출, 스킬 입력, 재정렬 입력에는 단계마다 별도 한도가 있습니다.<br>스킬의 입력 한도는 인덱서가 추출한 양보다 작을 수 있습니다.<br>임베딩 스킬은 입력이 8,000토큰을 넘으면 오류를 냅니다.<br>원본 스토리지가 프라이빗이면 인덱서는 shared private link로 읽어야 하며, 이 기능은 사용량에 따라 과금됩니다.<br>스킬셋을 쓰는 인덱서에는 Basic과 S1에서 리전과 생성일 조건이 붙습니다. |
| PG Flexible | 🔧 대체 구성<sup>†</sup> | 문서 | DB가 원본 파일을 직접 수집하지 않으므로, 앱의 수집 파이프라인에서 텍스트를 추출하고 청킹과 임베딩을 한 뒤 적재합니다. 임베딩은 앱에서 호출하거나 `azure_openai.create_embeddings`로 DB 안에서 호출할 수 있습니다. | 임베딩 입력 한도를 넘지 않도록 앱에서 청크 크기를 토큰으로 맞춥니다.<br>수백만 자 문서의 처리 시간과 재시도는 앱에서 설계합니다. |
| HorizonDB | ◐ 부분 지원<sup>P</sup> | 문서 | 파이프라인 청킹은 긴 텍스트 열에 적용되지만, 소스로는 HorizonDB 테이블만 쓸 수 있습니다. Blob 같은 외부 원본은 스테이징 테이블에 먼저 적재해야 하며, 이 제한은 미리 보기 기간의 제한 목록에 있습니다. 원본 PDF를 그대로 넣는 경로는 문서에 없습니다. | 파이프라인 소스는 HorizonDB 테이블입니다.<br>외부 원본은 스테이징 테이블에 먼저 적재해야 합니다.<br>이 제한은 미리 보기 기간의 제한 목록에 있습니다. |

<details><summary>근거 원문</summary>

- **AI Search** · 공식 문서 · [A1](../sources.md#src-a1) (2026-12-11) 티어별 추출 문자 상한과 파일 크기 한도를 정리한 표입니다.
  > “Maximum source-file size, MB 2 4 | 16 | 16 | 128 | 256 | 256 | N/A | 256 | 256 | 256”
  > “Maximum characters extracted from a source file 1 3 4 | 256,000 | 512,000 | 4 mil | 8 mil | 16 mil | N/A | 4 mil | 4 mil | 16 mil”
  > “Optionally, a skillset sends that content to downstream services, where an individual skill's input limit can be smaller than what the indexer extracts.”
- **AI Search** · 공식 문서 · [A-ERRWARN](../sources.md#src-a-errwarn) (2026-11-25) 추출 문자 상한을 넘으면 경고와 함께 텍스트가 잘리고, 잘린 부분은 색인되지 않습니다. 이 문서의 티어별 수치인 Free 32,000자, Basic 64,000자는 한도 페이지와 다릅니다.
  > “Warning: Truncated extracted text to X characters”
  > “This limit depends on the pricing tier: 32,000 characters for Free tier, 64,000 for Basic, 4 million for Standard, 8 million for Standard S2, and 16 million for Standard S3.”
  > “Text that was truncated won't be indexed.”
- **AI Search** · 공식 문서 · [CH-4](../sources.md#src-ch-4) (2026-11-23) 임베딩 스킬은 입력이 8,000토큰을 넘으면 오류를 냅니다.
  > “The maximum size of a text input should be 8,000 tokens. If input exceeds the maximum allowed, the model throws an invalid request error.”
  > “Consider using the Text Split skill if you need data chunking.”
- **AI Search** · 공식 문서 · [A-SPL](../sources.md#src-a-spl) (2026-12-10) shared private link는 사용량에 따라 과금되는 기능입니다. 스킬셋을 쓰는 인덱서의 리전과 생성일 조건은 Basic과 S1에만 적용됩니다.
  > “Shared private link is a premium feature billed by usage.”
  > “For both skillset rows, the region and creation-date requirements apply only to Basic and S1.”
- **PG Flexible** · 공식 문서 · [CH-6](../sources.md#src-ch-6) (2026-01-20) azure_openai.create_embeddings로 DB 안에서 임베딩을 만들 수 있고, 출력 차원을 정하는 dimensions 인자가 있습니다.
  > “integer DEFAULT NULL The number of dimensions the resulting output embeddings should have. Only supported in text-embedding-3 and later models.”
- **PG Flexible** · 설계 해석 · 문서의 azure_ai와 azure_openai 함수는 텍스트 단위 호출이므로, 긴 문서의 수집과 청킹은 앱 파이프라인에서 처리하는 구성이 필요하다고 판단합니다.
- **HorizonDB** · 공식 문서 · [N-HZ-02](../sources.md#src-n-hz-02) (2026-11-11) 긴 문서를 청크 단위로 처리할 수 있다고 설명하지만, 소스는 테이블이어야 하고 외부 원본은 스테이징 테이블을 거쳐야 합니다.
  > “To extract from long documents at chunk granularity instead”
  > “Limitations during preview”
  > “Sources are HorizonDB tables.”
  > “To ingest from blob storage or external systems, land the content in a staging table first”

</details>

<a id="chk-04"></a>
## CHK-04 · 표·레이아웃을 보존하는 청킹

**병합 셀이 있는 표와 머리글 같은 문서 구조를 유지한 채 청킹할 수 있나요?**

결정 단계: [2단계 필수 기능 G10](../decision-tree.md#g10)

> 처리 리전에 제한이 있으면 '문서 레이아웃 추출을 Korea Central에서 처리' 요건을 함께 봅니다.

| 서비스 | 판정 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|---|
| AI Search | ◐ 부분 지원 | [문서+실측](../results.md#r-layout) | Document Layout 스킬로 제목과 표 같은 문서 구조를 마크다운으로 추출하고, 그 구조를 기준으로 청킹할 수 있다는 문서 근거가 있습니다. 그러나 표가 여러 청크로 나뉠 때 청크마다 표 머리글이 남는다는 문서 근거는 없습니다. | Layout 스킬 문서에 적힌 리전 'West Europe 2'는 실제로 없는 이름이어서 다른 문서와 맞지 않습니다.<br>실측에서 레이아웃 모델을 REST로 직접 호출하자 병합 셀과 머리글을 원본대로 반환했습니다.<br>인덱서 경로에서 레이아웃 구역 단위로 청크를 만들면 표 전체와 머리글이 한 청크에 남았습니다.<br>여기에 400자 분할을 덧붙이면 머리글 행은 첫 청크에만 남았습니다.<br>청크마다 머리글을 다시 붙이는 처리는 시험하지 않았습니다. |
| PG Flexible | 🔧 대체 구성 | [실측](../results.md#r-layout) | DB에는 레이아웃 추출 기능이 없으므로, 앱이 Document Intelligence 레이아웃 모델로 표와 머리글을 추출한 뒤 구역 단위로 청크를 만들어 적재합니다. 표를 행 묶음으로 나눌 때는 청크마다 머리글을 다시 붙입니다. | 청크 경계가 표 안에 생기면 머리글이 첫 청크에만 남으므로, 머리글 재부착은 앱에서 처리합니다.<br>DB에 적재한 뒤의 청크 경계와 머리글 재부착은 측정하지 않았습니다. |
| HorizonDB | 🔧 대체 구성 | [실측](../results.md#r-layout) | 청킹 단계는 원본 열과 메타데이터를 유지하지 않고 표 구조 보존 기능도 없습니다. 앱이 Document Intelligence 레이아웃 모델로 표와 머리글을 추출한 뒤 구역 단위로 청크를 만들어 적재하고, 표를 나눌 때는 청크마다 머리글을 다시 붙입니다. | 청킹 단계는 doc_id, chunk_index, chunk_text를 만듭니다.<br>청킹 단계는 원본 열과 기존 메타데이터를 sink에 유지하지 않습니다.<br>doc_id는 생성된 배치 식별자이며 원본 문서 ID가 아닙니다.<br>미리 보기 기간의 doc_id는 배치 안의 행 번호여서 증분 실행 사이에 반복될 수 있으므로, 영구 키로 쓰지 않습니다.<br>DB에 적재한 뒤의 청크 경계와 머리글 재부착은 측정하지 않았습니다. |

<details><summary>근거 원문</summary>

- **AI Search** · 공식 문서 · [A-LAYOUT](../sources.md#src-a-layout) (2026-12-17) Document Layout 스킬은 Document Intelligence의 레이아웃 모델로 문서 구조를 분석해 마크다운이나 텍스트로 출력합니다.
  > “The Document Layout skill uses the layout model from Azure Document Intelligence in Foundry Tools to analyze a document, detect its structure and characteristics, and produce a syntactical representation in Markdown or text format.”
- **AI Search** · 공식 문서 · [A-SCHUNK](../sources.md#src-a-schunk) (2026-12-17) Document Layout 스킬로 문서 구조에 따라 청킹하는 방법을 안내합니다.
  > “Chunk and Vectorize by Document Layout (Document Layout Skill)”
  > “By using the Document Layout skill, you can chunk content based on document structure, capturing headings and chunking the content body based on semantic coherence, such as paragraphs and sentences.”
- **AI Search** · 공급자 발표 · [CS-LICNAV](../sources.md#src-cs-licnav) (2026-11-11) Microsoft 내부 사례로, 머리글과 표를 다시 구성하고 메타데이터를 붙인 뒤 semantic ranker와 필터를 함께 썼습니다.
  > “Each remaining piece was optimized for Azure AI Search-based consumption—headers were updated, tables restructured, and metadata tagged to enhance searchability.”
  > “This included the semantic ranker that improves search relevance by reviewing the content and pulling the most semantically relevant chunks to the top.”
  > “This process was combined with content tagging in Azure OpenAI and filtering in AI Search to better match content to questions.”
- **AI Search** · Azure 측정으로 확인 · Document Layout 스킬이 병합 머리글 보존. 구역 단위 청크에서만 머리글이 모든 행과 함께 남음 ([확인 결과](../results.md#r-layout))
- **PG Flexible** · Azure 측정 · 앱에서 Document Intelligence 레이아웃을 직접 호출하자 병합 셀이 있는 표의 rowSpan, columnSpan, 머리글 셀이 원본대로 나왔습니다. ([확인 결과](../results.md#r-layout))
- **HorizonDB** · 공식 문서 · [N-HZ-02](../sources.md#src-n-hz-02) (2026-11-11) 청크 단계의 출력 열은 doc_id, chunk_index, chunk_text이며, 원본 열과 메타데이터는 유지되지 않습니다.
  > “ai.chunk_step() materializes doc_id, chunk_index, and chunk_text.”
  > “The chunk step also doesn't retain other source columns or preexisting source metadata in the sink.”
  > “doc_id is a generated batch identifier, not the source document ID.”
  > “During preview, doc_id is a batch-local row number, not the source table's primary key, and it can repeat across incremental runs.”
- **HorizonDB** · Azure 측정 · 앱에서 Document Intelligence 레이아웃을 직접 호출하자 병합 셀이 있는 표의 rowSpan, columnSpan, 머리글 셀이 원본대로 나왔습니다. ([확인 결과](../results.md#r-layout))

</details>


---

← [차원·임베딩](07-dimensions-embeddings.md) · **다음 단계** → [데이터 처리 리전](09-data-residency-region.md)

문서 근거 기준일 2026-12-17 · Azure 측정 2026-12-18~2026-12-20 · [읽는 법](../reading.md) · [근거 출처](../sources.md)
