<!-- 이 파일은 scripts/build.py 가 data/ 에서 생성합니다. 직접 수정하지 말고 data/ 를 고친 뒤 다시 생성하십시오. -->

# 확인 결과

Azure에서 측정한 주제마다 최종 결과를 하나씩 정리했습니다. 각 주제는 결론, 조건, 고객 환경에서 확인할 점 순서입니다. 측정의 공통 조건(리전, 기간, 합성 데이터, 측정 위치)은 [읽는 법](reading.md#premises)에 있습니다. '정답 1위'는 질의마다 미리 정해 둔 정답 청크가 검색 결과 첫 번째로 나왔다는 뜻이며, 질의와 정답은 [질의와 정답, 순위를 매긴 방법](#ranking-method)에 있습니다.

| 주제 | AI Search | PG Flexible | HorizonDB |
|---|---|---|---|
| [한국어 키워드 검색](#r-korean) | 한국어 분석기에서 단어 하나만 맞아도 찾는 설정(searchMode any)으로 정답 1위. 모든 단어 일치(searchMode all)나 기본 분석기로는 0건. 벡터 검색은 질의 6개 모두 정답 1위 | 키워드 검색용 한국어 분석 설정이 없음. 공백 기준 키워드 검색은 0건, pg_trgm 글자 유사도는 정답 1위. 벡터 검색은 질의 6개 모두 정답 1위 | 키워드 검색용 한국어 분석 설정이 없음. 공백 기준 BM25는 0건, BM25에 korean 언어를 지정하면 오류. 벡터 검색은 질의 6개 모두 정답 1위 |
| [같은 주제에서 의도가 다른 문서와 재정렬](#r-rerank) | 키워드·하이브리드는 질의 6개 중 5개 정답 1위(1개는 의도가 다른 문서에 밀려 2위). semantic ranker를 더하면 질의 6개 모두 정답 1위 | pg_trgm과 벡터를 합친 하이브리드는 질의 6개 모두 정답 1위. 재정렬은 시험하지 않음 | BM25 단독은 질의 6개 중 4개, BM25와 벡터 하이브리드는 5개가 정답 1위. 재정렬은 시험하지 않음 |
| [사내 동의어](#r-synonym) | 동의어 맵 연결 뒤 검색됨. 인덱스 재생성 불필요 | DB 안에 사용자 동의어 사전 파일을 둘 수 없음. dict_xsyn 확장은 내장 예제 규칙만 사용 가능 | DB 안에 사용자 동의어 사전 파일을 둘 수 없음. dict_xsyn 확장은 허용되지 않음 |
| [품번과 조항 번호](#r-identifier) | 정규화 필터 필드(normalizer)의 정확 일치로 5개 모두 정답. 앞뒤 공백은 앱이 제거 | 정규화한 열의 정확 일치(=)로 5개 모두 정답. 앞부분 일치(LIKE)는 다른 품번이 섞임 | 정규화한 열의 정확 일치(=)로 5개 모두 정답. 앞부분 일치(LIKE)는 다른 품번이 섞임 |
| [권한 필터와 결과 수](#r-filter) | 검색 전 필터(preFilter)는 조건에 맞는 문서가 0.1%여도 10건 모두 정답. 검색 뒤 필터(postFilter)는 평균 0.2건 | 반복 탐색(iterative scan)을 끄면 조건 1%에서 평균 0.5건 미만, 켜면 10건 | 반복 탐색은 PG Flexible과 같음. DiskANN 필터 설정 기본값에서 정확 검색과 겹친 비율 0.72 |
| [DB 안의 행 수준 보안(RLS)](#r-rls) | 측정 대상 아님. 문서상 DB의 행 수준 보안(RLS) 기능 없음 | 앱 계정에서 권한 조건 5개 모두 정답. 테이블 소유자는 FORCE 설정 전까지 RLS가 적용되지 않음 | 앱 계정에서 권한 조건 5개 모두 정답. 테이블 소유자는 FORCE 설정 전까지 RLS가 적용되지 않음 |
| [차원과 압축](#r-dimension) | 3,072차원을 원래 정밀도(float32)로 인덱싱. 원본을 보관하는 기본 설정에서 압축은 벡터 인덱스만 줄임 | 3,072차원은 halfvec이나 PQ 압축으로만 인덱싱. PQ는 정확 검색과 겹친 비율 0.27 | 3,072차원은 halfvec이나 SQ 압축으로만 인덱싱. SQ 4비트는 정확 검색과 겹친 비율 1.0 |
| [동기화와 반영 시점](#r-sync) | 문서를 보낸 뒤 검색 반영까지 중앙값 0.85~0.87초. 늦게 온 구버전을 거르는 버전 비교는 앱이 맡음 | 트랜잭션으로 즉시 반영. 읽기 복제본도 30회 모두 새 값 | 쓰기 노드는 즉시 반영. 읽기 노드는 중앙값 0.14초 뒤 반영 |
| [표와 장문 수집](#r-layout) | 레이아웃 구역 단위 청크는 표와 머리글 유지. 400자로 다시 나누면 첫 청크에만 머리글 | DB에 레이아웃 추출 기능 없음. 앱이 레이아웃 모델로 추출해 적재 | DB에 레이아웃 추출 기능 없음. 앱이 레이아웃 모델로 추출해 적재 |
| [DB 안의 청킹 함수](#r-chunk-function) | 측정 대상 아님. 청킹은 Text Split 스킬로 함 | 문서에 없는 azure_ai.chunk 함수가 동작. 크기 단위는 단어 수에 가까움 | 문서에 없는 azure_ai.chunk 함수가 동작. 파이프라인용 ai.chunk_step은 정의만 반환 |
| [구절과 오타 검색](#r-phrase) | 측정 대상 아님 | 구절 검색은 단어 순서를 지켜 동작. 한 글자 오타는 pg_trgm 글자 유사도로 찾음 | 구절 검색과 pg_trgm은 PG Flexible과 같음. BM25(pg_textsearch)는 구절과 오타를 처리하지 않음 |
| [운영(업그레이드, 정지·시작, Serverless 유휴)](#r-operations) | Serverless에서 요청 없이 12분이 지난 뒤 첫 질의 237~250ms. 네트워크 규칙에 VNet 항목 없음 | 측정하지 않음 | 메이저 버전(17→18) 변경 요청 거부. ARM 작업으로 풀 정지와 시작 가능 |
| [임베딩 배포와 구축 설정](#r-setup) | Korea Central의 Standard 임베딩 배포를 만들어 호출 성공 | 업스트림 PostgreSQL과 같은 SQL 검사 20개 결과 동일. BM25 확장(pg_textsearch)은 사용 불가 | 업스트림 PostgreSQL과 같은 SQL 검사 20개 결과 동일. 파라미터 그룹을 연결해야 확장 사용 가능 |

<a id="ranking-method"></a>
## 질의와 정답, 순위를 매긴 방법

'정답 1위'는 질의마다 미리 정해 둔 정답 청크가 검색 결과의 첫 번째로 나왔다는 뜻입니다.

후보는 가상 사규 청크 12개 중 요청자 권한으로 볼 수 있는 9개입니다. 다른 회사 문서, 인사팀 전용 문서, 이전 버전 문서는 권한 필터로 뺐습니다. 모든 방식에 같은 권한 필터를 걸고 결과는 상위 5건을 받았습니다.

![측정에서 정답 순위를 매긴 방법](figures/measure.svg)

*그림. 측정에서 정답 순위를 매긴 방법* — 가상 사규 청크에 권한 필터를 걸어 후보를 줄이고, 질의마다 방법별 상위 5건에서 미리 정해 둔 정답 청크가 몇 번째인지 비교했습니다. 근거: 이 가이드의 측정 설정, Azure 실측. 관련 요건: [KO-01](categories/01-korean-search.md#ko-01), [HYB-05](categories/05-hybrid-ranking.md#hyb-05), [HYB-03](categories/05-hybrid-ranking.md#hyb-03).

| 질의 유형 | 질의 | 정답 청크 | 헷갈리기 쉬운 문서 |
|---|---|---|---|
| 기준어 | 퇴직연금 중도인출 신청서 | 퇴직연금 중도인출 신청서는 복지센터에 제출합니다. | 퇴직연금 일시금 수령 신청서는 퇴직지원실에 제출합니다.<br>주택대출 중도상환 신청서는 금융지원실에 제출합니다. |
| 띄어쓰기·조사 | 퇴직 연금을 중도 인출하려면 신청서를 어디에 내나요? | 퇴직연금 중도인출 신청서는 복지센터에 제출합니다. | 퇴직연금 일시금 수령 신청서는 퇴직지원실에 제출합니다.<br>주택대출 중도상환 신청서는 금융지원실에 제출합니다. |
| 같은 주제의 다른 의도 | 퇴직연금을 일시금으로 수령하는 신청서는 어디에 내나요? | 퇴직연금 일시금 수령 신청서는 퇴직지원실에 제출합니다. | 퇴직연금 중도인출 신청서는 복지센터에 제출합니다. |
| 기준어 | 출장비 정산 기한 | 출장비 정산 기한은 복귀 후 7일입니다. 영수증을 첨부합니다. | 출장비 사전 승인 기한은 출발 3일 전입니다. |
| 업무 동의어 | 국내여비 정산 기한 | 출장비 정산 기한은 복귀 후 7일입니다. 영수증을 첨부합니다. | 출장비 사전 승인 기한은 출발 3일 전입니다. |
| 의미 재표현 | 출장에서 돌아온 뒤 언제까지 영수증을 내야 하나요? | 출장비 정산 기한은 복귀 후 7일입니다. 영수증을 첨부합니다. | 출장비 사전 승인 기한은 출발 3일 전입니다. |

방식별 순위 기준은 다음과 같습니다.

- **벡터** 질의와 청크 임베딩의 코사인 유사도로 순위를 매겼습니다. Korea Central의 text-embedding-3-large로 만든 1,536차원 벡터를 세 서비스에 똑같이 넣었고, 정확 검색과 HNSW를 모두 시험했습니다.
- **키워드** AI Search와 HorizonDB pg_textsearch는 BM25 점수를 썼습니다. PostgreSQL 전문 검색은 ts_rank 점수를, pg_trgm은 글자 유사도를 썼습니다.
- **하이브리드** 벡터 결과와 키워드 결과의 순위를 RRF로 합쳤습니다. AI Search는 내장 기능을 썼고, PostgreSQL 계열은 SQL에서 각 상위 20건을 1/(60+순위)로 합쳤습니다.
- **semantic ranker** AI Search 하이브리드 결과를 재정렬 모델 점수로 다시 정렬했습니다.

후보가 9개뿐이고 정답마다 헷갈리기 쉬운 문서를 1~2개 넣은 작은 합성 데이터입니다. 따라서 '정답 1위'는 각 방식이 의도대로 순위를 매기는지 보여 줄 뿐, 실제 문서에서의 검색 품질 지표가 아닙니다. 고객 데이터 PoC에서는 질의 수를 늘려 정답이 상위 몇 건 안에 드는 비율 같은 지표로 다시 잽니다. 고객 데이터로 확인할 항목은 [한국어 검색 품질에 영향을 주는 단계 분리](before-adoption.md#poc-ko)에 있습니다.

<a id="r-korean"></a>
## 한국어 키워드 검색

**띄어쓰기나 조사가 달라도 한국어 문서를 찾을 수 있나요?**

**결론** 한국어 텍스트와 임베딩 벡터는 세 서비스 모두 그대로 저장하고 검색할 수 있었고, 벡터 검색은 질의 6개 모두 정답이 1위였습니다. 차이는 키워드 검색에 있었습니다. 띄어쓰기와 조사가 다른 질의를 키워드 검색으로 찾은 것은 AI Search의 한국어 분석기 필드뿐이었습니다. PG Flexible과 HorizonDB에 없는 것은 키워드 검색이 한국어 문장을 단어로 나누는 언어 설정(텍스트 검색 구성)이며, 외부 형태소 분석, pg_trgm 글자 유사도, 벡터 검색 중 하나를 함께 써야 합니다.

- AI Search는 한국어 분석기 필드에서 단어 중 하나만 맞아도 찾는 설정(`searchMode` any)을 쓸 때 정답을 1위로 찾았습니다. 모든 단어가 맞아야 하는 설정(`searchMode` all)이나 기본 분석기로는 결과가 0건이었습니다.
- 두 한국어 분석기는 토큰을 다르게 나눴습니다. `ko.microsoft`는 원형과 분해형을 함께 냈고, `ko.lucene`은 겹치는 두 글자 단위로 나눴습니다.
- '퇴직 연금을 중도 인출하려면 신청서를 어디에 내나요?'처럼 띄어쓰기와 조사가 다른 질의는, PG Flexible과 HorizonDB에서 공백과 문장부호로만 단어를 나누는 simple 구성으로 키워드 검색을 하거나 HorizonDB BM25를 쓰면 '퇴직연금 중도인출 신청서는…' 문서를 찾지 못했습니다. pg_trgm 글자 유사도로는 정답을 1위로 찾았습니다.
- HorizonDB BM25의 언어 설정에 korean을 지정하면 해당 설정이 없다는 오류가 났습니다. 형태소로 미리 나눈 토큰을 simple 구성으로 색인하면 DB가 토큰을 다시 나누지 않았습니다.
- 1,536차원 임베딩으로 벡터 검색을 하자 세 서비스 모두 질의 6개의 정답을 1위로 찾았습니다.

**조건** 청크 12개와 질의 6개, text-embedding-3-large 1,536차원 임베딩입니다. 의미 재표현 질의 하나는 정답과 겹치는 단어가 있어 키워드 검색으로도 찾았습니다.

**고객 환경에서 확인할 점** 고객 문서와 실제 질의로 분석기별 정답 순위를 비교하고, 정답과 겹치는 단어가 없는 질의를 따로 만들어 벡터 검색을 평가합니다.

관련 요건: [KO-01 띄어쓰기·조사가 달라도 같은 문서를 찾는 한국어 키워드 검색](categories/01-korean-search.md#ko-01), [KO-02 기존 분석기(Nori 사전·사용자 사전·품사 규칙)와 같은 토큰열](categories/01-korean-search.md#ko-02)

<a id="r-rerank"></a>
## 같은 주제에서 의도가 다른 문서와 재정렬

**키워드는 겹치지만 의도가 다른 문서를 구분할 수 있나요?**

**결론** 질의 6개 중 1개에서, 단어 단위 키워드 검색과 이를 벡터와 합친 하이브리드는 단어가 많이 겹치지만 의도가 다른 문서를 1위에 두었고, 정답은 2위나 3위였습니다. 벡터 검색만 쓰거나 pg_trgm 글자 유사도를 쓴 검색에서는 정답이 1위였습니다. AI Search에 semantic ranker(의미 기반 재정렬)를 더하자 질의 6개 모두 정답이 1위였습니다.

- 예를 들어 '퇴직연금을 일시금으로 수령하는 신청서는 어디에 내나요?'의 정답은 '퇴직연금 일시금 수령 신청서는 퇴직지원실에 제출합니다.'입니다. '퇴직연금 중도인출 신청서는 복지센터에 제출합니다.'는 의도가 다르지만 '퇴직연금', '신청서', '제출합니다'가 겹칩니다.
- 세 서비스 모두 벡터 검색만 쓰면 질의 6개의 정답이 모두 1위였습니다. AI Search 하이브리드와 HorizonDB의 BM25 하이브리드에서는 키워드 결과가 합쳐지면서 이 질의의 1위가 의도가 다른 문서로 바뀌었습니다.
- AI Search 키워드 검색과 하이브리드는 6개 중 5개가 정답 1위였고, 이 질의만 정답이 2위였습니다. HorizonDB는 BM25 단독 6개 중 4개, BM25와 벡터 하이브리드 5개가 정답 1위였습니다.
- semantic ranker는 결과에서 문서를 빼지 않고 순서만 바꿉니다. 재정렬 뒤 이 질의의 정답은 1위가 되었고, 중도인출 문서는 2위로 남았습니다.
- PostgreSQL 계열에서 pg_trgm과 벡터를 합친 하이브리드는 질의 6개 모두 정답이 1위였습니다.
- PostgreSQL 계열의 재정렬 함수는 시험하지 않았습니다.

**조건** 청크 12개와 질의 6개, semantic ranker 무료 플랜입니다.

**고객 환경에서 확인할 점** 고객 질의 중 키워드가 겹치는 다른 의도의 질의를 모아 재정렬 전후 순위를 비교하고, 재정렬 전 후보에 정답이 들어 있는지도 잽니다.

![하이브리드 검색에서 두 순위를 합치는 방식](figures/hybrid.svg)

*그림. 하이브리드 검색에서 두 순위를 합치는 방식* — 질의는 키워드 경로와 벡터 경로로 나뉘고, 두 순위 목록을 RRF로 합친 뒤 필요하면 재정렬합니다. HYB-05는 두 경로를 한 저장소에서 합칠 수 있는지를, HYB-01은 키워드 순위를 BM25로 매기는지를 봅니다. 근거: 공식 문서, Azure 실측, 이 가이드의 측정 설정. 관련 요건: [HYB-05](categories/05-hybrid-ranking.md#hyb-05), [HYB-01](categories/05-hybrid-ranking.md#hyb-01), [HYB-03](categories/05-hybrid-ranking.md#hyb-03), [KO-01](categories/01-korean-search.md#ko-01).

관련 요건: [HYB-05 같은 저장소 안에서 키워드와 벡터 하이브리드 검색](categories/05-hybrid-ranking.md#hyb-05), [HYB-03 관리형 재정렬(reranker)로 상위 결과 순위 개선](categories/05-hybrid-ranking.md#hyb-03), [HYB-01 같은 저장소 안에서 BM25로 키워드 순위를 매기는 하이브리드 검색](categories/05-hybrid-ranking.md#hyb-01)

<a id="r-synonym"></a>
## 사내 동의어

**'국내여비'와 '출장비' 같은 사내 동의어를 검색에 적용할 수 있나요?**

**결론** AI Search는 동의어 맵을 연결하자 '국내여비'로 '출장비'만 있는 문서를 찾았고, 인덱스를 다시 만들 필요가 없었습니다. PG Flexible과 HorizonDB는 사용자 동의어 사전 파일을 둘 수 없어 앱에서 질의를 확장해야 합니다.

- 동의어 맵을 연결하기 전에는 '국내여비' 한 단어 질의가 0건이었습니다.
- PG Flexible은 dict_xsyn 확장을 만들 수 있었지만 내장 예제 규칙만 쓸 수 있었습니다. HorizonDB는 dict_xsyn을 허용하지 않았습니다.
- 두 PostgreSQL 계열 서비스 모두 synonym과 thesaurus 사전은 파일이 없다는 오류로 만들 수 없었습니다.

**조건** 동의어 한 쌍과 청크 12개입니다.

**고객 환경에서 확인할 점** 동의어 목록을 정하고, 동의어가 다른 의도의 문서까지 끌어오는지 재정렬과 함께 확인합니다.

관련 요건: [KO-03 사내 업무 동의어 적용](categories/01-korean-search.md#ko-03)

<a id="r-identifier"></a>
## 품번과 조항 번호

**품번 'AB-123/4'나 '제12조의2'를 정확히 찾을 수 있나요?**

**결론** 세 서비스 모두 정규화한 값을 정확 일치로 비교하면 품번과 조항 번호 질의 5개를 모두 맞혔습니다. 앞뒤 공백 제거는 앱이 맡아야 했습니다.

- AI Search 분석기는 'AB-123/4'를 여러 토큰으로 나눴습니다. 그래서 식별자는 전문 검색 필드가 아니라 normalizer를 둔 필터 필드에 저장합니다.
- AI Search normalizer는 앞뒤 공백을 지우지 않아, 공백을 남긴 질의는 0건이었습니다.
- PostgreSQL 계열에서 접두 LIKE 검색은 다른 품번이 섞였습니다.

**조건** 식별자 질의 5개와 청크 12개입니다.

**고객 환경에서 확인할 점** 고객 식별자 규칙(대소문자, 하이픈, 공백, 전각 문자)을 정리해 정규화 함수 하나로 문서와 질의에 똑같이 적용합니다.

관련 요건: [ID-01 품번·조항 번호의 정확 일치 검색](categories/02-identifier-exact-match.md#id-01)

<a id="r-filter"></a>
## 권한 필터와 결과 수

**권한 조건에 맞는 문서가 전체의 1% 이하여도 정확한 상위 10건을 받을 수 있나요?**

**결론** 권한 필터를 넣은 검색에서는 세 서비스 모두 권한 밖 문서가 한 건도 나오지 않았습니다. 조건에 맞는 문서가 적을 때 요청한 건수를 채우는지는 검색 방식에 따라 달랐습니다.

- AI Search에서 preFilter(검색 전에 필터 적용)는 조건에 맞는 문서가 0.1%일 때도 7회 모두 10건을 반환했고, 정확한 상위 10건과 같았습니다. postFilter(검색 뒤에 필터 적용)는 평균 0.2건만 반환했습니다.
- PG Flexible과 HorizonDB는 반복 탐색을 끄면 조건에 맞는 문서가 1%일 때 평균 0.4~0.45건만 반환했습니다.
- 반복 탐색을 켜면 10건을 채웠습니다. 다만 strict_order는 조건에 맞는 문서가 10%일 때 정확 검색 결과와 겹친 비율이 0.53~0.58로 낮았고, relaxed_order는 0.79~0.82였습니다.
- HorizonDB DiskANN은 `diskann.enable_filter_hook` 기본값(on)에서 1% 조건의 겹친 비율이 0.72였고, 설정을 끄거나 조인 조건으로 걸면 0.995였습니다.
- 필터를 빼면 벡터 검색은 질의 6개 모두에서 권한 밖 문서를 상위 5건 안에 가져왔습니다.

**조건** 64차원 합성 벡터 2만 건과 질의 20개, 상위 10건 요청입니다. AI Search는 S1과 HNSW 기본값에서 같은 질의를 7번 보냈습니다.

**고객 환경에서 확인할 점** 고객의 실제 권한 분포에서 조건에 맞는 문서 비율을 재고, 요청 건수를 채웠는지와 정확 검색 결과와 겹친 비율을 따로 측정합니다. 결과가 모자라면 정확 검색으로 다시 묻게 합니다.

![권한 필터와 벡터 탐색의 순서](figures/filter.svg)

*그림. 권한 필터와 벡터 탐색의 순서* — 조건에 맞는 문서가 적을 때 결과 수는 필터를 벡터 탐색 앞에 두는지, 뒤에 두는지, 모자라면 더 탐색하는지에 따라 달라집니다. 근거: 공식 문서, Azure 실측. 관련 요건: [ALG-05](categories/06-vector-algorithms-filters.md#alg-05), [ALG-06](categories/06-vector-algorithms-filters.md#alg-06), [SEC-04](categories/03-access-control-security.md#sec-04).

관련 요건: [SEC-04 앱 보안 필터(그룹 문자열 필터)로 권한 제한](categories/03-access-control-security.md#sec-04), [ALG-05 조건에 맞는 문서가 0.1~1%인 필터에서 k건 확보](categories/06-vector-algorithms-filters.md#alg-05), [ALG-01 정확 검색(전수, exact kNN)](categories/06-vector-algorithms-filters.md#alg-01), [ALG-02 HNSW 인덱스 지정](categories/06-vector-algorithms-filters.md#alg-02)

그림과 표는 [site/index.html](../site/index.html#v-prefilter)에 있습니다.

<a id="r-rls"></a>
## DB 안의 행 수준 보안(RLS)

**DB 안에서 행 단위 권한을 강제하면서 벡터 검색을 할 수 있나요?**

**결론** PG Flexible과 HorizonDB 모두 RLS를 건 테이블에서 DiskANN으로 검색해 요청자 조건 5개의 정답을 반환했습니다. 권한 정보는 앱이 바꿀 수 없는 접속 역할로 넘겨야 했습니다.

- 테이블 소유자에게는 FORCE ROW LEVEL SECURITY를 설정하기 전까지 정책이 적용되지 않았습니다.
- 앱 계정이 세션 변수의 그룹 값을 바꾸자 세션 변수로 권한을 정하는 정책에서는 인사팀 전용 문서가 보였습니다. 접속 역할을 권한 표와 대조하는 정책에서는 보이지 않았습니다.
- 커밋과 롤백 결과는 기대대로 보였습니다.
- 실행 계획만으로는 RLS 조건이 인덱스 탐색 중에 평가되는지 알 수 없었습니다.
- AI Search는 검색 사본이라 DB의 RLS와 트랜잭션이 없으며, 이 주제는 측정하지 않았습니다.

**조건** 6행 표본 테이블, 테이블 소유자가 아닌 앱 계정, PostgreSQL 17과 18입니다.

**고객 환경에서 확인할 점** 조건에 맞는 문서가 적은 RLS에서 결과가 모자라지 않는지 고객 규모로 측정합니다.

관련 요건: [SEC-03 트랜잭션·행 수준 보안(RLS)을 벡터 검색과 같은 DB에서 적용](categories/03-access-control-security.md#sec-03), [ALG-06 조인·RLS 권한 조건을 벡터 탐색 중에 처리](categories/06-vector-algorithms-filters.md#alg-06)

<a id="r-dimension"></a>
## 차원과 압축

**3,072차원 임베딩을 그대로 인덱싱할 수 있나요? 압축하면 얼마나 줄고 무엇을 잃나요?**

**결론** AI Search는 3,072차원 float32 필드를 그대로 인덱싱했고, PostgreSQL 계열은 압축해야 3,072차원 인덱스를 만들 수 있었습니다. 압축 방식에 따라 정확 검색과 겹친 비율이 크게 달랐습니다.

- PG Flexible과 HorizonDB는 3,072차원 vector 열에 HNSW와 압축 없는 DiskANN을 만들 때 2,000차원 한도 오류가 났습니다. halfvec HNSW, PG Flexible의 DiskANN PQ, HorizonDB의 DiskANN SQ는 만들어졌습니다.
- AI Search 벡터 인덱스는 압축 없음 24.8 MB, int8 6.4 MB, 이진 1.0 MB였습니다. 원본을 보관하는 기본 설정이라 인덱스 전체 저장량은 57~63 MB로 줄지 않았습니다.
- PG Flexible DiskANN PQ는 13.5 MB로 줄었지만 정확 검색과 겹친 비율이 0.27이었습니다. halfvec HNSW 16.4 MB와 HorizonDB SQ 4비트 16.1 MB는 1.0이었습니다.
- AI Search에서 원본을 버리는 `discardOriginals` 필드는 정확 검색(exhaustive) 질의가 400 오류로 거부됐습니다.

**조건** 3,072차원 생성 확인은 합성 벡터 200개(AI Search)와 60행(PostgreSQL 계열)으로 했습니다. 크기 비교는 1,536차원 군집형 합성 벡터 4,000개와 질의 20개로 했습니다.

**고객 환경에서 확인할 점** 고객 임베딩으로 압축 방식별 재현율과 재정렬 효과를 측정하고, 원본 보관 설정에 따른 전체 저장량을 함께 계산합니다.

관련 요건: [DIM-01 3,072차원 벡터 인덱싱(정밀도 변경 허용)](categories/07-dimensions-embeddings.md#dim-01), [DIM-02 3,072차원 + 원본 float32 정밀도 인덱스 필수](categories/07-dimensions-embeddings.md#dim-02), [CAP-03 벡터 압축(양자화)으로 저장량 절감](categories/10-scale-capacity.md#cap-03), [ALG-04 DiskANN 알고리즘 지정(메모리 예산 내 대용량)](categories/06-vector-algorithms-filters.md#alg-04)

<a id="r-sync"></a>
## 동기화와 반영 시점

**원본 문서가 바뀌거나 지워지면 검색 결과에 얼마나 빨리, 정확하게 반영되나요?**

**결론** 검색 결과를 원본과 맞추는 일은 동기화 코드의 버전 비교와 삭제 대상 계산에 달려 있었습니다. AI Search는 푸시 뒤 검색 반영까지 중앙값 0.85~0.87초였고, HorizonDB 읽기 노드는 커밋 직후 잠시 이전 값을 반환했습니다.

- AI Search에 앱이 버전을 비교하고 지울 청크를 계산해 보내면 청크 축소, 늦은 재전송, 권한 회수, 삭제가 모두 기대대로 반영됐습니다. 서비스는 버전을 비교하지 않아 늦게 보낸 구버전이 그대로 남았습니다.
- AI Search 배치에서 문서 하나가 실패하면 HTTP 207과 함께 나머지는 반영됐고, 실패한 항목만 다시 보내 맞출 수 있었습니다.
- AI Search에서 `stored:false` 벡터 필드를 둔 문서의 acl만 부분 갱신하자 그 문서가 오류 없이 벡터 검색 결과에서 빠졌습니다.
- HorizonDB 읽기 노드는 커밋 직후 읽은 30회 모두 이전 값이었고, 새 값은 중앙값 0.14초 뒤 보였습니다. PG Flexible 읽기 복제본은 30회 모두 바로 새 값을 반환했습니다.
- PG Flexible과 HorizonDB에서 메타데이터만 다섯 번 고쳐도 벡터가 저장된 TOAST 크기는 그대로였습니다.

**조건** 부하 없는 단일 클라이언트가 문서를 한 건씩 보내고 0.1초 간격으로 조회했습니다. 부분 갱신은 2,000행×1,536차원 표로 확인했습니다.

**고객 환경에서 확인할 점** 권한 회수 직후의 노출을 허용하지 않는다면 결과를 반환하기 전에 원장에서 최신 권한을 확인하고, 부하 상태의 반영 지연을 따로 잽니다.

![원본 DB의 변경이 검색 결과에 보이는 시점](figures/sync.svg)

*그림. 원본 DB의 변경이 검색 결과에 보이는 시점* — AI Search는 원본 DB와 별도인 검색 사본이라 인덱서나 앱 푸시가 반영해야 검색됩니다. PG Flexible과 HorizonDB는 원문, 청크, 권한, 벡터를 한 트랜잭션으로 커밋하면 쓰기 노드에서 바로 검색됩니다. 읽기 복제본이나 읽기 노드에서 조회하면 권한 회수나 삭제 직후 잠시 이전 상태가 보일 수 있습니다. 근거: 공식 문서, Azure 실측. 관련 요건: [SYNC-01](categories/04-freshness-sync.md#sync-01), [SYNC-02](categories/04-freshness-sync.md#sync-02), [SYNC-03](categories/04-freshness-sync.md#sync-03).

관련 요건: [SYNC-01 원본 커밋을 즉시 검색 결과에 반영](categories/04-freshness-sync.md#sync-01), [SYNC-02 검색 사본 갱신 전에도 권한 회수 즉시 적용](categories/04-freshness-sync.md#sync-02), [SYNC-03 청크 수 감소·원본 삭제 시 구버전 청크 잔존 0건](categories/04-freshness-sync.md#sync-03), [SYNC-04 메타데이터만 자주 부분 갱신하면서 벡터 비저장(stored:false)으로 디스크 절감](categories/04-freshness-sync.md#sync-04), [OPS-04 읽기 확장(읽기 노드·복제본 추가)](categories/11-operations-dr.md#ops-04)

<a id="r-layout"></a>
## 표와 장문 수집

**병합 셀이 있는 표를 청크로 나눠도 머리글이 유지되나요?**

**결론** Korea Central의 레이아웃 모델과 AI Search의 Document Layout 스킬은 병합 셀과 표 머리글을 원본대로 추출했습니다. 머리글은 표가 한 청크에 들어갈 때만 온전히 남았습니다.

- 레이아웃 구역 단위로 청크를 만들면 32행 표 전체가 머리글과 함께 한 청크에 들어갔습니다. 구역을 400자로 다시 나누면 청크 9개 중 첫 청크에만 머리글이 남았고, 경계 8곳이 모두 표 행 중간이었습니다.
- 스토리지 공용 접근을 막는 정책이 있어도 원본은 VNet 안에서 사설 엔드포인트로 올리고, 인덱서는 공유 사설 링크로 읽게 하면 수집을 실행할 수 있었습니다.
- PostgreSQL 계열에는 레이아웃 추출 기능이 없으므로 앱이 같은 레이아웃 모델로 표를 추출한 뒤 적재합니다.
- 장문 문서의 추출 상한과 여러 쪽에 걸친 표는 시험하지 않았습니다.

**조건** 1쪽짜리 합성 PDF 2개(5행×5열 표, 32행×5열 표), prebuilt-layout, AI Search S1 인덱서입니다.

**고객 환경에서 확인할 점** 고객 문서의 여러 쪽에 걸친 표와 스캔 문서로 같은 비교를 하고, 표를 나눌 때 청크마다 머리글을 다시 붙이는 처리를 시험합니다.

![문서 수집에서 검색까지의 처리 경로와 처리 위치](figures/pipeline.svg)

*그림. 문서 수집에서 검색까지의 처리 경로와 처리 위치* — AI Search는 인덱서와 스킬셋이 레이아웃 추출, 청킹, 임베딩을 처리합니다. PG Flexible과 HorizonDB는 앱이 추출한 뒤 청크와 임베딩을 만들어 적재합니다. 각 단계의 표시는 그 단계를 Korea Central에서 처리하는 요건의 판정입니다. 근거: 공식 문서, Azure 실측. 관련 요건: [REG-03](categories/09-data-residency-region.md#reg-03), [REG-01](categories/09-data-residency-region.md#reg-01), [REG-04](categories/09-data-residency-region.md#reg-04), [REG-02](categories/09-data-residency-region.md#reg-02), [CHK-01](categories/08-chunking.md#chk-01), [CHK-04](categories/08-chunking.md#chk-04).

관련 요건: [CHK-04 표·레이아웃을 보존하는 청킹](categories/08-chunking.md#chk-04), [CHK-03 장문 문서(수백만 자) 전체를 인덱서로 청킹·임베딩](categories/08-chunking.md#chk-03)

그림과 표는 [site/index.html](../site/index.html#v-table)에 있습니다.

<a id="r-chunk-function"></a>
## DB 안의 청킹 함수

**PostgreSQL 계열 DB 안에서 청크를 나눌 수 있나요?**

**결론** PG Flexible과 HorizonDB의 azure_ai 확장에는 공식 문서에 없는 `azure_ai.chunk` 함수가 있었고, 모델 없이 DB 안에서 청크를 나눴습니다. 크기 단위는 문자나 임베딩 토큰이 아니라 단어 수에 가까웠습니다.

- 방식은 recursive, sentence, token, paragraph 네 가지였고, overlap을 주면 이웃 청크가 약 18~19단어 겹쳤습니다.
- chunk_size 100으로 883자 한국어 문서를 나누자 청크 3개가 나왔고, 청크마다 약 78~96단어, 326~400자였습니다.
- HorizonDB의 `ai.chunk_step`은 파이프라인 단계 정의만 반환하고 청크를 만들지 않았습니다. PG Flexible에서는 지원하지 않는다는 오류가 났습니다.

**조건** 883자 한국어 합성 문서 1개, azure_ai 2.5.6(PG Flexible)과 2.5.7(HorizonDB)입니다.

**고객 환경에서 확인할 점** 운영에 쓰기 전에 제품팀에 지원 여부와 크기 단위를 확인하고, 임베딩 토큰 한도는 앱에서 토큰을 세어 맞춥니다.

관련 요건: [CHK-01 관리형 청킹(문장 경계·토큰 길이·overlap)](categories/08-chunking.md#chk-01), [CHK-02 한국어 청크 크기를 토큰 기준으로 제어](categories/08-chunking.md#chk-02)

<a id="r-phrase"></a>
## 구절과 오타 검색

**정확한 구절 검색과 오타를 허용하는 검색을 쓸 수 있나요?**

**결론** PG Flexible과 HorizonDB에서 PostgreSQL 기본 전문 검색의 구절 질의는 어순을 지켜 동작했고, 한 글자 오타는 pg_trgm으로 찾았습니다. HorizonDB의 pg_textsearch BM25는 구절과 오타를 처리하지 않았습니다.

- 구절 질의는 '퇴직연금 중도인출'로 문서 4건을 찾았고, 어순을 뒤집으면 0건이었습니다.
- '퇴직연굼'처럼 한 글자가 틀린 질의는 전문 검색에서 0건이었고, pg_trgm 유사도로는 정답이 상위 3건 안에 들었습니다.
- 품번 오타 'AB-123/4O'는 'AB-123/4'와 'AB-123/40'을 같은 유사도로 반환해 둘을 구분하지 못했습니다.
- pg_textsearch는 따옴표 구절과 어순을 뒤집은 질의에 같은 순위를 반환했고, 오타 질의는 0건이었습니다.

**조건** 청크 12개, PostgreSQL 17입니다.

**고객 환경에서 확인할 점** 품번처럼 한 글자 차이가 다른 대상을 뜻하는 값은 오타 허용이 아니라 정규화한 값의 정확 일치로 찾습니다.

관련 요건: [HYB-04 구절(phrase)·퍼지(오타) 검색](categories/05-hybrid-ranking.md#hyb-04)

<a id="r-operations"></a>
## 운영(업그레이드, 정지·시작, Serverless 유휴)

**메이저 버전 업그레이드, 유휴 시간 정지, 유휴 뒤 첫 응답은 어떤가요?**

**결론** HorizonDB의 PostgreSQL 메이저 버전은 바꿀 수 없었고, 풀은 ARM 작업으로 정지하고 다시 시작할 수 있었습니다. AI Search Serverless는 12분 유휴 뒤에도 첫 질의가 평소 범위 안에서 응답했습니다.

- HorizonDB PG17 클러스터를 18로 바꾸는 요청은 변경할 수 없는 속성이라는 오류로 거부됐습니다.
- HorizonDB CLI에는 정지·시작 명령이 없었습니다. ARM 작업으로는 정지 요청 뒤 약 3분 40초에 정지되고, 시작 요청 뒤 약 4분 20초에 준비 상태가 됐습니다. 공급자 작업 목록에는 풀의 정지, 시작, 재시작만 있었고 자동 확장이나 자동 일시중지 작업은 없었습니다. 문서는 풀을 정지하면 컴퓨트 요금이 없다고 씁니다.
- AI Search Serverless에서 마지막 요청 12분 뒤 보낸 첫 질의는 237밀리초와 250밀리초였고, 연속 질의 중앙값은 170밀리초였습니다.
- AI Search 서비스를 만드는 CLI 인자와 서비스의 네트워크 규칙에는 VNet이나 서브넷 설정이 없었습니다.

**조건** HorizonDB 2 vCore 노드 1개, Azure CLI 2.94.1과 API 2026-10-01-preview입니다. AI Search Serverless는 문서 12개 인덱스로 시험했습니다.

**고객 환경에서 확인할 점** HorizonDB 풀의 정지와 시작에는 각각 약 4분이 걸리므로 업무 시작 전에 미리 시작하도록 예약하고, 큰 벡터 인덱스에서 Serverless의 유휴 뒤 첫 질의 지연을 측정합니다.

관련 요건: [OPS-05 메이저 버전 in-place 업그레이드](categories/11-operations-dr.md#ops-05), [OPS-06 유휴 시간 비용 최소화(자동 정지·재개)](categories/11-operations-dr.md#ops-06), [OPS-07 VNet 주입·내장 연결 풀러(PgBouncer)](categories/11-operations-dr.md#ops-07), [AWS-04 Aurora Serverless의 ACU 자동 조정과 0 ACU 자동 일시중지를 그대로 유지](categories/13-aws-migration.md#aws-04), [CAP-02 테넌트별 작은 인덱스에 간헐적 질의(서버리스)](categories/10-scale-capacity.md#cap-02)

<a id="r-setup"></a>
## 임베딩 배포와 구축 설정

**구축할 때 미리 알아야 할 배포와 설정이 있나요?**

**결론** Korea Central에 text-embedding-3-large Standard(Regional) 배포를 만들어 1,536차원 임베딩을 받았습니다. PG Flexible은 BM25 확장 pg_textsearch를 쓸 수 없었고, HorizonDB는 확장을 쓰기 전에 전용 파라미터 그룹을 연결해야 했습니다.

- PG Flexible은 사용 가능한 확장 목록에 pg_textsearch 1.5.1이 보였지만 `azure.extensions` 허용 값에 없어 PG17과 PG18 모두 만들 수 없었습니다.
- HorizonDB는 기본 상태에서 vector 확장도 허용 목록에 없었습니다. 파라미터 그룹에 확장 허용과 pg_textsearch 사전 로드를 넣어 연결하자 확장과 BM25가 동작했습니다.
- HorizonDB 접속 주소는 클러스터 조회 응답이 아니라 엔드포인트 하위 리소스에서 얻었습니다.
- PG Flexible과 HorizonDB의 PostgreSQL 17에서, 업스트림 PostgreSQL 17.6과 pgvector 0.8.7로 만든 같은 SQL 검사 20개를 실행했고 결과가 모두 같았습니다. 소유자가 아닌 앱 역할의 RLS, FORCE 설정 전 소유자 예외, 커밋과 롤백, HNSW 반복 탐색이 들어 있습니다.
- 두 PostgreSQL 계열 서비스 모두 `hnsw.iterative_scan` 기본값이 off였습니다. DiskANN의 `l_value_ib`는 지정하지 않으면 실제 값을 확인할 수 없었습니다.
- AI Search REST API는 기능 문서가 GA로 표기한 2026-10-01 버전으로 호출됐습니다.

**조건** Korea Central, text-embedding-3-large Standard 배포 용량 10, PG Flexible 17과 18, HorizonDB PG17입니다.

**고객 환경에서 확인할 점** 처리 위치는 호출 성공으로 증명할 수 없으므로 배포 유형 문서로 판단하고, 고객 구독에서 모델 배포 가능 여부와 확장 허용 값을 먼저 확인합니다.

관련 요건: [REG-01 임베딩 생성을 Korea Central 리전 배포로 제한](categories/09-data-residency-region.md#reg-01), [REG-04 서비스 자체를 Korea Central에 배포](categories/09-data-residency-region.md#reg-04), [HYB-01 같은 저장소 안에서 BM25로 키워드 순위를 매기는 하이브리드 검색](categories/05-hybrid-ranking.md#hyb-01), [DB-04 기존 PostgreSQL + pgvector SQL 유지](categories/12-existing-db-path.md#db-04)


---

← [결정 트리](decision-tree.md) · **다음 단계** → [한국어 검색](categories/01-korean-search.md)

문서 근거 기준일 2026-12-17 · Azure 측정 2026-12-18~2026-12-20 · [읽는 법](reading.md) · [근거 출처](sources.md)
