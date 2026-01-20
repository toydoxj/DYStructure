"""
처짐 계산 모듈
보 요소의 처짐 곡선을 계산합니다.
"""

import numpy as np
from typing import Tuple
from data.models import Element


def compute_deflection(element: Element,
                      u_local: np.ndarray,
                      beam_load=None,
                      n_points: int = 100) -> Tuple[np.ndarray, np.ndarray]:
    """
    보 처짐 곡선 계산
    
    Parameters:
    -----------
    element : Element
        부재 정보
    u_local : np.ndarray
        국부좌표계 변위 벡터 (6x1)
        [u1, v1, θ1, u2, v2, θ2]
    beam_load : BeamLoad, optional
        부재하중 정보
    n_points : int
        부재 내 계산 점 수
    
    Returns:
    --------
    x : np.ndarray
        부재 내 위치 배열 (0 ~ L)
    v : np.ndarray
        처짐 배열 (y방향 변위)
    """
    if element.length is None:
        raise ValueError("부재 길이가 지정되지 않았습니다.")
    
    L = element.length
    
    # 위치 배열 생성
    x = np.linspace(0, L, n_points)
    
    # 변위 추출
    v1 = u_local[1]   # 시작점 처짐
    theta1 = u_local[2]  # 시작점 회전각
    v2 = u_local[4]   # 끝점 처짐
    theta2 = u_local[5]  # 끝점 회전각
    
    # 처짐 계산 (형상함수 이용)
    v = np.zeros(n_points)
    
    for i, xi in enumerate(x):
        N = compute_shape_functions(xi, L)
        v[i] = v1 * N[0] + theta1 * N[1] + v2 * N[2] + theta2 * N[3]
    
    # 부재하중에 의한 처짐 추가
    if beam_load is not None:
        v_load = compute_deflection_from_distributed_load(element, beam_load, n_points)[1]
        v += v_load
    
    return x, v


def compute_shape_functions(x: float, L: float) -> np.ndarray:
    """
    보 형상함수 계산
    
    Parameters:
    -----------
    x : float
        부재 내 위치 (0 ~ L)
    L : float
        부재 길이
    
    Returns:
    --------
    N : np.ndarray
        형상함수 벡터 (4x1)
        [N1, N2, N3, N4]
        N1: v1의 형상함수
        N2: θ1의 형상함수
        N3: v2의 형상함수
        N4: θ2의 형상함수
    """
    xi = x / L  # 정규화된 좌표 (0 ~ 1)
    
    # Euler-Bernoulli 보의 형상함수
    N1 = 1 - 3*xi**2 + 2*xi**3      # v1의 형상함수
    N2 = L * (xi - 2*xi**2 + xi**3)  # θ1의 형상함수
    N3 = 3*xi**2 - 2*xi**3           # v2의 형상함수
    N4 = L * (-xi**2 + xi**3)        # θ2의 형상함수
    
    return np.array([N1, N2, N3, N4])


def compute_deflection_from_distributed_load(element: Element,
                                            beam_load,
                                            n_points: int = 100) -> Tuple[np.ndarray, np.ndarray]:
    """
    분포하중에 의한 처짐 계산
    
    Parameters:
    -----------
    element : Element
        부재 정보
    beam_load : BeamLoad
        부재하중 정보
    n_points : int
        부재 내 계산 점 수
    
    Returns:
    --------
    x : np.ndarray
        부재 내 위치 배열
    v_load : np.ndarray
        분포하중에 의한 처짐 배열
    """
    if element.length is None:
        raise ValueError("부재 길이가 지정되지 않았습니다.")
    
    L = element.length
    E = element.material.E
    I = element.section.I
    
    # 위치 배열 생성
    x = np.linspace(0, L, n_points)
    v_load = np.zeros(n_points)
    
    if beam_load.load_type == 'UDL':
        # 등분포하중
        q = beam_load.q_start
        for i, xi in enumerate(x):
            # 등분포하중에 의한 처짐 (고정단 모멘트법에서 유도)
            # v(x) = q*x*(L-x)*(L²-2*L*x+x²)/(24*E*I)
            v_load[i] = q * xi * (L - xi) * (L**2 - 2*L*xi + xi**2) / (24 * E * I)
    
    elif beam_load.load_type == 'linear':
        # 선형분포하중 (근사 계산)
        q_start = beam_load.q_start
        q_end = beam_load.q_end if beam_load.q_end is not None else 0.0
        
        for i, xi in enumerate(x):
            # 선형분포하중: q(x) = q_start + (q_end - q_start) * x / L
            # 적분하여 처짐 계산 (근사)
            q_x = q_start + (q_end - q_start) * xi / L
            # 간단한 근사식 사용
            v_load[i] = q_x * xi**2 * (L - xi)**2 / (24 * E * I)
    
    return x, v_load
