<!-- 이 파일은 scripts/build.py 가 data/ 에서 생성합니다. 직접 수정하지 말고 data/ 를 고친 뒤 다시 생성하십시오. -->

# AWS에서 옮길 때

AWS 벡터 기능 10개의 Azure 대응은 기능 대응 4개, 조합 필요 3개, 직접 대응 곤란 3개입니다. 직접 대응 곤란은 지정한 API·동작을 그대로 제공한다는 근거가 없다는 뜻이며, 이전 자체가 안 된다는 뜻이 아닙니다.

같은 제품명이 아니라 **고객이 바꿀 수 없는 동작**을 기준으로 비교합니다. 판정은 지정한 API와 동작에 대한 것이며 제품 전체에 대한 판정이 아닙니다. Azure 구성은 설계안이며, 기존 AWS 환경의 요청과 응답 기록으로 같은 결과를 확인한 것은 아닙니다.

판정: **기능 대응**(같은 목적의 기능이 있음) · **조합 필요**(별도 코드나 색인, 운영이 필요) · **직접 대응 곤란**(지정한 API와 동작을 그대로 제공한다는 공식 근거가 없음)

## 먼저 기록할 것

- 고객이 쓰는 것이 Amazon OpenSearch Service 관리형 도메인, Serverless 컬렉션, 레거시 Elasticsearch, 별도 Elastic 서비스 중 무엇인지 기록합니다. 엔진·버전별 플러그인이 다릅니다.
- S3 Vectors를 직접 API로 쓰는지 Bedrock Knowledge Bases를 경유하는지, 인덱스 유형(ENHANCED 여부)을 기록합니다. 두 경로를 같은 검색 구성으로 비교하지 않습니다.
- Aurora/RDS에서 필수 확장·쿼리·연산자, 연결 풀, 워크로드별 읽기 경로, 유휴 시간을 기록합니다.

## 대응 요약

| ID | AWS | 지금 쓰는 기능과 유지할 조건 | Azure에서 검토할 구성 | 판정 |
|---|---|---|---|---|
| [AM-1](#am-1) | OpenSearch | OpenSearch Service에서 키워드와 벡터를 함께 검색 | AI Search의 BM25 + HNSW + RRF | 기능 대응 |
| [AM-5](#am-5) | Aurora/RDS PG | RDS/Aurora PostgreSQL에서 pgvector SQL과 거리 연산자 유지 | Flexible Server와 HorizonDB의 같은 PostgreSQL·확장 버전에서 SQL 재생 | 기능 대응 |
| [AM-6](#am-6) | Aurora/RDS PG | Aurora의 공유 스토리지와 읽기 확장 | HorizonDB writer·reader 구성. 독립 복제본도 허용하면 Flexible도 검토 | 기능 대응 |
| [AM-8](#am-8) | OpenSearch | OpenSearch Serverless NextGen의 유휴 시 0 OCU 축소 | AI Search Serverless. 마지막 요청 10분 뒤 인덱스 컴퓨트가 0이 되고 저장 요금은 계속 납니다 | 기능 대응 |
| [AM-3](#am-3) | S3 Vectors | S3 Vectors의 파일 연계 의미 검색·필터 | Blob/ADLS에 원본, AI Search에 청크·메타데이터·벡터. SQL이 필요하면 PostgreSQL에 저장 | 조합 필요 |
| [AM-9](#am-9) | Aurora/RDS PG | Aurora·RDS PostgreSQL의 pg_bigm(2-gram) 한국어 전문 검색 | PG Flexible·HorizonDB에서는 pg_trgm 유사도나 외부 형태소 분석 결과를 simple 구성으로 색인합니다. 한국어 분석기가 필요하면 AI Search 한국어 분석기 필드를 둡니다 | 조합 필요 |
| [AM-10](#am-10) | Bedrock KB | Bedrock Managed Knowledge Base의 관리형 수집, 청킹, 하이브리드 검색 | AI Search의 인덱서와 통합 벡터화로 수집하고, 하이브리드 검색과 semantic ranker로 검색합니다 | 조합 필요 |
| [AM-2](#am-2) | OpenSearch | 특정 OpenSearch DSL, 플러그인, 한국어 Nori 토큰열 유지 | Nori만 필요하면 Azure의 Elastic 파트너 서비스 또는 외부 분석기, 엔진까지 고정이면 같은 버전 OpenSearch 자체 운영(AKS) 검토 | 직접 대응 곤란 |
| [AM-4](#am-4) | S3 Vectors | S3 벡터 버킷, PutVectors·QueryVectors, 같은 요청별 과금 | 검토한 Azure Storage 문서에서 같은 계약의 Blob 기능은 확인되지 않음 | 직접 대응 곤란 |
| [AM-7](#am-7) | Aurora/RDS PG | Aurora serverless의 0~384 ACU 조정, 유휴 자동 일시중지, 연결 시 자동 재개 | 업무 시간이 고정된 개발 DB는 PG Flexible의 명시적 정지·시작이나 HorizonDB 풀의 정지·시작 예약 검토 | 직접 대응 곤란 |

<a id="am-1"></a>
### AM-1 · OpenSearch Service에서 키워드와 벡터를 함께 검색

- AWS: Amazon OpenSearch Service
- Azure 구성: AI Search의 BM25 + HNSW + RRF
- 판정: **기능 대응**
- 대체를 보류할 조건: 기존 점수 임계값을 옮긴 뒤 정답이 사라지거나, 재조정해도 관련성 하한·지연 상한에 못 미치는 경우
- 관련 요건: [HYB-05 같은 저장소 안에서 키워드와 벡터 하이브리드 검색](categories/05-hybrid-ranking.md#hyb-05), [HYB-01 같은 저장소 안에서 BM25로 키워드 순위를 매기는 하이브리드 검색](categories/05-hybrid-ranking.md#hyb-01), [HYB-02 기존 점수 정규화·가중합·최소 점수 컷오프 방식 유지](categories/05-hybrid-ranking.md#hyb-02)
- 근거: [W-OS-219](sources.md#src-w-os-219), [W-OS-SL](sources.md#src-w-os-sl), [W-OS-HYB](sources.md#src-w-os-hyb), [W5](sources.md#src-w5), [A3](sources.md#src-a3)

남는 차이

- OpenSearch Managed 2.19+도 RRF를 지원하나 Serverless 문서는 min_max/l2 정규화만 기재합니다.
- 기존에 점수 정규화·가중합·최소 점수 컷오프를 쓰면 기준을 다시 정해야 합니다.

<a id="am-5"></a>
### AM-5 · RDS/Aurora PostgreSQL에서 pgvector SQL과 거리 연산자 유지

- AWS: Amazon Aurora PostgreSQL / RDS for PostgreSQL
- Azure 구성: Flexible Server와 HorizonDB의 같은 PostgreSQL·확장 버전에서 SQL 재생
- 판정: **기능 대응**
- 대체를 보류할 조건: 생성되지 않는 인덱스나 정확 검색 ID 불일치가 있는 경우
- 관련 요건: [DB-04 기존 PostgreSQL + pgvector SQL 유지](categories/12-existing-db-path.md#db-04), [ALG-03 IVFFlat 계열 인덱스(lists·probes)](categories/06-vector-algorithms-filters.md#alg-03)
- 근거: [W6](sources.md#src-w6), [P1](sources.md#src-p1), [H7](sources.md#src-h7)

남는 차이

- 확장 허용 목록, 연산자 클래스, 실행 계획을 확인하고 인덱스는 대상에서 다시 만듭니다.
- Aurora PostgreSQL 확장 버전 표에서 pgvector는 엔진 버전 열마다 0.8.2·0.8.1·0.8.0 등으로 다릅니다. 특정 Aurora 엔진 기준 값이며 RDS for PostgreSQL 공통값이 아닙니다. Azure Flexible 공식 목록은 0.8.7입니다.

<a id="am-6"></a>
### AM-6 · Aurora의 공유 스토리지와 읽기 확장

- AWS: Amazon Aurora PostgreSQL / RDS for PostgreSQL
- Azure 구성: HorizonDB writer·reader 구성. 독립 복제본도 허용하면 Flexible도 검토
- 판정: **기능 대응**
- 대체를 보류할 조건: 리전 간 읽기 노드가 필수인 경우(HorizonDB는 미지원)
- 관련 요건: [AWS-03 Aurora와 같은 공유 스토리지 읽기 노드 구성 유지](categories/13-aws-migration.md#aws-03), [OPS-04 읽기 확장(읽기 노드·복제본 추가)](categories/11-operations-dr.md#ops-04)
- 근거: [W-AUR-STOR](sources.md#src-w-aur-stor), [W-AUR-READER](sources.md#src-w-aur-reader), [W7](sources.md#src-w7), [H1](sources.md#src-h1), [P11](sources.md#src-p11)

남는 차이

- 기능 대응은 공유 스토리지와 읽기 확장에 한합니다. 연결 분산, 복제 지연, 장애 시 재접속, 리전 간 구성은 별도 판정입니다.
- Aurora 리더 엔드포인트는 개별 질의가 아니라 연결을 분산합니다.

<a id="am-8"></a>
### AM-8 · OpenSearch Serverless NextGen의 유휴 시 0 OCU 축소

- AWS: Amazon OpenSearch Service
- Azure 구성: AI Search Serverless. 마지막 요청 10분 뒤 인덱스 컴퓨트가 0이 되고 저장 요금은 계속 납니다
- 판정: **기능 대응**
- 대체를 보류할 조건: 인덱스 하나가 AI Search Serverless 한도를 넘거나, OpenSearch 쿼리 DSL과 플러그인을 그대로 써야 하는 경우
- 관련 요건: [CAP-02 테넌트별 작은 인덱스에 간헐적 질의(서버리스)](categories/10-scale-capacity.md#cap-02), [OPS-06 유휴 시간 비용 최소화(자동 정지·재개)](categories/11-operations-dr.md#ops-06), [AWS-04 Aurora Serverless의 ACU 자동 조정과 0 ACU 자동 일시중지를 그대로 유지](categories/13-aws-migration.md#aws-04), [AWS-01 OpenSearch 쿼리 DSL·플러그인을 수정 없이 그대로 사용](categories/13-aws-migration.md#aws-01)
- 근거: [W-AOS-PRICE](sources.md#src-w-aos-price), [W-AOSS-VEC](sources.md#src-w-aoss-vec), [A-SLCOST](sources.md#src-a-slcost), [A-FAQ](sources.md#src-a-faq), [A16](sources.md#src-a16)

남는 차이

- OpenSearch Serverless NextGen은 활동이 없으면 10분 뒤 색인과 검색 OCU가 0이 됩니다. Classic 컬렉션은 계정의 첫 컬렉션에 최소 2 OCU를 과금합니다.
- AI Search Serverless는 인덱스 단위로 비활성화되며, 서비스 자체를 일시중지하는 기능은 없습니다.
- AI Search Serverless에는 인덱스당 저장 10 GB, 벡터 3 GB 한도가 있습니다.
- 쓰기 뒤 검색 반영 간격은 OpenSearch Serverless NextGen 5초, Classic 60초입니다. AI Search는 S1(1 SU)에서 푸시 뒤 반영 중앙값 0.85~0.87초를 측정했고, Serverless에서는 측정하지 않았습니다.

<a id="am-3"></a>
### AM-3 · S3 Vectors의 파일 연계 의미 검색·필터

- AWS: Amazon S3 Vectors
- Azure 구성: Blob/ADLS에 원본, AI Search에 청크·메타데이터·벡터. SQL이 필요하면 PostgreSQL에 저장
- 판정: **조합 필요**
- 대체를 보류할 조건: 모든 문서의 즉시 전체 검색이 필요한데 보관본을 요청 후 재색인하는 구성을 제안하는 경우(평상시 결과는 전체 자료의 top-k가 아님)
- 관련 요건: [SYNC-03 청크 수 감소·원본 삭제 시 구버전 청크 잔존 0건](categories/04-freshness-sync.md#sync-03), [ALG-05 조건에 맞는 문서가 0.1~1%인 필터에서 k건 확보](categories/06-vector-algorithms-filters.md#alg-05), [CAP-01 1,536차원 float32 100만 청크(원시 6.144 GB)를 상시 온라인 검색](categories/10-scale-capacity.md#cap-01), [CAP-02 테넌트별 작은 인덱스에 간헐적 질의(서버리스)](categories/10-scale-capacity.md#cap-02)
- 근거: [W1](sources.md#src-w1), [W2](sources.md#src-w2), [W-S3V-META](sources.md#src-w-s3v-meta), [W-S3V-FTS](sources.md#src-w-s3v-fts), [W-S3V-MODE](sources.md#src-w-s3v-mode), [W3](sources.md#src-w3), [W-S3V-BKB](sources.md#src-w-s3v-bkb), [W-BKB-TEST](sources.md#src-w-bkb-test), [W8](sources.md#src-w8), [A1](sources.md#src-a1)

남는 차이

- 파일과 검색 사본 간 갱신·권한·삭제 책임이 생깁니다.
- S3 Vectors는 인덱스당 최대 20억 벡터, 1~4,096차원, float32, cosine 또는 Euclidean입니다.
- ENHANCED 인덱스 직접 API는 전문·하이브리드 검색, 선택형 한국어 분석기(기본은 언어 무관 표준 분석기), 필터 메타데이터 40 KB(list 포함), 벡터당 메타데이터 키 50개를 지원합니다.
- S3 Vectors 메타데이터 필터링 문서(W-S3V-META)에 따르면 2026-09-30 이후 만든 벡터 버킷은 ENHANCED 인덱스를 만듭니다.
- 전문 검색은 ENHANCED 인덱스에서만 쓸 수 있습니다. CLASSIC 인덱스를 ENHANCED로 바꾸면 재적재 없이 바로 적용되고 추가 요금이 없습니다.
- Bedrock Knowledge Bases 연동은 의미 검색만 동작하며 커스텀 메타데이터를 1 KB·35키(string/boolean/number)로 제한합니다.
- 쓰기는 인덱스당 PutVectors+DeleteVectors 합산 초당 1,000 요청·2,500 벡터·140 MB 상한으로 대량 재색인 속도에 영향을 줍니다.

<a id="am-9"></a>
### AM-9 · Aurora·RDS PostgreSQL의 pg_bigm(2-gram) 한국어 전문 검색

- AWS: Amazon Aurora PostgreSQL / RDS for PostgreSQL
- Azure 구성: PG Flexible·HorizonDB에서는 pg_trgm 유사도나 외부 형태소 분석 결과를 simple 구성으로 색인합니다. 한국어 분석기가 필요하면 AI Search 한국어 분석기 필드를 둡니다
- 판정: **조합 필요**
- 대체를 보류할 조건: pg_bigm 함수와 연산자를 SQL에서 그대로 써야 하는 경우
- 관련 요건: [KO-01 띄어쓰기·조사가 달라도 같은 문서를 찾는 한국어 키워드 검색](categories/01-korean-search.md#ko-01), [DB-04 기존 PostgreSQL + pgvector SQL 유지](categories/12-existing-db-path.md#db-04)
- 근거: [W6](sources.md#src-w6), [W-RDS-EXT](sources.md#src-w-rds-ext), [A-PGEXTV](sources.md#src-a-pgextv), [PG-TRGM](sources.md#src-pg-trgm)

남는 차이

- Aurora와 RDS의 확장 목록에는 pg_bigm 1.2가 있습니다. Azure PostgreSQL 공식 확장 버전 문서에서는 pg_bigm을 찾지 못했고 pg_trgm은 있습니다.
- pg_trgm은 세 글자 단위(trigram)로 유사도를 계산하므로 pg_bigm의 두 글자 단위 색인과 검색 결과가 같다고 볼 수 없습니다.
- 기존 pg_bigm 질의와 정답 순위를 고객 질의로 다시 비교해야 합니다.

<a id="am-10"></a>
### AM-10 · Bedrock Managed Knowledge Base의 관리형 수집, 청킹, 하이브리드 검색

- AWS: Amazon Bedrock Knowledge Bases
- Azure 구성: AI Search의 인덱서와 통합 벡터화로 수집하고, 하이브리드 검색과 semantic ranker로 검색합니다
- 판정: **조합 필요**
- 대체를 보류할 조건: 고객이 인덱스, 스킬, 모델 배포를 직접 운영하지 않는 완전 관리형 서비스를 조건으로 두는 경우
- 관련 요건: [CHK-01 관리형 청킹(문장 경계·토큰 길이·overlap)](categories/08-chunking.md#chk-01), [CHK-03 장문 문서(수백만 자) 전체를 인덱서로 청킹·임베딩](categories/08-chunking.md#chk-03), [HYB-05 같은 저장소 안에서 키워드와 벡터 하이브리드 검색](categories/05-hybrid-ranking.md#hyb-05), [HYB-03 관리형 재정렬(reranker)로 상위 결과 순위 개선](categories/05-hybrid-ranking.md#hyb-03), [SEC-01 원본(SharePoint·ADLS·Blob) 문서 권한을 검색 결과에 상속](categories/03-access-control-security.md#sec-01)
- 근거: [W-BKBM-BUILD](sources.md#src-w-bkbm-build), [W-BKBM-REG](sources.md#src-w-bkbm-reg), [W-BKBM-WN](sources.md#src-w-bkbm-wn), [W-KENDRA](sources.md#src-w-kendra), [A4](sources.md#src-a4)

남는 차이

- Bedrock Managed Knowledge Base는 저장소를 Bedrock이 모두 관리하고, 기본 커넥터 7개와 항상 하이브리드인 검색을 제공합니다.
- AI Search 구성은 검색 서비스, 인덱서, 스킬셋, 모델 배포를 고객이 정하고 운영합니다.
- Bedrock Managed Knowledge Base의 지원 리전 목록에 서울은 없습니다. 두 문서의 목록도 서로 다릅니다.

<a id="am-2"></a>
### AM-2 · 특정 OpenSearch DSL, 플러그인, 한국어 Nori 토큰열 유지

- AWS: Amazon OpenSearch Service
- Azure 구성: Nori만 필요하면 Azure의 Elastic 파트너 서비스 또는 외부 분석기, 엔진까지 고정이면 같은 버전 OpenSearch 자체 운영(AKS) 검토
- 판정: **직접 대응 곤란**
- 대체를 보류할 조건: 관리형 서비스만 허용되는데 동일 엔진·토큰이 계약 조건인 경우
- 관련 요건: [AWS-01 OpenSearch 쿼리 DSL·플러그인을 수정 없이 그대로 사용](categories/13-aws-migration.md#aws-01), [KO-02 기존 분석기(Nori 사전·사용자 사전·품사 규칙)와 같은 토큰열](categories/01-korean-search.md#ko-02)
- 근거: [W-OS-PLUG](sources.md#src-w-os-plug), [W-OS-PKG](sources.md#src-w-os-pkg), [W-NORI-BLOG](sources.md#src-w-nori-blog), [AZ-ELASTIC](sources.md#src-az-elastic), [E-PLUG](sources.md#src-e-plug), [E-UPLOAD](sources.md#src-e-upload), [AZ-OS-AKS](sources.md#src-az-os-aks), [Q-NORI](sources.md#src-q-nori)

남는 차이

- AI Search는 기존 요청을 그대로 받는 대체 엔드포인트가 아닙니다.
- Elastic은 OpenSearch와 같은 제품이 아니며 배포 유형별 플러그인·사용자 사전 제약이 있습니다.
- 동일 엔진을 올려도 AWS의 관리 기능은 남지 않습니다. AKS 운영은 버전·패치·샤드 복구·백업·장애 대응을 직접 맡습니다.
- 현행 AWS 패키지 문서는 user_dictionary를 kuromoji 전용으로 적고, 2023-11 AWS 기술 블로그는 nori_tokenizer에 user_dictionary_rules(인라인 규칙)를 쓰는 예시를 보여 줍니다. 파일 패키지로 Nori 사용자 사전을 연결하는 조건은 불명확합니다.

<a id="am-4"></a>
### AM-4 · S3 벡터 버킷, PutVectors·QueryVectors, 같은 요청별 과금

- AWS: Amazon S3 Vectors
- Azure 구성: 검토한 Azure Storage 문서에서 같은 계약의 Blob 기능은 확인되지 않음
- 판정: **직접 대응 곤란**
- 대체를 보류할 조건: 벡터 버킷 API나 요청별 과금 계약 자체가 필수인 경우
- 관련 요건: [AWS-02 S3 Vectors 벡터 버킷 API와 요청별 과금을 그대로 유지](categories/13-aws-migration.md#aws-02)
- 근거: [W2](sources.md#src-w2), [W4](sources.md#src-w4), [AZ-STOR-REST](sources.md#src-az-stor-rest), [AZ-STOR-BLOG](sources.md#src-az-stor-blog)

남는 차이

- 앱 어댑터로 호출 형태를 감쌀 수 있어도 서비스 운영·과금은 같아지지 않습니다.
- S3 요금은 저장, PUT(요청당 최소 128 KB 과금), 쿼리 요청($2.50/백만)·처리량(TB 구간제)·반환($0.01/GB)으로 나뉩니다(us-east-1 예시).
- 확인하지 못한 것을 모든 Azure 서비스의 부재 증명으로 쓰지 않습니다.

<a id="am-7"></a>
### AM-7 · Aurora serverless의 0~384 ACU 조정, 유휴 자동 일시중지, 연결 시 자동 재개

- AWS: Amazon Aurora PostgreSQL / RDS for PostgreSQL
- Azure 구성: 업무 시간이 고정된 개발 DB는 PG Flexible의 명시적 정지·시작이나 HorizonDB 풀의 정지·시작 예약 검토
- 판정: **직접 대응 곤란**
- 대체를 보류할 조건: 0 ACU 자체나 연결 시 자동 재개가 필수인 경우
- 관련 요건: [AWS-04 Aurora Serverless의 ACU 자동 조정과 0 ACU 자동 일시중지를 그대로 유지](categories/13-aws-migration.md#aws-04), [OPS-06 유휴 시간 비용 최소화(자동 정지·재개)](categories/11-operations-dr.md#ops-06)
- 근거: [W-AUR-PAUSE](sources.md#src-w-aur-pause), [W-AUR-HOW](sources.md#src-w-aur-how), [P-STOP](sources.md#src-p-stop), [H-WAF](sources.md#src-h-waf)

남는 차이

- 예약 정지는 워크로드에 따른 용량 조정이나 자동 재개가 아닙니다. Flexible은 시작하지 않으면 7일 후 자동 시작합니다.
- Aurora는 최소 용량을 0 ACU로 설정할 수 있는 엔진 버전에서, 사용자 활동에 의한 연결이 정해진 시간 동안 없으면 자동 일시중지됩니다.
- Aurora serverless는 0~384 ACU 범위에서 조정되고, 일시중지된 인스턴스에 연결하면 자동으로 재개됩니다. 재개에는 보통 약 15초가 걸리며 pg_cron 같은 예약 작업으로는 재개되지 않습니다.
- HorizonDB 풀은 정지하면 컴퓨트가 할당 해제되어 컴퓨트 요금이 없지만, 정지와 시작은 사용자가 실행하는 풀 단위 작업입니다.

## AWS 서비스 요약

<a id="aws-opensearch"></a>
### Amazon OpenSearch Service

관리형 도메인·Serverless 컬렉션별로 플러그인·하이브리드 기능이 다릅니다. 비교 기준으로만 사용합니다.

- Managed 2.19+에서 RRF 지원 발표(2025-04). Serverless 문서는 min_max/l2 정규화만 기재합니다. ([W-OS-219](sources.md#src-w-os-219), [W-OS-SL](sources.md#src-w-os-sl))

<a id="aws-s3-vectors"></a>
### Amazon S3 Vectors

벡터 버킷과 전용 API(PutVectors·QueryVectors). 비교 기준으로만 사용합니다.

- GA(2025-12-02). ([W1](sources.md#src-w1))
- 인덱스당 최대 20억 벡터, 1~4,096차원, float32, cosine 또는 Euclidean. ([W2](sources.md#src-w2))
- 인덱스당 PutVectors+DeleteVectors 합산 초당 1,000 요청·2,500 벡터·140 MB 상한(초과 시 429). QueryVectors 최대 QPS 상한은 숫자로 기재되지 않았습니다. ([W2](sources.md#src-w2))

<a id="aws-aurora-postgresql"></a>
### Amazon Aurora PostgreSQL / RDS for PostgreSQL

pgvector SQL, 공유 스토리지 읽기 확장(Aurora), Serverless v2 ACU 조정·자동 일시중지. 비교 기준으로만 사용합니다.

- Aurora pgvector는 AWS 문서 기준 0.8.2(업스트림 최신 1.0.0, 2026-12-08). ([W6](sources.md#src-w6))
- 리더 엔드포인트는 개별 질의가 아니라 연결을 분산합니다. ([W-AUR-READER](sources.md#src-w-aur-reader))

<a id="aws-bedrock-knowledge-bases"></a>
### Amazon Bedrock Knowledge Bases

수집, 청킹, 임베딩, 검색을 묶은 RAG 서비스입니다. 저장소를 Bedrock이 관리하는 Managed Knowledge Base가 있습니다. 비교 기준으로만 사용합니다.

- Managed Knowledge Base는 2026년 6월에 GA가 되었습니다. ([W-BKBM-WN](sources.md#src-w-bkbm-wn))
- Managed Knowledge Base는 항상 키워드와 의미 검색을 합친 하이브리드 검색을 합니다. ([W-KENDRA](sources.md#src-w-kendra))
- Managed Knowledge Base의 지원 리전 목록에 서울은 없습니다. ([W-BKBM-REG](sources.md#src-w-bkbm-reg))


---

← [AWS 벡터 서비스](aws-services.md) · **다음 단계** → [도입 전 확인할 항목](before-adoption.md)

문서 근거 기준일 2026-12-17 · Azure 측정 2026-12-18~2026-12-20 · [읽는 법](reading.md) · [근거 출처](sources.md)
