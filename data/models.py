"""
데이터 모델 정의 모듈
노드, 부재, 재료, 하중 등의 데이터 구조를 정의합니다.
"""

from dataclasses import dataclass
from typing import Optional, List, Tuple


@dataclass
class Node:
    """노드 정보"""
    id: int
    x: float
    y: float
    boundary_condition: str  # 'fixed', 'hinged', 'free', 'roller'
    # 경계조건 플래그 (u, v, θ)
    u_fixed: bool = False
    v_fixed: bool = False
    theta_fixed: bool = False


@dataclass
class Material:
    """재료 정보"""
    E: float  # 탄성계수 (kN/m²)
    density: Optional[float] = None  # 밀도 (kg/m³) - 확장용
    poisson: Optional[float] = None  # 포아송비 - 확장용


@dataclass
class Section:
    """단면 성능"""
    A: float  # 단면적 (m²)
    I: float  # 단면 2차모멘트 (m⁴)


@dataclass
class Element:
    """부재(Element) 정보"""
    id: int
    start_node_id: int
    end_node_id: int
    section: Section
    material: Material
    length: Optional[float] = None  # 자동 계산 가능


@dataclass
class PointLoad:
    """절점하중"""
    node_id: int
    Fx: float = 0.0  # x방향 하중 (kN)
    Fy: float = 0.0  # y방향 하중 (kN)
    M: float = 0.0   # 모멘트 (kN·m)


@dataclass
class BeamLoad:
    """부재하중"""
    element_id: int
    load_type: str  # 'UDL' (등분포하중), 'linear' (선형분포하중)
    q_start: float  # 시작점 하중 강도 (kN/m)
    q_end: Optional[float] = None  # 끝점 하중 강도 (kN/m) - 선형분포용


@dataclass
class Structure:
    """전체 구조물 정보"""
    nodes: List[Node]
    elements: List[Element]
    point_loads: List[PointLoad]
    beam_loads: List[BeamLoad]
    
    def __post_init__(self):
        """초기화 후 검증"""
        # 노드 ID 중복 검사
        node_ids = [node.id for node in self.nodes]
        if len(node_ids) != len(set(node_ids)):
            raise ValueError("중복된 노드 ID가 있습니다.")
        
        # 부재 ID 중복 검사
        element_ids = [elem.id for elem in self.elements]
        if len(element_ids) != len(set(element_ids)):
            raise ValueError("중복된 부재 ID가 있습니다.")
