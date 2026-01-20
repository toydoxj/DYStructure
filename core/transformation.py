"""
좌표 변환 모듈
국부좌표계와 전역좌표계 간 변환 매트릭스를 생성합니다.
"""

import numpy as np
from typing import Tuple


def compute_transformation_matrix(angle: float) -> np.ndarray:
    """
    좌표 변환 매트릭스 생성
    
    국부좌표계 → 전역좌표계 변환 매트릭스 (6x6)
    
    Parameters:
    -----------
    angle : float
        부재 각도 (radian, x축 기준)
    
    Returns:
    --------
    T : np.ndarray
        변환 매트릭스 (6x6)
        
    Notes:
    ------
    변환 매트릭스는 3x3 회전 매트릭스를 블록 대각 형태로 구성:
    T = [R  0]
        [0  R]
    여기서 R은 2D 회전 매트릭스 (u, v에 적용)
    θ는 그대로 유지 (회전각은 스칼라)
    """
    cos_theta = np.cos(angle)
    sin_theta = np.sin(angle)
    
    # 2D 회전 매트릭스 (u, v에 적용)
    R = np.array([
        [cos_theta, sin_theta, 0],
        [-sin_theta, cos_theta, 0],
        [0, 0, 1]
    ])
    
    # 6x6 변환 매트릭스 (블록 대각 형태)
    T = np.zeros((6, 6))
    T[0:3, 0:3] = R  # 노드 1
    T[3:6, 3:6] = R  # 노드 2
    
    return T


def transform_to_global(K_local: np.ndarray, T: np.ndarray) -> np.ndarray:
    """
    국부좌표계 강성 매트릭스를 전역좌표계로 변환
    
    K_global = T^T * K_local * T
    
    Parameters:
    -----------
    K_local : np.ndarray
        국부좌표계 강성 매트릭스 (6x6)
    T : np.ndarray
        변환 매트릭스 (6x6)
    
    Returns:
    --------
    K_global : np.ndarray
        전역좌표계 강성 매트릭스 (6x6)
    """
    K_global = T.T @ K_local @ T
    return K_global


def transform_displacement_to_local(u_global: np.ndarray, 
                                   T: np.ndarray) -> np.ndarray:
    """
    전역좌표계 변위를 국부좌표계로 변환
    
    u_local = T * u_global
    
    Parameters:
    -----------
    u_global : np.ndarray
        전역좌표계 변위 벡터 (6x1)
    T : np.ndarray
        변환 매트릭스 (6x6)
    
    Returns:
    --------
    u_local : np.ndarray
        국부좌표계 변위 벡터 (6x1)
    """
    u_local = T @ u_global
    return u_local


def transform_force_to_global(f_local: np.ndarray, 
                             T: np.ndarray) -> np.ndarray:
    """
    국부좌표계 부재력을 전역좌표계로 변환
    
    f_global = T^T * f_local
    
    Parameters:
    -----------
    f_local : np.ndarray
        국부좌표계 부재력 벡터 (6x1)
    T : np.ndarray
        변환 매트릭스 (6x6)
    
    Returns:
    --------
    f_global : np.ndarray
        전역좌표계 부재력 벡터 (6x1)
    """
    f_global = T.T @ f_local
    return f_global
