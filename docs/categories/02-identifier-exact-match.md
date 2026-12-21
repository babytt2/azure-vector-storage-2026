<!-- 이 파일은 scripts/build.py 가 data/ 에서 생성합니다. 직접 수정하지 말고 data/ 를 고친 뒤 다시 생성하십시오. -->

# 식별자·정확 일치 — 요건 상세

> 품번과 조항 번호를 구분 기호와 접미사까지 그대로 보존해 정확히 찾는 요건을 다룹니다.

요건 1개를 질문, 서비스별 판정과 확인 방법, 적용 방법과 제약, 근거 원문 순서로 정리했습니다. 기호와 확인 방법은 [읽는 법](../reading.md)에 있습니다.

| ID | 요건 | 결정 단계 | AI Search | PG Flexible | HorizonDB |
|---|---|---|---|---|---|
| [ID-01](#id-01) | 품번·조항 번호의 정확 일치 검색 | G5 | ✅ · [문서+실측](../results.md#r-identifier) | ✅<sup>†</sup> · [문서+실측](../results.md#r-identifier) | ✅<sup>†</sup> · [문서+실측](../results.md#r-identifier) |

<a id="id-01"></a>
## ID-01 · 품번·조항 번호의 정확 일치 검색

**품번 'AB-123/4'를 찾을 때 'AB-123/40'이 섞이거나, '제12조'를 찾을 때 '제12조의2'가 나오면 안 됩니다. 없는 코드는 0건이어야 합니다. 이렇게 정확히 일치하는 결과만 받을 수 있나요?**

결정 단계: [2단계 필수 기능 G5](../decision-tree.md#g5)

> 식별자 조회만으로 충분하다면 새 벡터 인덱스는 필요 없습니다. 비슷한 품번을 대신 반환하면 실패로 판정합니다. 형태소 분석과 벡터 검색은 설명문 검색에만 씁니다.

| 서비스 | 판정 | 확인 방법 | 적용 방법 | 제약 |
|---|---|---|---|---|
| AI Search | ✅ 지원 | [문서+실측](../results.md#r-identifier) | 별도의 id_key 필드에 허용한 대소문자 정규화만 적용하고, eq 필터로 조회합니다. | 내장 normalizer(uppercase, lowercase)가 앞뒤 공백을 제거한다는 설명은 문서에 없습니다. 공백 제거는 수집과 질의 전처리에서 맡습니다.<br>기존 필드의 정규화 설정은 자유롭게 바꿀 수 없어 재색인이 필요합니다. |
| PG Flexible | ✅ 지원<sup>†</sup> | [문서+실측](../results.md#r-identifier) | 식별자를 별도 열에 문자열로 보관하고 SQL '='로 조회합니다. 공백 제거와 대문자화 같은 정규화는 수집과 질의 전처리에 똑같이 적용합니다. | — |
| HorizonDB | ✅ 지원<sup>†</sup> | [문서+실측](../results.md#r-identifier) | PostgreSQL Flexible과 같이 식별자를 별도 열에 보관하고 '='로 조회합니다. | — |

<details><summary>근거 원문</summary>

- **AI Search** · 공식 문서 · [A13](../sources.md#src-a13) (2026-11-17) normalizer는 filterable, facetable, sortable 필드에 적용되는 가벼운 변환이며 uppercase와 lowercase 등을 제공합니다.
  > “In Foundry IQ (Azure AI Search), a normalizer is a component that pre-processes text for keyword matching over fields marked as "filterable", "facetable", or "sortable".”
  > “uppercase | Transforms characters to uppercase.”
  > “A normalizer, which is invoked during indexing and query execution, adds light transformations that smooth out minor differences in text for filter, facet, and sort scenarios.”
- **AI Search** · Azure 측정으로 확인 · normalizer 필드의 eq 비교로 식별자 질의 5개 모두 정답 ([확인 결과](../results.md#r-identifier))
- **PG Flexible** · 설계 해석 · 선택 가이드의 설계입니다. 별도 식별자 필드에서 SQL '='로 값이 정확히 같은지 비교합니다.
- **PG Flexible** · 공식 문서 · [N-IN-01](../sources.md#src-n-in-01) (2026-12-18) B-tree 인덱스는 같음(=) 비교를 처리하므로 정확 일치 조회를 뒷받침합니다.
  > “B-trees can handle equality and range queries on data that can be sorted into some ordering.”
- **PG Flexible** · 공식 문서 · [N-IN-04](../sources.md#src-n-in-04) (2026-01-09) Azure Database for PostgreSQL Flexible Server가 PostgreSQL 커뮤니티 버전을 지원합니다.
  > “The service supports various major community versions of PostgreSQL.”
- **PG Flexible** · Azure 측정으로 확인 · 정규화 열의 '=' 비교로 식별자 질의 5개 모두 정답 ([확인 결과](../results.md#r-identifier))
- **HorizonDB** · 설계 해석 · 선택 가이드의 설계입니다. 검색 엔진이나 DB에 별도 식별자 필드를 두고 값이 정확히 같은지 비교합니다.
- **HorizonDB** · 공식 문서 · [H1](../sources.md#src-h1) (2026-11-30) HorizonDB는 PostgreSQL과 완전히 호환된다고 명시합니다. PostgreSQL의 '=' 비교 동작을 그대로 적용하는 근거입니다.
  > “while retaining full PostgreSQL compatibility so existing applications can easily migrate to Azure HorizonDB.”
- **HorizonDB** · 공식 문서 · [N-HZ-05](../sources.md#src-n-hz-05) (2026-11-19) HorizonDB는 PostgreSQL 호환 데이터베이스 서비스입니다.
  > “Azure HorizonDB is a cloud-native, fully managed, PostgreSQL-compatible database service for mission-critical workloads.”
- **HorizonDB** · Azure 측정으로 확인 · 정규화 열의 '=' 비교로 식별자 질의 5개 모두 정답 ([확인 결과](../results.md#r-identifier))

</details>


---

← [한국어 검색](01-korean-search.md) · **다음 단계** → [권한·보안](03-access-control-security.md)

문서 근거 기준일 2026-12-17 · Azure 측정 2026-12-18~2026-12-20 · [읽는 법](../reading.md) · [근거 출처](../sources.md)
