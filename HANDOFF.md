# 게시물 교육적 활용 표준 v1.2 — 배포 후보 인계 (2026-12-15 KST)

- 작업 브랜치: `feature/tistory-posts-v1.2`. 기존 main 병합 및 공개 배포는 별도 사용자 승인 전 금지.
- 작성 완료: 경제자료 처리 및 분석 게시물·학습 안내 10종. 두 저장소 합계 게시물 24종·학습 안내 31종, 강의 핵심 실험 62개.
- 제작기 v1.2, DESIGN-GUIDE v1.2(기술 표준 v1.1 유지), NEW-LAB-WORKFLOW v1.1, README, 예제 HTML 갱신. 예제: 중심극한정리. 핵심 질문→시작 조건→예측·조작·관찰→접힌 결과 및 해석→학생 자율 실험→다음 질문. 보험시장은 모듈별 접이식.
- 제작기 본체 회귀 검사 성공: [Actions 49482006190](https://github.com/residualk/ecodpa/actions/runs/49482006190). 최신 관리문서 및 예제 반영 후 HEAD 검사 결과는 별도 확인 필요. 기존 검수 코드의 범위는 생성 HTML·펼치기·복사·저장·iframe 및 기존 모형/화면 회귀이며, 모든 게시문 실험을 직접 재현한 검사는 아니다.
- 기존 실험의 소스·대표 수치 검토 실시. 전체 안내의 실제 화면 조작과 문장별 결과의 전수 대조는 미완료. 최종 병합 전 검토 대상으로 유지.
- 기존 시뮬레이터 HTML·모형·화면은 변경하지 않음. 보험시장 8모듈·49사례 및 승인된 높이 예외 14건 유지. 신뢰구간의 무작위 포함률과 이론값, 회귀 및 검증 실험의 표본별 변동을 구분함.
- 다음 작업: 배포 후보 PR의 변경 파일 확인 및 최종 실험 안내 검수 → 최신 HEAD CI 확인 → 사용자 승인 → main 병합 → Pages 배포·실제 URL 확인 → 실제 티스토리 미리보기/iframe 확인. 실제 티스토리 편집은 수행하지 않음.

아래 기록은 과거 단계의 이력이다. 현재 진행 상태는 위 항목을 우선한다.

---

# 현재 상태 — 2026-12-15 (KST)

- 표준화 v1.1 사용자 승인 후 main 병합 및 [Pages 배포 성공](https://github.com/residualk/ecodpa/actions/runs/49280580892) 확인. 기능 배포 커밋: `7a85dc1be3a5b4e05d2c0d09c724ab33cc0f6706`.
- 두 과목 자동 검수 431건 통과, 높이 예외 14건 확정, 보험시장 원본 유지. 실제 공개 URL 및 티스토리 실사용은 별도 확인 필요.
- [신규 시뮬레이터 개발 절차서 v1.0](NEW-LAB-WORKFLOW.md) 등록. 신규 작업은 최신 main에서 별도 작업 브랜치를 만들어 진행한다. 기존 ui-compact-pilot는 완료된 개편 이력이다.
- 신규 개발 시 교육 설계, 모형, HTML, 게시물 제작기 DATA 등록, 자동 검수, 관리문서, 승인 후 배포를 함께 수행한다.
- 아래는 표준화 작업 당시의 이력이며 현재 상태에 우선하지 않는다.

---

# Interactive Lab — 현재 작업 인계

갱신: 2026-12-14 (KST). 아래 현황이 이전 작업 기록에 우선한다.

## 최종 자동 검수 및 사용자 결정
- 저장소: residualk/ecodpa; 작업 브랜치: `ui-compact-pilot`. 기존 게시 main SHA: `43c85c1115c0e63cbd8ec7f72c456c0acf4d1c0a`. 사용자 명시적 승인 전 병합 금지.
- 검수된 HEAD: `cc03c92503c216c105032e53095d6b6f38f1b114`; [Actions 49274088599](https://github.com/residualk/ecodpa/actions/runs/49274088599) 성공. 브라우저 44, 독립 수치 114, 게시물 제작기 15건(합계 173). 두 과목 합계 431건 통과, 실패 0. 검사 범위 내 결과이며 전수 보증 아님.
- 보험시장 v1.1은 표준화의 최초 원형이며 사용자 직접 검수 완료. 8개 모듈·49개 사례 및 기존 HTML을 그대로 최종 확정한다. 추가 개편 및 별도 시각 검수 종료. 자동 검수 유지.
- 사용자 결정: 보험시장 iframe 높이 권장치 초과 8건과 기존 미시경제학 6건(economy-wide-efficiency, expansion-path-homothetic, long-run-cost, production-surface, short-run-cost, utility-surface)을 교육 내용상 허용 예외로 확정한다. 높이만으로 추가 수정하지 않는다. 향후 실제 잘림이나 기능 회귀는 별개.
- 공통 [제작·검수 표준 v1.1](templates/DESIGN-GUIDE.md), [게시물 제작기](templates/tistory-posts.html), CI 연동 완료.
- 배포 전 비교: main 대비 작업 브랜치 뒤처짐 0, 보험시장 HTML은 main 대비 변경 없음(미시경제학). Pages 설정 API는 현재 연결에서 조회 불가. 실제 티스토리 게시·연동 확인 미완료.
- 유지관리 경고: Actions Node.js 20 사용 중단 관련 경고, verify_ui.py Python invalid escape sequence 경고. 이번 배포의 기능 실패는 아님.

## 다음 작업
1. 문서 갱신 후 HEAD 및 CI 대조, 배포 후보 PR 준비(병합하지 않음).
2. Pages 설정 및 기존 URL·티스토리 게시물 연결 확인 가능한 범위 점검. 실제 공개 배포는 사용자 명시적 승인 후.
3. 승인 후 main 병합, Pages 배포 및 실제 URL/iframe 확인. 문제 발생 시 기존 게시 기준 SHA를 이용해 복구.

## 이전 기록
<details><summary>직전 작업 인계 기록 (현재 상태에 우선하지 않음)</summary>

# Interactive Lab — 현재 작업 인계

갱신: 2026-12-14 (KST). 아래 현황이 이전 작업 기록에 우선한다.

## 현재 상태
- 저장소: residualk/ecodpa; 작업 브랜치: `ui-compact-pilot`.
- 게시용 main은 사용자 승인 전 병합하지 않는다. 기존 게시 기준 SHA: 43c85c1115c0e63cbd8ec7f72c456c0acf4d1c0a.
- 최신 상세 로그 확인: [Actions 49255066623](https://github.com/residualk/ecodpa/actions/runs/49255066623), 검사 대상 SHA `324ba5feb4f13d60b8b0b5b820760cc91ff123dd`. 브라우저 44건, 독립 수치 114건, 티스토리 제작기 15건, 실패 0. PC 높이 초과 0.
- 양 저장소 합계 326건(브라우저 100, 수치 192, 게시물 제작기 34). 검사 범위에 한정하며 전체 기능 보증 아님.
- REVIEW_FLAGS 없음. 중심극한정리 기존 텍스트 경고는 최신 실행에서 재현되지 않음.
- 공통 [제작·검수 표준 v1.1](templates/DESIGN-GUIDE.md), [게시물 제작기](templates/tistory-posts.html), verify_tistory.py 및 CI 연동 완료. README 링크 반영.
- 유지관리 경고: Actions Node.js 20 사용 중단 관련 경고, verify_ui.py의 Python invalid escape sequence 경고.
- 문서 갱신 이전 코드의 검수 결과이며 갱신 후 HEAD의 Actions는 다시 대조한다.

## 보험시장 원형 및 정밀 검수
- 사용자가 확인한 개발 경위: 보험시장 통합 시뮬레이터를 먼저 제작하고 그 성과를 표준으로 다른 자료를 개편했다. 원본 기능 보존, 개선사항 선별 역적용, 검수 체계 편입이 원칙이다.
- 미시경제학 브랜치에 `qa/verify_insurance.py` 등록(176872b), CI 연동(b62cd7f). 8개 모듈 49개 사전 설정 사례의 실제 CSV 출력과 독립 Python 계산 비교 및 브라우저 오류 1건을 검사하도록 구성했다. 실행 결과 미확인; 통과로 간주하지 않는다. 보험시장 HTML은 변경하지 않았다.

## 다음 작업
1. 보험시장 신규 CI 결과 확인 및 실패 원인 분류; 경계값·직접 입력·모드 전환 등 추가 검수(미시경제학).
2. 템플릿 상세 보기·큰 글자·직접 입력·초기화 검수 범위 확인. 화면 경고 6개 및 PC·모바일·iframe 스크린샷 시각 검토.
3. 최신 HEAD 통합 검수, 모형 검수 기록 최신화, 허용 예외 및 미해결 사항 명시.
4. GitHub Pages 배포 설정 및 실제 티스토리 연동 확인. 사용자 승인 전 main 병합 금지.
5. 승인 후 게시, 실제 URL 검증, 문제 발생 시 이전 게시 커밋으로 복구.



</details>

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
