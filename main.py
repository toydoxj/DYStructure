"""
2D 보 요소 구조해석 프로그램
강성 매트릭스법을 이용한 구조해석 메인 모듈
"""

import numpy as np
from typing import Dict, List, Tuple

from data.models import Structure, Node, Element, Material, Section, PointLoad, BeamLoad
from core.element import compute_element_stiffness, compute_beam_angle, compute_element_length
from core.transformation import compute_transformation_matrix, transform_to_global, transform_displacement_to_local
from core.assembly import assemble_global_stiffness, assemble_load_vector, get_node_dof_indices
from core.boundary import apply_boundary_conditions
from core.solver import solve_displacements, get_node_displacement
from core.forces import compute_element_forces, compute_sfd_bmd
from core.deflection import compute_deflection
from utils.validation import validate_structure


class BeamAnalysis:
    """
    2D 보 요소 구조해석 클래스
    """
    
    def __init__(self, structure: Structure):
        """
        초기화
        
        Parameters:
        -----------
        structure : Structure
            구조물 정보
        """
        self.structure = structure
        self.dof_map = None
        self.K_global = None
        self.F_global = None
        self.u_full = None
        self.results = {}
        
        # 입력 검증
        errors = validate_structure(structure)
        if errors:
            raise ValueError(f"입력 데이터 오류:\n" + "\n".join(errors))
    
    
    def analyze(self):
        """
        구조해석 수행
        
        전체 해석 프로세스를 실행합니다.
        """
        # 1. 전역 강성 매트릭스 조립
        self.K_global, self.dof_map = assemble_global_stiffness(self.structure)
        
        # 2. 하중 벡터 조립
        self.F_global = assemble_load_vector(self.structure, self.dof_map)
        
        # 3. 경계조건 적용
        K_reduced, F_reduced, free_dofs = apply_boundary_conditions(
            self.K_global, self.F_global, self.structure, self.dof_map
        )
        
        # 4. 변위 계산
        self.u_full = solve_displacements(
            K_reduced, F_reduced, free_dofs, self.structure, self.dof_map
        )
        
        # 5. 부재력 계산은 get_element_forces()에서 필요시 수행
        # 6. 처짐 계산은 get_element_deflections()에서 필요시 수행
    
    
    def get_node_displacements(self) -> Dict[int, Tuple[float, float, float]]:
        """
        모든 노드의 변위 반환
        
        Returns:
        --------
        displacements : Dict[int, Tuple[float, float, float]]
            {node_id: (u, v, theta)}
        """
        if self.u_full is None:
            raise ValueError("해석이 수행되지 않았습니다. analyze()를 먼저 호출하세요.")
        
        displacements = {}
        for node in self.structure.nodes:
            u, v, theta = get_node_displacement(node.id, self.u_full, self.dof_map)
            displacements[node.id] = (u, v, theta)
        
        return displacements
    
    
    def get_element_forces(self) -> Dict[int, Dict[str, float]]:
        """
        모든 부재의 부재력 반환
        
        Returns:
        --------
        forces : Dict[int, Dict[str, float]]
            {element_id: {'F1': ..., 'V1': ..., 'M1': ..., 'F2': ..., 'V2': ..., 'M2': ...}}
        """
        if self.u_full is None:
            raise ValueError("해석이 수행되지 않았습니다. analyze()를 먼저 호출하세요.")
        
        node_dict = {node.id: node for node in self.structure.nodes}
        forces = {}
        
        for element in self.structure.elements:
            # 시작/끝 노드 좌표
            start_node = node_dict[element.start_node_id]
            end_node = node_dict[element.end_node_id]
            start_coord = (start_node.x, start_node.y)
            end_coord = (end_node.x, end_node.y)
            
            # 부재 길이 계산 및 저장
            if element.length is None:
                element.length = compute_element_length(start_coord, end_coord)
            
            # 부재 각도
            angle = compute_beam_angle(start_coord, end_coord)
            
            # 변환 매트릭스
            T = compute_transformation_matrix(angle)
            
            # 전역좌표계 변위 추출
            start_dof = self.dof_map[element.start_node_id]
            end_dof = self.dof_map[element.end_node_id]
            u_global = np.concatenate([
                self.u_full[start_dof:start_dof+3],
                self.u_full[end_dof:end_dof+3]
            ])
            
            # 국부좌표계 변위로 변환
            u_local = transform_displacement_to_local(u_global, T)
            
            # 국부좌표계 강성 매트릭스
            K_local = compute_element_stiffness(element, start_coord, end_coord)
            
            # 부재력 계산
            F1, V1, M1, F2, V2, M2 = compute_element_forces(element, u_local, K_local)
            
            forces[element.id] = {
                'F1': F1, 'V1': V1, 'M1': M1,
                'F2': F2, 'V2': V2, 'M2': M2
            }
        
        return forces
    
    
    def get_element_deflections(self, n_points: int = 100) -> Dict[int, Tuple[np.ndarray, np.ndarray]]:
        """
        모든 부재의 처짐 곡선 반환
        
        Parameters:
        -----------
        n_points : int
            부재 내 계산 점 수
        
        Returns:
        --------
        deflections : Dict[int, Tuple[np.ndarray, np.ndarray]]
            {element_id: (x, v)}
        """
        if self.u_full is None:
            raise ValueError("해석이 수행되지 않았습니다. analyze()를 먼저 호출하세요.")
        
        node_dict = {node.id: node for node in self.structure.nodes}
        deflections = {}
        
        for element in self.structure.elements:
            # 시작/끝 노드 좌표
            start_node = node_dict[element.start_node_id]
            end_node = node_dict[element.end_node_id]
            start_coord = (start_node.x, start_node.y)
            end_coord = (end_node.x, end_node.y)
            
            # 부재 길이
            if element.length is None:
                element.length = compute_element_length(start_coord, end_coord)
            
            # 부재 각도
            angle = compute_beam_angle(start_coord, end_coord)
            
            # 변환 매트릭스
            T = compute_transformation_matrix(angle)
            
            # 전역좌표계 변위 추출
            start_dof = self.dof_map[element.start_node_id]
            end_dof = self.dof_map[element.end_node_id]
            u_global = np.concatenate([
                self.u_full[start_dof:start_dof+3],
                self.u_full[end_dof:end_dof+3]
            ])
            
            # 국부좌표계 변위로 변환
            u_local = transform_displacement_to_local(u_global, T)
            
            # 부재하중 찾기
            beam_load = None
            for bl in self.structure.beam_loads:
                if bl.element_id == element.id:
                    beam_load = bl
                    break
            
            # 처짐 계산
            x, v = compute_deflection(element, u_local, beam_load, n_points)
            deflections[element.id] = (x, v)
        
        return deflections


def run_analysis(structure: Structure) -> BeamAnalysis:
    """
    구조해석 실행 함수
    
    Parameters:
    -----------
    structure : Structure
        구조물 정보
    
    Returns:
    --------
    analysis : BeamAnalysis
        해석 결과를 포함한 분석 객체
    """
    analysis = BeamAnalysis(structure)
    analysis.analyze()
    return analysis
