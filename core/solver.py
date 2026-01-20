"""
변위 해석 모듈
강성 매트릭스 방정식을 풀어 절점 변위를 계산합니다.
"""

import numpy as np
from typing import List, Dict, Tuple
from data.models import Structure


def solve_displacements(K_reduced: np.ndarray,
                       F_reduced: np.ndarray,
                       free_dofs: List[int],
                       structure: Structure,
                       dof_map: Dict[int, int]) -> np.ndarray:
    """
    절점 변위 계산
    
    K * u = F 방정식을 풀어 변위를 계산합니다.
    
    Parameters:
    -----------
    K_reduced : np.ndarray
        경계조건 적용 후 강성 매트릭스
    F_reduced : np.ndarray
        경계조건 적용 후 하중 벡터
    free_dofs : List[int]
        자유 자유도 인덱스 리스트
    structure : Structure
        구조물 정보
    dof_map : Dict[int, int]
        노드 ID → 자유도 시작 인덱스 매핑
    
    Returns:
    --------
    u_full : np.ndarray
        전체 변위 벡터 (고정 자유도는 0)
        형태: [u1, v1, θ1, u2, v2, θ2, ...]
    """
    # 전체 자유도 수
    n_dof = len(structure.nodes) * 3
    
    # 전체 변위 벡터 초기화 (고정 자유도는 0)
    u_full = np.zeros(n_dof)
    
    # 자유 자유도에 대한 변위 계산
    try:
        u_free = np.linalg.solve(K_reduced, F_reduced)
    except np.linalg.LinAlgError as e:
        raise ValueError(f"강성 매트릭스가 특이행렬입니다. 구조물이 불안정하거나 경계조건이 부족합니다: {e}")
    
    # 자유 자유도에 계산된 변위 할당
    for i, dof_idx in enumerate(free_dofs):
        u_full[dof_idx] = u_free[i]
    
    return u_full


def get_node_displacement(node_id: int,
                         u_full: np.ndarray,
                         dof_map: Dict[int, int]) -> Tuple[float, float, float]:
    """
    특정 노드의 변위 추출
    
    Parameters:
    -----------
    node_id : int
        노드 ID
    u_full : np.ndarray
        전체 변위 벡터
    dof_map : Dict[int, int]
        노드 ID → 자유도 시작 인덱스 매핑
    
    Returns:
    --------
    u, v, theta : Tuple[float, float, float]
        노드의 변위 (u, v, θ)
    """
    if node_id not in dof_map:
        raise ValueError(f"노드 ID {node_id}가 dof_map에 없습니다.")
    
    dof_start = dof_map[node_id]
    u = u_full[dof_start]
    v = u_full[dof_start + 1]
    theta = u_full[dof_start + 2]
    
    return u, v, theta
