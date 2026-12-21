<!-- 이 파일은 scripts/build.py 가 data/ 에서 생성합니다. 직접 수정하지 말고 data/ 를 고친 뒤 다시 생성하십시오. -->

# 데이터 처리 리전 — 요건 상세

> 처리 리전을 Korea Central로 제한할 때 서비스와 임베딩, 재정렬, 레이아웃 추출을 쓸 수 있는지 다룹니다.

요건 4개를 질문, 서비스별 판정과 확인 방법, 적용 방법과 제약, 근거 원문 순서로 정리했습니다. 기호와 확인 방법은 [읽는 법](../reading.md)에 있습니다.

| ID | 요건 | 결정 단계 | AI Search | PG Flexible | HorizonDB |
|---|---|---|---|---|---|
| [REG-01](#reg-01) | 임베딩 생성을 Korea Central 리전 배포로 제한 | G2 | ◐ · 문서 | ◐ · 문서 | 🔧 · 문서 |
| [REG-02](#reg-02) | 재정렬(reranker)을 Korea Central에서 처리 | G2 | ◐<sup>†</sup> · 문서 | 🔧<sup>P</sup> · 문서 | 🔧<sup>P</sup> · 문서 |
| [REG-03](#reg-03) | 문서 레이아웃 추출을 Korea Central에서 처리 | G2 | ✅<sup>†</sup> · 문서 | 🔧 · 문서 | 🔧 · 문서 |
| [REG-04](#reg-04) | 서비스 자체를 Korea Central에 배포 | G2 | ✅ · [문서+실측](../results.md#r-setup) | ✅ · [문서+실측](../results.md#r-setup) | ✅ · [문서+실측](../results.md#r-setup) |

![문서 수집에서 검색까지의 처리 경로와 처리 위치](../figures/pipeline.svg)

*그림. 문서 수집에서 검색까지의 처리 경로와 처리 위치* — AI Search는 인덱서와 스킬셋이 레이아웃 추출, 청킹, 임베딩을 처리합니다. PG Flexible과 HorizonDB는 앱이 추출한 뒤 청크와 임베딩을 만들어 적재합니다. 각 단계의 표시는 그 단계를 Korea Central에서 처리하는 요건의 판정입니다. 근거: 공식 문서, Azure 실측. 관련 요건: [REG-03](09-data-residency-region.md#reg-03), [REG-01](09-data-residency-region.md#reg-01), [REG-04](09-data-residency-region.md#reg-04), [REG-02](09-data-residency-region.md#reg-02), [CHK-01](08-chunking.md#chk-01), [CHK-04](08-chunking.md#chk-04).

<a id="reg-01"></a>
## REG-01 · 임베딩 생성을 Korea Central 리전 배포로 제한

**문서 임베딩을 한국 리전 배포에서만 처리해야 합니다. 어떤 모델과 배포 구성이 가능한가요?**

결정 단계: [2단계 필수 기능 G2](../decision-tree.md#g2)

> 계약상 요건이 리전 단위인지 geography 단위인지 먼저 확인합니다. Standard 배포라도 Korea Central 안에서만 처리된다고 단정하지 않습니다. 다른 리전 배포나 글로벌 배포로 자동 전환하지 않습니다.

| 서비스 | 판정 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|---|
| AI Search | ◐ 부분 지원 | 문서 | 통합 벡터화에 Korea Central의 Standard(Regional) text-embedding-3-large 배포를 연결합니다. | Korea Central에서 Standard로 배포할 수 있는 OpenAI 임베딩 모델은 text-embedding-3-large뿐입니다. text-embedding-3-small과 ada-002는 DataZoneStandard와 GlobalStandard로만 제공됩니다.<br>Standard 배포의 처리 위치는 문서마다 서술이 다릅니다. 리전 표는 배포 리전에서 처리한다고 쓰고, 배포 유형 문서는 같은 geography 안의 다른 리전에서도 처리될 수 있다고 씁니다.<br>GlobalStandard는 모든 Azure 리전에서, DataZoneStandard는 APAC 데이터 존 안에서 처리될 수 있습니다. 저장 데이터는 지정한 geography에 남습니다.<br>시험에서 Korea Central 배포를 만들어 호출에 성공했지만, 호출 성공으로 처리 위치를 알 수는 없습니다. 처리 위치는 배포 유형 문서의 설명에 따릅니다. |
| PG Flexible | ◐ 부분 지원 | 문서 | `azure_openai.create_embeddings` 함수로 Korea Central의 Standard text-embedding-3-large 배포를 호출합니다. | 모델 배포 유형의 제약은 AI Search와 같습니다.<br>시험에서 Korea Central 배포를 만들어 호출에 성공했지만, 호출 성공으로 처리 위치를 알 수는 없습니다. 처리 위치는 배포 유형 문서의 설명에 따릅니다. |
| HorizonDB | 🔧 대체 구성 | 문서 | 기본 임베딩 모델인 text-embedding-3-small을 BYOM 등으로 text-embedding-3-large Standard 배포로 바꿉니다. | text-embedding-3-small은 Korea Central에서 Standard 배포를 제공하지 않습니다.<br>모델 배포 유형 문서는 Standard와 Regional Provisioned를 지정한 geography 안에서 처리하며 같은 geography의 리전 사이에서 처리될 수 있다고 쓰고, 모델 리전 표 문서는 배포 리전에서 처리한다고 씁니다. 두 문서의 표현이 다르므로 한 리전 처리가 계약 조건이면 제품팀에 확인합니다. |

<details><summary>근거 원문</summary>

- **AI Search** · 공식 문서 · [M1](../sources.md#src-m1) (2026-10-19) Korea Central의 Standard 임베딩 배포는 text-embedding-3-large만 가능합니다.
  > “For Standard/Regional deployments, Azure OpenAI processes prompts and responses in the region associated with your deployment.”
  > “Model | Version | australiaeast | japaneast | koreacentral | southeastasia | southindia”
  > “text-embedding-3-large | 1 | ✅ | ✅ | ✅ | ✅ | ✅ | text-embedding-3-small | 1 | ✅ | ✅ | - | - | - | text-embedding-ada-002 | 2 | ✅ | ✅ | - | - | ✅”
- **AI Search** · 공식 문서 · [M2](../sources.md#src-m2) (2026-08-12) Global, DataZone, Standard 배포 유형마다 처리 위치가 다릅니다.
  > “Global types: May be processed in any Azure region”
  > “Data Zone types: The service processes data only within the Microsoft-specified data zone (US, EU, or Asia Pacific (APAC)).”
  > “Standard and Regional Provisioned types: Prompts and responses are processed within the customer-specified Azure geography”
- **PG Flexible** · 공식 문서 · [CH-6](../sources.md#src-ch-6) (2026-01-20) `azure_openai.create_embeddings`는 지정한 Azure OpenAI 배포를 호출합니다.
  > “text name of the deployment in Azure OpenAI studio that contains the model.”
  > “Invokes the Azure OpenAI API to create embeddings using the provided deployment over the given input.”
- **PG Flexible** · 공식 문서 · [M1](../sources.md#src-m1) (2026-10-19) Korea Central의 Standard 임베딩 배포는 text-embedding-3-large만 가능합니다.
  > “For Standard/Regional deployments, Azure OpenAI processes prompts and responses in the region associated with your deployment.”
  > “Model | Version | australiaeast | japaneast | koreacentral | southeastasia | southindia”
  > “text-embedding-3-large | 1 | ✅ | ✅ | ✅ | ✅ | ✅ | text-embedding-3-small | 1 | ✅ | ✅ | - | - | - | text-embedding-ada-002 | 2 | ✅ | ✅ | - | - | ✅”
- **HorizonDB** · 공식 문서 · [H6](../sources.md#src-h6) (2026-11-18) AI Model Management의 기본 임베딩 모델은 text-embedding-3-small이며, BYOM으로 다른 모델을 등록할 수 있습니다.
  > “AI Model Management provisions three default AI models, one for each core AI task:”
  > “default-embedding | text-embedding-3-small | Embedding”
  > “In addition to Managed Models, you can register your own Microsoft Foundry models.”
- **HorizonDB** · 공식 문서 · [M1](../sources.md#src-m1) (2026-10-19) text-embedding-3-small은 DataZoneStandard와 GlobalStandard로만 제공됩니다.
  > “Data Zone Standard”
  > “text-embedding-3-small | 1 | ✅ | ✅ | ✅ | ✅ | ✅”
  > “text-embedding-3-small | 1 | ✅ | ✅ | - | - | -”

</details>

<a id="reg-02"></a>
## REG-02 · 재정렬(reranker)을 Korea Central에서 처리

**재정렬 모델 호출도 한국 리전에서만 처리되도록 제한해야 합니다.**

결정 단계: [2단계 필수 기능 G2](../decision-tree.md#g2)

| 서비스 | 판정 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|---|
| AI Search | ◐ 부분 지원<sup>†</sup> | 문서 | 리전 지원 문서에 따르면 Korea Central에서 semantic ranker(의미 기반 재정렬)를 쓸 수 있습니다. 데이터 상주 문서에 따라 질의와 결과는 서비스를 만든 geography 안에서 처리되고, semantic ranking 요청은 서비스 내부 트래픽으로 분류됩니다. 처리 범위 요건이 국내라면 충족합니다. Korea Central 한 리전 안에서 처리해야 한다면 이를 적은 문서가 없어 제품팀 확인이 필요합니다. | Confidential Compute를 켜면 semantic ranker를 사용할 수 없습니다.<br>재정렬 모델이 호스팅되는 리전을 적은 문서는 없고, 데이터는 같은 geography의 다른 리전으로 복제될 수 있습니다. |
| PG Flexible | 🔧 대체 구성<sup>P</sup> | 문서 | `azure_ai.rank`는 기본 cross-encoder 외에 GPT 같은 채팅 모델로도 재정렬할 수 있습니다. Korea Central에 Regional Provisioned 방식으로 배포한 채팅 모델을 연결하면 배포 유형 문서에 따라 국내 geography 안에서 처리됩니다. | `azure_ai`의 AI 함수는 Preview 기능이므로 GA 후 재확인합니다.<br>기본 모델 Cohere-rerank-v3.5의 Korea Central 가용성은 문서에 없고, Cohere-rerank-v4.0은 Korea Central에서 Global Standard로만 제공됩니다.<br>모델 리전 표에서 Korea Central의 Regional Provisioned 제공 모델을 배포 전에 확인합니다. Provisioned 배포는 예약 용량 비용이 듭니다.<br>모델 배포 유형 문서는 Standard와 Regional Provisioned를 지정한 geography 안에서 처리하며 같은 geography의 리전 사이에서 처리될 수 있다고 쓰고, 모델 리전 표 문서는 배포 리전에서 처리한다고 씁니다. 두 문서의 표현이 다르므로 한 리전 처리가 계약 조건이면 제품팀에 확인합니다.<br>채팅 모델 재정렬의 품질은 측정하지 않았습니다. |
| HorizonDB | 🔧 대체 구성<sup>P</sup> | 문서 | `ai.rank`는 채팅 모델로도 재정렬할 수 있습니다. 관리형 기본 모델 대신 Korea Central에 Regional Provisioned로 배포한 채팅 모델을 직접 등록해 쓰면, 배포 유형 문서에 따라 국내 geography 안에서 처리됩니다. | Cohere-rerank-v4.0-fast와 pro는 APAC에 Standard와 DataZoneStandard 배포가 없고, Korea Central에서는 GlobalStandard로만 제공됩니다.<br>Cohere 모델을 Azure가 직접 판매하는지(direct from Azure) Marketplace로 판매하는지는 문서마다 서술이 다릅니다.<br>AI Model Management와 AI 함수는 Preview 기능이므로 GA 후 재확인합니다.<br>관리형 기본 재정렬 모델의 배포 유형과 처리 리전은 문서에 없습니다.<br>모델 리전 표에서 Korea Central의 Regional Provisioned 제공 모델을 배포 전에 확인합니다. Provisioned 배포는 예약 용량 비용이 듭니다.<br>모델 배포 유형 문서는 Standard와 Regional Provisioned를 지정한 geography 안에서 처리하며 같은 geography의 리전 사이에서 처리될 수 있다고 쓰고, 모델 리전 표 문서는 배포 리전에서 처리한다고 씁니다. 두 문서의 표현이 다르므로 한 리전 처리가 계약 조건이면 제품팀에 확인합니다.<br>채팅 모델 재정렬의 품질은 측정하지 않았습니다. |

<details><summary>근거 원문</summary>

- **AI Search** · 공식 문서 · [A10](../sources.md#src-a10) (2026-11-26) Korea Central에서 semantic ranker를 제공하며, Confidential Compute를 켜면 제한됩니다.
  > “Region | AI enrichment | Agentic retrieval | Microsoft Retriever 1 | Auto initial pass | Semantic ranker | Serverless | Availability zones | Query rewrite”
  > “Korea Central | ✅ | ✅ | | ✅ | ✅ | ✅ | ✅ | ✅”
  > “Confidential computing disables or restricts certain features, including agentic retrieval, semantic ranker, query rewrite, and skillset execution.”
- **AI Search** · 공식 문서 · [A-SECBUILTIN](../sources.md#src-a-secbuiltin) (2026-02-24) 데이터는 선택한 지역이 속한 geography 안에서 저장하고 처리하며, semantic ranking 요청은 서비스 내부 트래픽 목록에 있습니다.
  > “Foundry IQ stores and processes your data within that geography, but Microsoft might replicate data to other regions within the same geography for high availability.”
  > “Semantic ranking: Requests made to the models that support semantic ranking.”
- **AI Search** · 공식 문서 · [A4](../sources.md#src-a4) (2026-11-17) semantic ranker는 질의와 결과를 Microsoft가 호스팅하는 언어 이해 모델에 보냅니다. 모델의 호스팅 리전은 적혀 있지 않습니다.
  > “Semantic ranker takes a query and results, then sends them to language understanding models hosted by Microsoft.”
- **AI Search** · 설계 해석 · semantic ranking은 내부 트래픽이고 데이터 상주 문서의 예외(다른 리전의 스토리지 기능, 개체 이름)에 들지 않으므로, 같은 geography 안에서 처리된다고 해석합니다. Korea Central 한 리전으로 한정하는 문장은 없습니다.
- **PG Flexible** · 공식 문서 · [P7](../sources.md#src-p7) (2026-12-16) azure_ai.rank는 cross-encoder와 GPT 모델을 지원하고 기본값은 Cohere-rerank-v3.5입니다. 채팅 모델을 쓰려면 Azure OpenAI에 배포한 모델의 엔드포인트를 설정하고 모델 이름을 지정합니다.
  > “It supports cross-encoder and GPT models.”
  > “It defaults to the cross encoder Cohere-rerank-v3.5.”
  > “To use the .rank() function with chat completion models like gpt-4.1, deploy the desired model on Azure OpenAI, configure the azure_ai extension with the model's endpoint details, and specify the model name when invoking the function.”
- **PG Flexible** · 공식 문서 · [M2](../sources.md#src-m2) (2026-08-12) 배포 유형 문서는 Standard와 Regional Provisioned를 지정한 geography 안에서 처리하고, Global 유형은 어느 리전에서든 처리될 수 있다고 설명합니다.
  > “Standard and Regional Provisioned types: Prompts and responses are processed within the customer-specified Azure geography and might be processed between regions within that geography for operational purposes.”
  > “Global types: May be processed in any Azure region”
- **PG Flexible** · 공식 문서 · [M1](../sources.md#src-m1) (2026-10-19) 모델 리전 표 문서는 Standard와 Regional 배포의 프롬프트와 응답을 배포 리전에서 처리한다고 설명합니다.
  > “For Standard/Regional deployments, Azure OpenAI processes prompts and responses in the region associated with your deployment.”
- **PG Flexible** · 공식 문서 · [M1](../sources.md#src-m1) (2026-10-19) 리전 표의 Global Standard 항목 중 Asia Pacific 표에는 Cohere-rerank-v4.0 fast와 pro가 koreacentral 열에 표시됩니다. 그러나 Global 유형은 어느 리전에서든 처리될 수 있다고 명시되어 있어 Korea Central 처리를 보장하지 않습니다. cohere-rerank-v3.5는 이 표에 없습니다.
  > “Global types: Might be processed in any Azure region where the model is deployed”
  > “Standard/Regional types: Processed in the region associated with your deployment (not available for batch deployments)”
  > “Model Version australiaeast japaneast japanwest koreacentral southeastasia southindia”
- **HorizonDB** · 공식 문서 · [H6](../sources.md#src-h6) (2026-11-18) 기본 재정렬 모델은 Cohere-rerank-v4.0-fast입니다.
  > “AI Model Management provisions three default AI models, one for each core AI task:”
  > “default-reranker | Cohere-rerank-v4.0-fast | Reranking”
- **HorizonDB** · 공식 문서 · [M1](../sources.md#src-m1) (2026-10-19) Korea Central에서는 GlobalStandard로만 제공됩니다.
  > “Model | Version | australiaeast | japaneast | japanwest | koreacentral | southeastasia | southindia”
  > “Cohere-rerank-v4.0-fast | 1 | ✅ | ✅ | ✅ | ✅ | | ✅”
  > “Availability for other Foundry Models sold by Azure”
- **HorizonDB** · 공식 문서 · [H6](../sources.md#src-h6) (2026-11-18) AI Model Management는 Public Preview이며, 관리형 모델 외에 직접 배포한 Foundry 모델을 등록해 쓸 수 있습니다.
  > “AI Model Management is currently in public preview.”
  > “In addition to Managed Models, you can register your own Microsoft Foundry models.”
- **HorizonDB** · 공식 문서 · [N-HZ-01](../sources.md#src-n-hz-01) (2026-12-08) ai.rank는 LLM 기반 재정렬을 위한 채팅 모델과 전용 재정렬 모델을 받으며, 이름에 cohere가 들어간 모델은 Cohere 서버리스 재정렬 API를 씁니다.
  > “Ranking accepts chat models for LLM-based ranking as well as supported dedicated rerankers.”
  > “Model names containing cohere use the Cohere serverless rerank API.”
- **HorizonDB** · 공식 문서 · [M2](../sources.md#src-m2) (2026-08-12) 배포 유형 문서는 Standard와 Regional Provisioned를 지정한 geography 안에서 처리하고, Global 유형은 어느 리전에서든 처리될 수 있다고 설명합니다.
  > “Standard and Regional Provisioned types: Prompts and responses are processed within the customer-specified Azure geography and might be processed between regions within that geography for operational purposes.”
  > “Global types: May be processed in any Azure region”
- **HorizonDB** · 공식 문서 · [M1](../sources.md#src-m1) (2026-10-19) 모델 리전 표 문서는 Standard와 Regional 배포의 프롬프트와 응답을 배포 리전에서 처리한다고 설명합니다.
  > “For Standard/Regional deployments, Azure OpenAI processes prompts and responses in the region associated with your deployment.”
- **HorizonDB** · 공식 문서 · [M-DIRECT](../sources.md#src-m-direct) (2026-12-20) Azure가 직접 판매하는 모델 문서의 Cohere 표에 Cohere-rerank-v4.0-fast가 있습니다.
  > “Cohere models sold by Azure”
  > “Cohere-rerank-v4.0-fast | text classification (rerank) |”
- **HorizonDB** · 공식 문서 · [M-PARTNERS](../sources.md#src-m-partners) (2026-12-20) 파트너 모델 문서는 Cohere 모델 같은 파트너 모델의 배포에 Azure Marketplace가 필요하다고 씁니다.
  > “Foundry Models from partners and community available for deployment (for example, Cohere models) require Azure Marketplace.”

</details>

<a id="reg-03"></a>
## REG-03 · 문서 레이아웃 추출을 Korea Central에서 처리

**PDF의 표와 레이아웃 추출도 한국 리전에서 처리해야 합니다.**

결정 단계: [2단계 필수 기능 G2](../decision-tree.md#g2)

| 서비스 | 판정 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|---|
| AI Search | ✅ 지원<sup>†</sup> | 문서 | 검색 서비스와 Foundry 리소스를 모두 Korea Central에 두고, Document Layout 스킬은 키 기반 연결로 같은 리전 조건을 지킵니다. 내장 스킬 처리는 같은 리전의 내부 리소스로 보내지고, 연결한 리소스에서 처리되는 경우에도 Document Intelligence는 리소스를 만든 리전에서 처리합니다. 보강 캐시, 디버그 세션, 지식 저장소에 쓰는 스토리지도 Korea Central에 둡니다. | Korea Central을 적은 Document Intelligence 정적 리전 표는 찾지 못했습니다. Content Understanding의 지원 리전에는 Korea Central이 없습니다.<br>Entra ID로 과금하면 같은 리전 조건이 없으므로, 리소스를 다른 리전에 두지 않도록 배포 기준을 정합니다.<br>인덱스, 필드, 인덱서 이름은 선택한 리전 밖에서 처리될 수 있으므로 이름에 민감한 정보를 넣지 않습니다.<br>이 가이드의 측정에서 Korea Central의 Document Layout 스킬 실행을 확인했지만, 처리 위치는 측정으로 증명할 수 없습니다. |
| PG Flexible | 🔧 대체 구성 | 문서 | DB에는 레이아웃 추출 기능이 없으므로 앱이 Korea Central에 만든 Document Intelligence 리소스를 호출합니다. 문서에 따르면 입력 데이터는 리소스를 만든 리전에서 처리되고, 임시 저장도 같은 리전의 스토리지에서 이뤄집니다. | 분석 입력과 결과는 분석이 끝난 뒤 24시간 동안 보관되며, 더 일찍 지우려면 삭제 API를 호출합니다.<br>Korea Central을 적은 Document Intelligence 정적 리전 표는 찾지 못했으므로 리소스 생성 가능 여부를 배포 전에 확인합니다. |
| HorizonDB | 🔧 대체 구성 | 문서 | HorizonDB에는 레이아웃 추출 기능이 없고 파이프라인 소스는 테이블입니다. 앱이 Korea Central에 만든 Document Intelligence 리소스로 추출한 결과를 스테이징 테이블에 적재합니다. 문서에 따르면 입력 데이터는 리소스를 만든 리전에서 처리됩니다. | 파이프라인 소스는 HorizonDB 테이블이며, 외부 원본은 스테이징 테이블에 먼저 적재해야 합니다.<br>분석 입력과 결과는 분석이 끝난 뒤 24시간 동안 보관됩니다. |

<details><summary>근거 원문</summary>

- **AI Search** · 공식 문서 · [A-CU](../sources.md#src-a-cu) (2026-12-04) Content Understanding 지원 리전 목록에 Korea Central이 없습니다.
  > “Content Understanding is available in the following regions. All data at rest is stored in the selected region.”
  > “Identifier | Region | australiaeast | Australia East | canadacentral | Canada Central | eastus | East US | eastus2 | East US 2 | japaneast | Japan East”
  > “northeurope | North Europe | southcentralus | South Central US | southeastasia | Southeast Asia | swedencentral | Sweden Central | uksouth | UK South | westeurope | West Europe | westus | West US”
- **AI Search** · 공식 문서 · [N-AS-06](../sources.md#src-n-as-06) (2026-06-05) Document Intelligence는 60개 이상의 Azure 리전 가운데 다수에서 GA로 제공되며, 개별 리전 목록은 제시하지 않습니다.
  > “Document Intelligence is generally available in many of the 60+ Azure global infrastructure regions.”
- **AI Search** · 공식 문서 · [A-LAYOUT](../sources.md#src-a-layout) (2026-12-17) Document Layout 스킬의 지원 리전은 모달리티와 연결 방식에 따라 다릅니다.
  > “Supported regions vary by modality and how the skill connects to the Azure Document Intelligence layout model.”
- **AI Search** · 공식 문서 · [A-LAYOUT](../sources.md#src-a-layout) (2026-12-17) Document Layout 스킬을 쓰려면 Foundry IQ와 Document Intelligence가 모두 지원되는 리전이어야 합니다.
  > “The region must support both Foundry IQ and Azure Document Intelligence.”
- **AI Search** · 공식 문서 · [A-LAYOUT](../sources.md#src-a-layout) (2026-12-17) 키 기반 과금을 쓰는 경우 Foundry IQ 서비스와 Foundry 리소스를 같은 리전에 만들어야 합니다.
  > “Create a Foundry IQ service and Microsoft Foundry resource in the same region.”
- **AI Search** · 공식 문서 · [A-LAYOUT](../sources.md#src-a-layout) (2026-12-17) Document Layout 스킬은 Document Intelligence REST API v4.0(2024-11-30)을 호출합니다.
  > “The Document Layout skill calls v4.0 (2024-11-30) of the Azure Document Intelligence REST API.”
- **AI Search** · 공식 문서 · [A-SECBUILTIN](../sources.md#src-a-secbuiltin) (2026-02-24) 내장 스킬 처리는 같은 리전의 내부 Foundry 리소스로 보내며, 다른 리전의 스토리지에 쓰는 기능을 설정하지 않으면 데이터는 geography 안에 남습니다. 인덱스, 필드, 인덱서 이름은 리전 밖에서 처리될 수 있습니다.
  > “Built-in skills processing: Same-region requests directed to an internally hosted Microsoft Foundry resource used exclusively for built-in skills processing by Foundry IQ.”
  > “Data stays in your geography unless you configure features that write to Azure Storage (enrichment cache, debug sessions, knowledge stores) in a different region.”
  > “Object names (indexes, fields, indexers) might also be processed outside your selected region.”
- **AI Search** · 공식 문서 · [A-ATTACH](../sources.md#src-a-attach) (2026-11-18) 내부 리소스에서 실행되는 스킬은 연결한 Foundry 리소스가 과금만 담당하고 처리는 하지 않습니다.
  > “For skills whose enrichment operations run on Foundry IQ's internally provisioned resources, keyless and key-based connections to the attached Foundry resource handle billing, not enrichment processing.”
- **AI Search** · 공식 문서 · [A-LAYOUT](../sources.md#src-a-layout) (2026-12-17) Document Layout 스킬은 키 기반 과금이면 검색 서비스와 Foundry 리소스를 같은 리전에 만들어야 하고, Entra ID 과금이면 같은 리전 조건이 없습니다.
  > “Create a Foundry IQ service and Microsoft Foundry resource in the same region.”
  > “No same-region requirement.”
- **AI Search** · 공식 문서 · [A-DIPRIV](../sources.md#src-a-dipriv) (2026-07-22) Document Intelligence는 입력 데이터를 리소스를 만든 리전에서 처리하고, 비동기 분석을 위해 같은 리전의 Azure Storage에 임시 저장하며, 분석이 끝난 뒤 24시간 동안 보관합니다.
  > “The incoming data is processed in the same region where the Document Intelligence resource was created.”
  > “the data and extracted results are stored temporarily in Azure Storage in the same region.”
  > “The service stores submitted input data and analyze results for 24 hours after an analysis operation completes.”
- **AI Search** · 설계 해석 · Document Layout이 내부 리소스에서 처리되든(같은 리전) 연결한 Document Intelligence 리소스에서 처리되든(리소스 리전), 검색 서비스와 Foundry 리소스가 모두 Korea Central이면 Korea Central에서 처리된다고 해석합니다.
- **PG Flexible** · 공식 문서 · [A-DIPRIV](../sources.md#src-a-dipriv) (2026-07-22) Document Intelligence는 입력 데이터를 리소스를 만든 리전에서 처리하고, 비동기 분석을 위해 같은 리전의 Azure Storage에 임시 저장하며, 분석이 끝난 뒤 24시간 동안 보관합니다.
  > “The incoming data is processed in the same region where the Document Intelligence resource was created.”
  > “the data and extracted results are stored temporarily in Azure Storage in the same region.”
  > “The service stores submitted input data and analyze results for 24 hours after an analysis operation completes.”
- **HorizonDB** · 공식 문서 · [H1](../sources.md#src-h1) (2026-11-30) Azure HorizonDB의 제공 리전 목록에 Korea Central이 포함됩니다. 이 목록은 서비스 제공 여부만 보여 주며 레이아웃 추출의 처리 위치를 보장하지 않습니다.
  > “Australia East, India South Central, Indonesia Central, Japan East, Korea Central”
- **HorizonDB** · 공식 문서 · [N-HZ-02](../sources.md#src-n-hz-02) (2026-11-11) 파이프라인은 HorizonDB 테이블을 소스로 하며, 외부 콘텐츠는 스테이징 테이블에 먼저 적재해야 합니다. 문서 레이아웃 추출 단계는 없습니다.
  > “Sources are HorizonDB tables.”
  > “To ingest from blob storage or external systems, land the content in a staging table first”
- **HorizonDB** · 공식 문서 · [A-DIPRIV](../sources.md#src-a-dipriv) (2026-07-22) Document Intelligence는 입력 데이터를 리소스를 만든 리전에서 처리하고, 비동기 분석을 위해 같은 리전의 Azure Storage에 임시 저장하며, 분석이 끝난 뒤 24시간 동안 보관합니다.
  > “The incoming data is processed in the same region where the Document Intelligence resource was created.”
  > “the data and extracted results are stored temporarily in Azure Storage in the same region.”
  > “The service stores submitted input data and analyze results for 24 hours after an analysis operation completes.”

</details>

<a id="reg-04"></a>
## REG-04 · 서비스 자체를 Korea Central에 배포

**저장소 서비스가 Korea Central에 있어야 합니다.**

결정 단계: [2단계 필수 기능 G2](../decision-tree.md#g2)

> 후보 서비스들의 Korea South 지원 범위는 확인이 필요합니다. pg_diskann과 azure_ai 확장은 Korea Central에 만든 PG Flexible 시험 서버에서 제공되었지만, 다른 리전에 예외가 있는지는 알 수 없습니다.

| 서비스 | 판정 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|---|
| AI Search | ✅ 지원 | [문서+실측](../results.md#r-setup) | Korea Central에 배포합니다. 리전마다 제공 기능이 다르므로 리전 지원 표를 함께 확인합니다. | — |
| PG Flexible | ✅ 지원 | [문서+실측](../results.md#r-setup) | Korea Central에 배포합니다. | Korea Central 시험 서버에서는 pg_diskann과 azure_ai 확장이 제공되었습니다. 다른 리전에 예외가 있는지는 알 수 없습니다. |
| HorizonDB | ✅ 지원 | [문서+실측](../results.md#r-setup) | Korea Central에 배포합니다. | — |

<details><summary>근거 원문</summary>

- **AI Search** · 공식 문서 · [A10](../sources.md#src-a10) (2026-11-26) 리전 지원 표에 Korea Central이 있습니다.
  > “You can create a Foundry IQ service in any of the following Azure public regions.”
  > “Region | AI enrichment | Agentic retrieval | Microsoft Retriever 1 | Auto initial pass | Semantic ranker | Serverless | Availability zones | Query rewrite”
  > “Korea Central | ✅ | ✅ | | ✅ | ✅ | ✅ | ✅ | ✅”
- **AI Search** · 공식 문서 · [PRICE](../sources.md#src-price) (2026-12-17) Korea Central 가격 항목이 있습니다.
  > “"armRegionName":"koreacentral","location":"KR Central"”
  > “"productName":"Azure AI Search","skuName":"Serverless Storage","serviceName":"Azure Cognitive Search"”
- **AI Search** · Azure 측정으로 확인 · Korea Central에 검색 서비스를 만들어 인덱서와 스킬 실행 ([확인 결과](../results.md#r-setup))
- **PG Flexible** · 공식 문서 · [N-IN-04](../sources.md#src-n-in-04) (2026-01-09) Flexible Server 지원 리전 표에 Korea Central이 컴퓨트 세대 표기와 함께 올라 있습니다.
  > “Korea Central | ✅ (v3/v4/v5/v6) |”
- **PG Flexible** · Azure 측정으로 확인 · Korea Central에 서버를 만들어 확장과 설정 확인 ([확인 결과](../results.md#r-setup))
- **HorizonDB** · 공식 문서 · [H1](../sources.md#src-h1) (2026-11-30) 제공 리전 목록에 Korea Central이 있습니다.
  > “Azure HorizonDB is currently available in the following Azure regions:”
  > “Australia East, India South Central, Indonesia Central, Japan East, Korea Central”
- **HorizonDB** · Azure 측정으로 확인 · Korea Central에 클러스터를 만들어 확장과 설정 확인 ([확인 결과](../results.md#r-setup))

</details>


---

← [청킹·수집](08-chunking.md) · **다음 단계** → [규모·용량](10-scale-capacity.md)

문서 근거 기준일 2026-12-17 · Azure 측정 2026-12-18~2026-12-20 · [읽는 법](../reading.md) · [근거 출처](../sources.md)
