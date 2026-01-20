"""
보 요소 강성 매트릭스 계산 모듈
국부좌표계에서의 보 요소 강성 매트릭스를 계산합니다.
"""

import numpy as np
from typing import Tuple
from data.models import Element


def compute_element_stiffness(element: Element,
                              start_node: Tuple[float, float] = None,
                              end_node: Tuple[float, float] = None) -> np.ndarray:
    """
    국부좌표계에서 보 요소 강성 매트릭스 계산
    
    Euler-Bernoulli 보 요소 강성 매트릭스 (6x6)
    자유도: [u1, v1, θ1, u2, v2, θ2]
    
    Parameters:
    -----------
    element : Element
        부재 정보 (단면, 재료, 길이 포함)
    start_node : Tuple[float, float], optional
        시작 노드 좌표 (x, y). element.length가 None인 경우 필수
    end_node : Tuple[float, float], optional
        끝 노드 좌표 (x, y). element.length가 None인 경우 필수
    
    Returns:
    --------
    K_local : np.ndarray
        국부좌표계 강성 매트릭스 (6x6)
        
    Notes:
    ------
    강성 매트릭스 구조:
    [EA/L    0           0        -EA/L   0           0      ]
    [0       12EI/L³     6EI/L²    0       -12EI/L³   6EI/L² ]
    [0       6EI/L²      4EI/L     0       -6EI/L²    2EI/L  ]
    [-EA/L   0           0         EA/L    0           0      ]
    [0       -12EI/L³    -6EI/L²   0       12EI/L³    -6EI/L²]
    [0       6EI/L²      2EI/L     0       -6EI/L²    4EI/L  ]
    """
    # 재료 및 단면 성능 추출
    E = element.material.E  # 탄성계수 (kN/m²)
    A = element.section.A   # 단면적 (m²)
    I = element.section.I   # 단면 2차모멘트 (m⁴)
    
    # 부재 길이 계산
    if element.length is not None:
        L = element.length
    elif start_node is not None and end_node is not None:
        L = compute_element_length(start_node, end_node)
    else:
        raise ValueError("부재 길이가 지정되지 않았습니다. element.length 또는 start_node, end_node를 제공하세요.")
    
    # 길이 검증
    if L <= 0:
        raise ValueError(f"부재 길이가 0 이하입니다: L = {L}")
    
    # 강성 매트릭스 계수 계산
    EA_L = E * A / L                    # 축력 강성
    EI_L3 = E * I / (L**3)              # 처짐 강성 (L³ 항)
    EI_L2 = E * I / (L**2)              # 처짐 강성 (L² 항)
    EI_L = E * I / L                    # 처짐 강성 (L 항)
    
    # 6x6 강성 매트릭스 초기화
    K_local = np.zeros((6, 6))
    
    # 축력 항 (u1, u2)
    K_local[0, 0] = EA_L      # u1-u1
    K_local[0, 3] = -EA_L     # u1-u2
    K_local[3, 0] = -EA_L     # u2-u1
    K_local[3, 3] = EA_L      # u2-u2
    
    # 처짐 및 회전 항 (v1, θ1, v2, θ2)
    # v1 관련 항
    K_local[1, 1] = 12 * EI_L3      # v1-v1
    K_local[1, 2] = 6 * EI_L2       # v1-θ1
    K_local[1, 4] = -12 * EI_L3     # v1-v2
    K_local[1, 5] = 6 * EI_L2       # v1-θ2
    
    # θ1 관련 항
    K_local[2, 1] = 6 * EI_L2       # θ1-v1
    K_local[2, 2] = 4 * EI_L        # θ1-θ1
    K_local[2, 4] = -6 * EI_L2      # θ1-v2
    K_local[2, 5] = 2 * EI_L        # θ1-θ2
    
    # v2 관련 항
    K_local[4, 1] = -12 * EI_L3     # v2-v1
    K_local[4, 2] = -6 * EI_L2      # v2-θ1
    K_local[4, 4] = 12 * EI_L3      # v2-v2
    K_local[4, 5] = -6 * EI_L2      # v2-θ2
    
    # θ2 관련 항
    K_local[5, 1] = 6 * EI_L2       # θ2-v1
    K_local[5, 2] = 2 * EI_L        # θ2-θ1
    K_local[5, 4] = -6 * EI_L2      # θ2-v2
    K_local[5, 5] = 4 * EI_L        # θ2-θ2
    
    return K_local


def compute_element_length(start_node: Tuple[float, float], 
                          end_node: Tuple[float, float]) -> float:
    """
    부재 길이 계산
    
    Parameters:
    -----------
    start_node : Tuple[float, float]
        시작 노드 좌표 (x, y)
    end_node : Tuple[float, float]
        끝 노드 좌표 (x, y)
    
    Returns:
    --------
    length : float
        부재 길이 (m)
    """
    dx = end_node[0] - start_node[0]
    dy = end_node[1] - start_node[1]
    length = np.sqrt(dx**2 + dy**2)
    return length


def compute_beam_angle(start_node: Tuple[float, float],
                      end_node: Tuple[float, float]) -> float:
    """
    부재 각도 계산 (x축 기준)
    
    Parameters:
    -----------
    start_node : Tuple[float, float]
        시작 노드 좌표 (x, y)
    end_node : Tuple[float, float]
        끝 노드 좌표 (x, y)
    
    Returns:
    --------
    angle : float
        부재 각도 (radian, x축 기준)
    """
    dx = end_node[0] - start_node[0]
    dy = end_node[1] - start_node[1]
    angle = np.arctan2(dy, dx)
    return angle
