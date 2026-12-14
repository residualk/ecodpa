# Interactive Lab — 현재 작업 인계

갱신: 2026-12-14 (KST). 아래 현황이 이전 작업 기록에 우선한다.

## 현재 상태
- 저장소: residualk/ecodpa; 작업 브랜치: `ui-compact-pilot`.
- 게시용 main은 사용자 승인 전 병합하지 않는다. 기존 게시 기준 SHA: 43c85c1115c0e63cbd8ec7f72c456c0acf4d1c0a.
- 10개 시뮬레이터, 브라우저 44건, 독립 수치 114건 통과. [확인된 실행](https://github.com/residualk/ecodpa/actions/runs/49248826252).
- 중심극한정리 iframe 텍스트 경고는 초기 자동 표본 추출이 검사 중 완료된 것(횟수 0→1, 평균 —→3,441). 검사 안정화 커밋 8de04141250307b0d7a29fc4a27cbbfd1e29ad11의 재실행 결과 확인 필요.
- 공통 [제작·검수 표준 v1.0](templates/DESIGN-GUIDE.md) 등록. CSS/JS와 과목별 HTML은 신규 제작용; 기존 HTML은 독립 실행 구조 유지.
- 두 과목 누적 확인: 23개 시뮬레이터, 2개 템플릿, 브라우저 100건, 독립 수치 192건. 검사 범위 내 통과이며 모든 입력·기능을 보증하지 않는다.

## 다음 작업
1. 최신 Actions HEAD와 결과 대조. 템플릿 상세 보기·큰 글자·직접 입력·초기화 검사 보강.
2. 양 저장소 최종 통합 검사 및 시각 검토. 경고·허용 예외 기록.
3. README에 사용법과 검수 링크, 안전한 iframe 예시 추가.
4. GitHub Pages 배포 설정 및 실제 티스토리 연동 확인. 사용자 승인 전 main 병합 금지.
5. 승인 후 게시, 실제 URL 검증, 문제 발생 시 이전 게시 커밋으로 복구.

## 이전 기록
<details><summary>개편 과정의 이전 작업 기록 (현재 상태와 다를 수 있음)</summary>

# 웹 실습자료 개편 — 작업 인계

갱신: 2026-12-14 (KST)

## 재개 방법
- 저장소: residualk/ecodpa; 작업 브랜치: `ui-compact-pilot`. 게시용 main은 최종 검수 및 승인 전 변경하지 않는다.
- 마지막 확인 코드 커밋: `f54eb235992d5a14a1ba51d861949f5cc0ba0d21`; 게시본 기준: `43c85c1115c0e63cbd8ec7f72c456c0acf4d1c0a`.
- [최신 확인된 자동 검수](https://github.com/residualk/ecodpa/actions/runs/49226179900) (성공). 이후 브랜치 HEAD 및 Actions를 대조한다.
- 관련 기준: [DESIGN-GUIDE](templates/DESIGN-GUIDE.md), 공통 CSS/JS, [검수 스크립트](qa/verify_ui.py).

## 완료 및 측정 결과
10개+템플릿, 44건 통과. iframe: 평균과 산포 979, 확률분포 925, 신뢰구간 823, 중심극한정리 784, 표준화 748, 대수의 법칙 747, 회귀계수 705, 가설검정 684, 잔차 진단 642, 검증과 분류 564px; 템플릿 923px.

PC 1366×768, 1440×900: 자동 검수 허용오차 3px 기준 높이 초과 없음. 기본 검사는 오류·조작판·토글·iframe 높이 메시지 등에 한정된다. 실제 가독성·내용 복원·수학적 정확성은 아직 확인되지 않았다. 높이는 마지막 알림값이며 내부 잘림 여부를 보증하지 않는다.

## 설계 원칙
- PC 기본 화면은 한 화면 중심; iframe 760px에서는 850px 이하를 잠정 목표로 하되 그래프·조작·학습 내용 우선.
- 긴 이론·수학적 풀이를 삭제하지 말고 상세 보기에서 복원한다. 모바일 세로 배치 및 iframe postMessage 높이 자동 조절 보존.
- 기존 계산 모형, 수식, 변수, 이벤트, URL 호환성 보존. PC·모바일 회귀 오류 확인.
- 작업 브랜치에서 수정하고 커밋별 검수 결과 확인. 최종 게시 전 main 병합 금지.

## 다음 작업
1. mean-variability.html, probability-distributions.html 및 템플릿 iframe 검토; 10개 자료의 상세보기·시각·수치 검사.
2. 자동 검수 보강: 실제 상세 콘텐츠 복원, iframe 높이 증가·복귀, 가로/세로 잘림, 실제 조작 결과, 모바일.
3. PC·iframe·모바일 스크린샷 가독성 및 수식·그래프·계산 정밀 검수.
4. 템플릿·디자인 기준서 확정; 검수 결과·미해결 사항을 이 문서에 갱신.
5. 사용자 승인 후 main 병합 및 GitHub Pages·티스토리 실제 연동 확인.

## 공동 프로젝트
- https://github.com/residualk/microeco/tree/ui-compact-pilot
- https://github.com/residualk/ecodpa/tree/ui-compact-pilot
- 두 과목 총 23개 자료, 템플릿 2개, 기본 검사 100건 통과. 정밀 검수 미완료.

## 2026-12-14 최신 재개 지점
- UI 최종 기본 검수 커밋: `818e7d936b4718866ee5fc8057281014011e7765`; [Actions 성공](https://github.com/residualk/ecodpa/actions/runs/49228390628). 10개 564~845px, 평균과 산포 979→845px, 확률분포 925→761px, 템플릿 923→725px, 44건 통과. PC 높이 허용오차 3px 초과 없음. 두 과목 총 23개 및 템플릿 2개가 iframe 850px 잠정 기준 충족.
- 보강 QA 커밋: `21a53f86e4b7c8de3e2cd28ff2ad8c311f9f9966`; [실행 기록](https://github.com/residualk/ecodpa/actions/runs/49228688819). 조회 시 실행 중. 1366px PC·390px 모바일·760px iframe에서 compact/detail 왕복, 표시 텍스트·조작 개수, 그래프 크기, 숨김/스크롤 넘침, 높이 메시지와 스크린샷 추가. 진단 경고는 실제 결함 판정과 구별한다.
- 다음 작업: 보강 QA 결과의 REVIEW_FLAGS 확인, 시각적 가독성 및 콘텐츠 복원 검증, 모형별 수치·조작 검사. main 병합은 사용자 승인 후.


</details>
