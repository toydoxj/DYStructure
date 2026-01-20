"""
전역 강성 매트릭스 조립 모듈
각 부재의 강성 매트릭스를 전역 강성 매트릭스로 조립합니다.
"""

import numpy as np
from typing import List, Dict, Tuple
from data.models import Structure, Element, Node
from core.element import compute_element_stiffness, compute_beam_angle, compute_element_length
from core.transformation import compute_transformation_matrix, transform_to_global


def assemble_global_stiffness(structure: Structure) -> Tuple[np.ndarray, Dict[int, int]]:
    """
    전체 구조물의 전역 강성 매트릭스 조립
    
    Parameters:
    -----------
    structure : Structure
        구조물 정보 (노드, 부재 포함)
    
    Returns:
    --------
    K_global : np.ndarray
        전역 강성 매트릭스 (n_dof x n_dof)
    dof_map : Dict[int, int]
        노드 ID → 자유도 인덱스 매핑 딕셔너리
        {node_id: start_dof_index}
    """
    # 노드 ID로 노드 딕셔너리 생성
    node_dict = {node.id: node for node in structure.nodes}
    
    # 전체 자유도 수 계산 (노드 수 * 3)
    n_nodes = len(structure.nodes)
    n_dof = n_nodes * 3
    
    # dof_map 생성 (노드 ID → 자유도 시작 인덱스)
    dof_map = {}
    for idx, node in enumerate(structure.nodes):
        dof_map[node.id] = idx * 3
    
    # 전역 강성 매트릭스 초기화
    K_global = np.zeros((n_dof, n_dof))
    
    # 각 부재의 강성 매트릭스를 전역 매트릭스에 조립
    for element in structure.elements:
        # 시작/끝 노드 좌표 가져오기
        start_node = node_dict[element.start_node_id]
        end_node = node_dict[element.end_node_id]
        start_coord = (start_node.x, start_node.y)
        end_coord = (end_node.x, end_node.y)
        
        # 국부좌표계 강성 매트릭스 계산
        K_local = compute_element_stiffness(element, start_coord, end_coord)
        
        # 부재 각도 계산
        angle = compute_beam_angle(start_coord, end_coord)
        
        # 변환 매트릭스 생성 및 전역 좌표계로 변환
        T = compute_transformation_matrix(angle)
        K_global_elem = transform_to_global(K_local, T)
        
        # 전역 강성 매트릭스에 조립
        start_dof = dof_map[element.start_node_id]
        end_dof = dof_map[element.end_node_id]
        
        # 노드 1 (시작점) 관련 항
        K_global[start_dof:start_dof+3, start_dof:start_dof+3] += K_global_elem[0:3, 0:3]
        K_global[start_dof:start_dof+3, end_dof:end_dof+3] += K_global_elem[0:3, 3:6]
        
        # 노드 2 (끝점) 관련 항
        K_global[end_dof:end_dof+3, start_dof:start_dof+3] += K_global_elem[3:6, 0:3]
        K_global[end_dof:end_dof+3, end_dof:end_dof+3] += K_global_elem[3:6, 3:6]
    
    return K_global, dof_map


def get_node_dof_indices(node_id: int, dof_map: Dict[int, int]) -> Tuple[int, int, int]:
    """
    노드의 자유도 인덱스 반환
    
    Parameters:
    -----------
    node_id : int
        노드 ID
    dof_map : Dict[int, int]
        노드 ID → 자유도 시작 인덱스 매핑
    
    Returns:
    --------
    u_idx, v_idx, theta_idx : Tuple[int, int, int]
        u, v, θ 자유도의 인덱스
    """
    start_idx = dof_map[node_id]
    return start_idx, start_idx + 1, start_idx + 2


def assemble_load_vector(structure: Structure, 
                        dof_map: Dict[int, int]) -> np.ndarray:
    """
    하중 벡터 조립
    
    Parameters:
    -----------
    structure : Structure
        구조물 정보
    dof_map : Dict[int, int]
        노드 ID → 자유도 시작 인덱스 매핑
    
    Returns:
    --------
    F_global : np.ndarray
        전역 하중 벡터 (n_dof x 1)
    """
    # 전체 자유도 수
    n_dof = len(structure.nodes) * 3
    
    # 하중 벡터 초기화
    F_global = np.zeros(n_dof)
    
    # 절점하중 추가
    for point_load in structure.point_loads:
        if point_load.node_id in dof_map:
            dof_start = dof_map[point_load.node_id]
            F_global[dof_start] += point_load.Fx      # u 방향
            F_global[dof_start + 1] += point_load.Fy  # v 방향
            F_global[dof_start + 2] += point_load.M   # θ 방향
    
    # 부재하중을 등가 절점하중으로 변환하여 추가
    # (현재는 간단히 구현, 나중에 compute_beam_load_equivalent_forces 사용)
    from core.forces import compute_beam_load_equivalent_forces
    from core.element import compute_beam_angle
    from core.transformation import transform_force_to_global, compute_transformation_matrix
    
    node_dict = {node.id: node for node in structure.nodes}
    
    for beam_load in structure.beam_loads:
        # 해당 부재 찾기
        element = None
        for elem in structure.elements:
            if elem.id == beam_load.element_id:
                element = elem
                break
        
        if element is None:
            continue
        
        # 부재 길이 계산 및 저장
        start_node_temp = node_dict[element.start_node_id]
        end_node_temp = node_dict[element.end_node_id]
        start_coord_temp = (start_node_temp.x, start_node_temp.y)
        end_coord_temp = (end_node_temp.x, end_node_temp.y)
        
        if element.length is None:
            element.length = compute_element_length(start_coord_temp, end_coord_temp)
        
        # 등가 절점하중 계산 (국부좌표계)
        F_eq_local = compute_beam_load_equivalent_forces(element, beam_load)
        
        # 전역좌표계로 변환
        angle = compute_beam_angle(start_coord_temp, end_coord_temp)
        T = compute_transformation_matrix(angle)
        F_eq_global = transform_force_to_global(F_eq_local, T)
        
        # 하중 벡터에 추가
        start_dof = dof_map[element.start_node_id]
        end_dof = dof_map[element.end_node_id]
        F_global[start_dof:start_dof+3] += F_eq_global[0:3]
        F_global[end_dof:end_dof+3] += F_eq_global[3:6]
    
    return F_global
