# 2D 보 요소 구조해석 프로그램

강성 매트릭스법(Stiffness Matrix Method)을 기반으로 한 **2D Euler-Bernoulli 보 요소** 구조해석 프로그램입니다.

## 목적

- **교육용**: 구조역학 이론의 실제 구현 학습
- **실무 확장용**: 향후 트러스, 프레임, 슬래브 요소 등으로 확장 가능한 구조

## 주요 특징

- ✅ 완전 모듈화된 구조
- ✅ 수치해석 로직과 입출력 분리
- ✅ 가독성 우선 (명확한 변수명 및 주석)
- ✅ 확장성 고려 설계

## 프로젝트 구조

```
DYCE/
├── core/                    # 핵심 해석 모듈
│   ├── element.py           # 보 요소 강성 매트릭스 계산
│   ├── transformation.py    # 좌표 변환
│   ├── assembly.py          # 전역 강성 매트릭스 조립
│   ├── boundary.py          # 경계조건 처리
│   ├── solver.py            # 변위 해석
│   ├── forces.py            # 부재력 계산
│   └── deflection.py        # 처짐 계산
├── data/                    # 데이터 모델
│   └── models.py            # Node, Element, Material 등 데이터 클래스
├── utils/                   # 유틸리티
│   ├── validation.py        # 입력 검증
│   └── units.py             # 단위 관리
├── examples/                # 예제
│   └── simple_beam.py       # 단순보 검증 예제
├── main.py                  # 메인 모듈
└── README.md
```

## 해석 대상

- **2D 보 요소** (Euler-Bernoulli Beam)
- **자유도**: 노드당 3자유도 (u, v, θ)

## 입력 데이터

### 노드 정보
- 노드 ID
- 좌표 (x, y)
- 경계조건 (고정, 힌지, 자유, 롤러)

### 부재 정보
- 시작/끝 노드 ID
- 단면 성능 (A, I)
- 재료 성능 (E)

### 하중 정보
- 절점하중 (Fx, Fy, M)
- 부재하중 (등분포하중, 선형분포하중)

## 단위계

- **힘**: kN (킬로뉴턴)
- **길이**: m (미터)
- **모멘트**: kN·m
- **응력**: kN/m²

## 사용 예제

```python
from data.models import Structure, Node, Element, Material, Section, BeamLoad
from main import run_analysis

# 구조물 정의
nodes = [
    Node(id=1, x=0.0, y=0.0, boundary_condition='hinged', 
         v_fixed=True),
    Node(id=2, x=10.0, y=0.0, boundary_condition='roller',
         v_fixed=True),
]

material = Material(E=200000000.0)
section = Section(A=0.1, I=0.01)

elements = [
    Element(id=1, start_node_id=1, end_node_id=2, 
            section=section, material=material)
]

beam_loads = [
    BeamLoad(element_id=1, load_type='UDL', q_start=10.0)
]

structure = Structure(
    nodes=nodes,
    elements=elements,
    point_loads=[],
    beam_loads=beam_loads
)

# 해석 실행
analysis = run_analysis(structure)

# 결과 확인
displacements = analysis.get_node_displacements()
forces = analysis.get_element_forces()
```

## 개발 상태

현재 **스켈레톤 코드** 단계입니다. 각 함수의 TODO 주석을 참고하여 구현을 완료하세요.

## 필수 구현 함수

1. `compute_element_stiffness()` - 국부좌표계 보 요소 강성 매트릭스
2. `transform_to_global()` - 좌표변환 및 전역 강성 매트릭스 변환
3. `assemble_global_stiffness()` - 전역 강성 매트릭스 조립
4. `apply_boundary_conditions()` - 경계조건 반영
5. `solve_displacements()` - 절점 변위 계산
6. `compute_element_forces()` - 부재력 계산
7. `compute_deflection()` - 보 처짐 산정

## 의존성

- Python 3.7+
- numpy
- matplotlib (시각화용, 선택)

## 라이선스

교육 및 연구 목적으로 자유롭게 사용 가능합니다.
