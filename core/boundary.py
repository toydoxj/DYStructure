"""
경계조건 처리 모듈
경계조건을 반영하여 강성 매트릭스와 하중 벡터를 수정합니다.
"""

import numpy as np
from typing import List, Tuple
from data.models import Structure, Node


def apply_boundary_conditions(K_global: np.ndarray,
                             F_global: np.ndarray,
                             structure: Structure,
                             dof_map: dict) -> Tuple[np.ndarray, np.ndarray, List[int]]:
    """
    경계조건 적용 (자유도 제거 방법)
    
    고정된 자유도를 강성 매트릭스와 하중 벡터에서 제거합니다.
    
    Parameters:
    -----------
    K_global : np.ndarray
        전역 강성 매트릭스
    F_global : np.ndarray
        전역 하중 벡터
    structure : Structure
        구조물 정보
    dof_map : dict
        노드 ID → 자유도 시작 인덱스 매핑
    
    Returns:
    --------
    K_reduced : np.ndarray
        경계조건 적용 후 강성 매트릭스
    F_reduced : np.ndarray
        경계조건 적용 후 하중 벡터
    free_dofs : List[int]
        자유 자유도 인덱스 리스트
    """
    # 자유 자유도 인덱스 식별
    free_dofs = identify_free_dofs(structure, dof_map)
    
    # 고정 자유도 제거 (행/열 삭제)
    K_reduced = K_global[np.ix_(free_dofs, free_dofs)]
    F_reduced = F_global[free_dofs]
    
    return K_reduced, F_reduced, free_dofs


def identify_fixed_dofs(structure: Structure, 
                       dof_map: dict) -> List[int]:
    """
    고정된 자유도 인덱스 식별
    
    Parameters:
    -----------
    structure : Structure
        구조물 정보
    dof_map : dict
        노드 ID → 자유도 시작 인덱스 매핑
    
    Returns:
    --------
    fixed_dofs : List[int]
        고정된 자유도 인덱스 리스트
    """
    fixed_dofs = []
    
    for node in structure.nodes:
        dof_start = dof_map[node.id]
        if node.u_fixed:
            fixed_dofs.append(dof_start)
        if node.v_fixed:
            fixed_dofs.append(dof_start + 1)
        if node.theta_fixed:
            fixed_dofs.append(dof_start + 2)
    
    return fixed_dofs


def identify_free_dofs(structure: Structure,
                      dof_map: dict) -> List[int]:
    """
    자유 자유도 인덱스 식별
    
    Parameters:
    -----------
    structure : Structure
        구조물 정보
    dof_map : dict
        노드 ID → 자유도 시작 인덱스 매핑
    
    Returns:
    --------
    free_dofs : List[int]
        자유 자유도 인덱스 리스트
    """
    fixed_dofs = identify_fixed_dofs(structure, dof_map)
    n_dof = len(structure.nodes) * 3
    all_dofs = set(range(n_dof))
    free_dofs = sorted(list(all_dofs - set(fixed_dofs)))
    return free_dofs
