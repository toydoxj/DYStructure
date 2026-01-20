"""
부재력 계산 모듈
각 부재의 축력, 전단력, 휨모멘트를 계산합니다.
"""

import numpy as np
from typing import Tuple, Dict
from data.models import Element, Structure


def compute_element_forces(element: Element,
                          u_local: np.ndarray,
                          K_local: np.ndarray) -> Tuple[float, float, float, float, float, float]:
    """
    부재력 계산 (국부좌표계)
    
    f = K_local * u_local
    
    Parameters:
    -----------
    element : Element
        부재 정보
    u_local : np.ndarray
        국부좌표계 변위 벡터 (6x1)
    K_local : np.ndarray
        국부좌표계 강성 매트릭스 (6x6)
    
    Returns:
    --------
    F1, V1, M1, F2, V2, M2 : Tuple[float, float, float, float, float, float]
        시작점: 축력(F1), 전단력(V1), 모멘트(M1)
        끝점: 축력(F2), 전단력(V2), 모멘트(M2)
    """
    # 부재력 계산
    f_local = K_local @ u_local
    
    # 부재력 추출
    # f = K * u로 계산된 것은 노드에 작용하는 힘과 모멘트입니다.
    # 이것은 내부 모멘트와 부호가 반대일 수 있습니다.
    F1 = f_local[0]   # 시작점 축력
    V1 = f_local[1]   # 시작점 전단력
    M1 = f_local[2]   # 시작점 모멘트
    F2 = f_local[3]   # 끝점 축력
    V2 = f_local[4]   # 끝점 전단력
    M2 = f_local[5]   # 끝점 모멘트
    
    # 참고: 계산된 모멘트는 노드 모멘트(외부 모멘트)입니다.
    # 내부 모멘트는 compute_sfd_bmd에서 변환됩니다.
    
    return F1, V1, M1, F2, V2, M2


def compute_beam_load_equivalent_forces(element: Element,
                                       beam_load) -> np.ndarray:
    """
    부재하중을 등가 절점하중으로 변환
    
    Parameters:
    -----------
    element : Element
        부재 정보
    beam_load : BeamLoad
        부재하중 정보
    
    Returns:
    --------
    F_eq : np.ndarray
        등가 절점하중 벡터 (6x1)
        [Fx1, Fy1, M1, Fx2, Fy2, M2]
    """
    # 부재 길이 확인
    if element.length is None:
        raise ValueError("부재 길이가 지정되지 않았습니다.")
    L = element.length
    
    F_eq = np.zeros(6)
    
    if beam_load.load_type == 'UDL':
        # 등분포하중 (Uniformly Distributed Load)
        q = beam_load.q_start
        
        # 등가 절점하중 (고정단 모멘트법)
        F_eq[1] = -q * L / 2      # 시작점 수직력 (하향)
        F_eq[2] = -q * L**2 / 12  # 시작점 모멘트
        F_eq[4] = -q * L / 2      # 끝점 수직력 (하향)
        F_eq[5] = q * L**2 / 12   # 끝점 모멘트
        
    elif beam_load.load_type == 'linear':
        # 선형분포하중
        q_start = beam_load.q_start
        q_end = beam_load.q_end if beam_load.q_end is not None else 0.0
        
        # 선형분포하중의 등가 절점하중
        # 총 하중
        Q_total = (q_start + q_end) * L / 2
        
        # 무게중심 위치 (시작점으로부터)
        if abs(q_start - q_end) < 1e-10:  # 등분포하중
            x_cg = L / 2
        else:
            x_cg = L * (2 * q_start + q_end) / (3 * (q_start + q_end))
        
        # 등가 절점하중
        F_eq[1] = -Q_total * (1 - x_cg / L)      # 시작점 수직력
        F_eq[2] = -Q_total * x_cg * (1 - x_cg / L) * L / 3  # 시작점 모멘트 (근사)
        F_eq[4] = -Q_total * (x_cg / L)          # 끝점 수직력
        F_eq[5] = Q_total * x_cg * (1 - x_cg / L) * L / 3    # 끝점 모멘트 (근사)
    else:
        raise ValueError(f"지원하지 않는 하중 유형: {beam_load.load_type}")
    
    return F_eq


def compute_sfd_bmd(element: Element,
                    F1: float, V1: float, M1: float,
                    F2: float, V2: float, M2: float,
                    beam_load=None,
                    n_points: int = 100) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    전단력도(SFD) 및 휨모멘트도(BMD) 데이터 생성
    
    Parameters:
    -----------
    element : Element
        부재 정보
    F1, V1, M1 : float
        시작점 부재력
    F2, V2, M2 : float
        끝점 부재력
    beam_load : BeamLoad, optional
        부재하중 정보
    n_points : int
        부재 내 계산 점 수
    
    Returns:
    --------
    x : np.ndarray
        부재 내 위치 배열 (0 ~ L)
    V : np.ndarray
        전단력 배열
    M : np.ndarray
        휨모멘트 배열
    """
    if element.length is None:
        raise ValueError("부재 길이가 지정되지 않았습니다.")
    
    L = element.length
    
    # 위치 배열 생성
    x = np.linspace(0, L, n_points)
    
    # 전단력 계산
    V = np.zeros(n_points)
    M = np.zeros(n_points)
    
    for i, xi in enumerate(x):
        # 전단력 계산
        # 부재하중이 없으면 전단력은 일정해야 함
        # V1과 V2는 부재 양 끝에서의 내부 전단력
        # 부재하중이 없으면 V1 = -V2 (평형 조건)
        if beam_load is None:
            # 부재하중이 없으면 전단력은 일정
            # V(x) = V1 (시작점 전단력)
            V[i] = V1
        else:
            # 부재하중이 있으면 V1에서 시작하여 부재하중에 의해 변화
            V[i] = V1
            
            if beam_load.load_type == 'UDL':
                q = beam_load.q_start
                V[i] += -q * xi  # 등분포하중: V(x) = V1 - q*x
            elif beam_load.load_type == 'linear':
                q_start = beam_load.q_start
                q_end = beam_load.q_end if beam_load.q_end is not None else 0.0
                q_x = q_start + (q_end - q_start) * xi / L
                V[i] += -q_x * xi  # 선형분포하중 (근사)
        
        # 모멘트 계산
        # compute_element_forces에서 반환된 M1, M2는 노드 모멘트(외부 모멘트)입니다.
        # FEM 규약에 따르면 내부 모멘트는 노드 모멘트와 부호가 반대입니다:
        # - 왼쪽 노드(Node 1): 내부 모멘트 M(0) = -M1
        # - 오른쪽 노드(Node 2): 내부 모멘트 M(L) = -M2
        # 부재 내부에서: M(x)는 선형 보간 또는 부재하중에 의해 변화
        # 전단력과 모멘트의 관계: dM/dx = V
        if beam_load is None:
            # 부재하중이 없으면
            # 내부 모멘트는 선형 보간:
            # M(0) = -M1 (왼쪽 노드)
            # M(L) = -M2 (오른쪽 노드)
            # M(x) = -M1 + (-M2 + M1) * x / L = -M1 - (M2 - M1) * x / L
            M[i] = -M1 - (M2 - M1) * xi / L
        else:
            # 부재하중이 있으면
            # M(x) = -M1 - (M2 - M1) * x / L + 부재하중에 의한 모멘트
            M[i] = -M1 - (M2 - M1) * xi / L
            
            if beam_load.load_type == 'UDL':
                q = beam_load.q_start
                # 부재하중에 의한 모멘트: q*x*(L-x)/2 (sagging이 양수)
                M[i] += q * xi * (L - xi) / 2
            elif beam_load.load_type == 'linear':
                q_start = beam_load.q_start
                q_end = beam_load.q_end if beam_load.q_end is not None else 0.0
                q_x = q_start + (q_end - q_start) * xi / L
                # 선형분포하중에 의한 모멘트 (근사)
                M[i] += q_x * xi * (L - xi) / 2
    
    return x, V, M
