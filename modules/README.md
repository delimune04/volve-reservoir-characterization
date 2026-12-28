# 모듈별로 다시 만들기

`src/volve_rc/`의 코드는 AI의 도움으로 먼저 만든 초안입니다. 이 폴더에서는 같은 기능을 모듈 하나씩 직접 만들고, 기존 테스트로 맞는지 확인한 뒤 초안을 제 코드로 바꿉니다.

| 모듈 | 직접 만드는 것 | 끝났다는 기준 | 상태 |
|---|---|---|---|
| 1. 파이썬 되살리기 | `clean`, `sand_fraction` | 노트북의 확인 17개 통과 | [Colab에서 열기](https://colab.research.google.com/github/delimune04/volve-reservoir-characterization/blob/main/modules/01_python_refresh.ipynb) |
| 2. LAS 파일 읽기 | `clean`, `find_curve`, `read_las` | 노트북의 확인 13개 통과, 실제 유정 1개를 표로 읽기 | [Colab에서 열기](https://colab.research.google.com/github/delimune04/volve-reservoir-characterization/blob/main/modules/02_read_las.ipynb) |
| 3. 감마선에서 셰일 부피 | `gamma_ray_index`, `vshale` | `test_igr_and_vshale_bounds` 통과 | 예정 |
| 4. 밀도에서 공극률 | `density_porosity`, `effective_porosity` | `test_density_porosity_known_value` 통과 | 예정 |
| 5. 비저항에서 물 포화도 | `sw_archie` | `test_archie_inverts_resistivity_model` 통과 | 예정 |
| 6. 순 유효층 두께 | `flags`, `summarize_interval` | `test_summarize_interval_thickness` 통과 | 예정 |
| 7. 유정 하나 끝까지 해석 | `run_cpi`, 검층 그림 | 유정 1개의 해석 그림과 요약표 | 예정 |
| 8. Equinor 해석값과 비교 | 오차 계산, 차이 나는 구간 설명 | 유정별 오차표와 이유 | 예정 |
| 9. 처음 보는 유정에서 시험 | 유정 하나를 통째로 빼고 공극률 예측 | 식으로 구한 값과 오차 비교 | 예정 |
| 10. 정리 | 1쪽 요약, 3분 설명, v1.0 | 자료 없이 설명하기 | 예정 |

모듈 1부터 8까지가 필수이고 9는 시간이 남을 때 합니다. 정 대비(well tie)와 임피던스 역산은 v1.0 다음으로 미룹니다.

## 하는 방법

1. 노트북을 Colab에서 열고 드라이브에 사본을 저장한다.
2. 연습을 채우고 확인 셀을 통과시킨다. 정답은 10분 해 본 뒤에 본다.
3. 완성한 함수를 `src/volve_rc/`에 옮기고 테스트를 돌린 뒤 직접 커밋한다.
4. 막힌 곳과 고른 값의 이유를 한 줄씩 적는다.

노트북에 들어 있는 숫자는 연습용으로 만든 값이고 Volve 자료가 아닙니다.
