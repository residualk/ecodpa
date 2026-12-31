# data-analysis
경제자료 처리 및 분석 강의에 활용하는 시각화 템플릿

## Interactive Lab 제작 및 게시

- **[신규 시뮬레이터 개발 절차서 v1.1](NEW-LAB-WORKFLOW.md)** — 신규 개발 착수 시 우선 참조

- [제작·검수 표준 v1.3](templates/DESIGN-GUIDE.md)
- [신규 시뮬레이터 템플릿](templates/ecodpa-template.html)
- [티스토리 게시물 제작기](templates/tistory-posts.html)
- [티스토리 게시물 HTML 예제](templates/tistory-post-example.html)
- [조작 매뉴얼 작성 기준 v1.0](guides/OPERATION-GUIDE-STANDARD.md)
- [현재 작업 및 인계](HANDOFF.md)
- [자동 검사 결과](https://github.com/residualk/ecodpa/actions)

## 학생용 조작 매뉴얼

[전체 조작 매뉴얼 목록](guides/OPERATION-GUIDES.md) · 16개 간단 매뉴얼(PDF 1~2쪽)과 기존 상세 설명서 1개. 강의 사례 재현, 조건 변경, 자유 탐색을 돕는다. 티스토리 게시물 제작기에서 해당 주제의 PDF와 버튼 안내가 함께 삽입된다.

### 티스토리 게시 방법

1. 게시물 제작기에서 주제를 선택하여 HTML을 복사·저장하거나, 예제 HTML을 복사하고 핵심 질문, 시작 조건, 조작 방법과 확인 결과, 추가 실험·자유 탐색을 실제 주제에 맞게 수정한다.
2. 제작기가 생성한 iframe과 새 창 링크는 기존 공개 URL을 사용한다. 예제 HTML을 수정하는 경우에만 해당 주제의 실제 공개 URL로 교체한다.
3. 티스토리 HTML 모드에 삽입한다. 공통 높이 조절 스크립트는 게시물당 한 번 사용한다.
4. 미리보기 및 실제 게시 화면에서 PC·모바일, 상세 보기, 높이 변경을 확인한다. 스크립트가 제거되면 스킨의 허용된 스크립트 위치 또는 고정 높이와 새 창 링크를 이용한다.

공통 메뉴 설명은 짧게 유지하고, 각 주제의 조작 변수와 관찰 결과를 구체적으로 연결한다. 기술 표준 v1.1을 유지하고 게시물의 교육적 활용 표준 v1.2를 적용한다. 향후 신규 개발은 절차서에 따라 별도 작업 브랜치에서 진행하고 사용자 승인 후 main에 병합한다.

### 기술통계 실습 목차

[평균과 변동성](mean-variability.html) → [자료의 분포와 히스토그램](data-distribution.html) → [산점도·공분산·상관계수](correlation.html) → [최소제곱법과 회귀직선](least-squares.html) → [증가율·복리·산술평균과 기하평균](growth-compounding.html) → [확률분포 탐색기](probability-distributions.html)

가상 수익률 15개의 경험분포로 구간 설정과 관측값 변경을 비교한 뒤 이론분포로 넘어간다.


산점도 실습에서는 가상 매장 8곳의 영업시간과 매출액으로 편차곱을 계산하고 화폐 단위 변경 전후의 표본공분산과 상관계수를 비교한다.

최소제곱법 실습에서는 가상 매장 8곳의 광고비와 월 매출로 직선을 직접 탐색하고, 저장한 상위 세 후보 중 1위와 OLS를 비교한다. 평균선과 회귀직선의 매장별 잔차 및 SSE·MSE·RMSE를 대조한 뒤 ③에서 절편 포함 OLS의 변동 분해를 확인한다. ④에서 광고비와 월 매출의 단위를 천 원·만 원·백만 원으로 각각 바꾸며 기준 회귀식과 비교한다.

### 표본추출과 통계적 추론

[표본추출과 선택편향](sampling-bias.html) → [대수의 법칙](law-of-large-numbers.html) → [중심극한정리](central-limit-theorem.html) → [신뢰구간](confidence-interval.html)

가상 모집단 100만 명에서 조사 방식과 표본크기를 차례로 바꾸고, 반복 추정치의 편향과 표준편차를 구분한다. 같은 표본을 사후층화해 집단 내 대표성의 중요성을 살펴본다.

### 인과추론

[상관관계와 인과관계](causal-inference.html) · 가상 직업훈련 자료에서 관찰 차이, 참여자 평균효과, 선택편향을 분리하고 무작위배정을 반복한다. [표본추출과 선택편향](sampling-bias.html)의 집단 구성 비교를 [회귀계수](regression-coefficient.html)의 더미변수 해석과 연결한다.

[직업훈련 실험 안내서 PDF](guides/causal-inference-guide.pdf) · [미리보기와 다운로드](https://residualk.github.io/ecodpa/guides/causal-inference.html). 게시물 제작기에서 상관관계와 인과관계를 선택하면 시뮬레이터와 함께 삽입된다.

[이중차분법과 평행추세](difference-in-differences.html) · 선택 심화. 별도의 가상 직업훈련 자료로 전후 차이와 사후 격차를 구분하고, 관측값을 고정한 채 무정책 추세 격차가 추정에 미치는 영향을 살펴본다.
