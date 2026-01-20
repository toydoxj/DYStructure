"""
입력 검증 모듈
구조물 입력 데이터의 유효성을 검증합니다.
"""

from typing import List
from data.models import Structure, Node, Element


def validate_structure(structure: Structure) -> List[str]:
    """
    구조물 입력 데이터 검증
    
    Parameters:
    -----------
    structure : Structure
        구조물 정보
    
    Returns:
    --------
    errors : List[str]
        검증 오류 메시지 리스트 (오류 없으면 빈 리스트)
    """
    errors = []
    
    # 노드 ID 딕셔너리 생성
    node_ids = {node.id for node in structure.nodes}
    
    # 각 노드 검증
    for node in structure.nodes:
        errors.extend(validate_node(node))
    
    # 각 부재 검증
    for element in structure.elements:
        errors.extend(validate_element(element, structure.nodes))
        
        # 부재가 존재하지 않는 노드를 참조하는지 검사
        if element.start_node_id not in node_ids:
            errors.append(f"부재 {element.id}: 시작 노드 {element.start_node_id}가 존재하지 않습니다.")
        if element.end_node_id not in node_ids:
            errors.append(f"부재 {element.id}: 끝 노드 {element.end_node_id}가 존재하지 않습니다.")
        
        # 재료/단면 성능 검사
        if element.material.E <= 0:
            errors.append(f"부재 {element.id}: 탄성계수 E가 양수가 아닙니다.")
        if element.section.A <= 0:
            errors.append(f"부재 {element.id}: 단면적 A가 양수가 아닙니다.")
        if element.section.I <= 0:
            errors.append(f"부재 {element.id}: 단면 2차모멘트 I가 양수가 아닙니다.")
    
    # 하중 검증
    for point_load in structure.point_loads:
        if point_load.node_id not in node_ids:
            errors.append(f"절점하중: 노드 {point_load.node_id}가 존재하지 않습니다.")
    
    element_ids = {elem.id for elem in structure.elements}
    for beam_load in structure.beam_loads:
        if beam_load.element_id not in element_ids:
            errors.append(f"부재하중: 부재 {beam_load.element_id}가 존재하지 않습니다.")
    
    return errors


def validate_node(node: Node) -> List[str]:
    """
    노드 정보 검증
    
    Parameters:
    -----------
    node : Node
        노드 정보
    
    Returns:
    --------
    errors : List[str]
        검증 오류 메시지 리스트
    """
    errors = []
    
    # 좌표가 유효한 숫자인지 검사
    if not isinstance(node.x, (int, float)) or not isinstance(node.y, (int, float)):
        errors.append(f"노드 {node.id}: 좌표가 유효한 숫자가 아닙니다.")
    
    # 경계조건이 유효한 값인지 검사
    valid_bc = ['fixed', 'hinged', 'free', 'roller']
    if node.boundary_condition not in valid_bc:
        errors.append(f"노드 {node.id}: 경계조건 '{node.boundary_condition}'이 유효하지 않습니다. (가능한 값: {valid_bc})")
    
    return errors


def validate_element(element: Element, nodes: List[Node]) -> List[str]:
    """
    부재 정보 검증
    
    Parameters:
    -----------
    element : Element
        부재 정보
    nodes : List[Node]
        노드 리스트
    
    Returns:
    --------
    errors : List[str]
        검증 오류 메시지 리스트
    """
    errors = []
    
    # 노드 딕셔너리 생성
    node_dict = {node.id: node for node in nodes}
    
    # 시작/끝 노드가 존재하는지 검사
    if element.start_node_id in node_dict and element.end_node_id in node_dict:
        start_node = node_dict[element.start_node_id]
        end_node = node_dict[element.end_node_id]
        
        # 시작/끝 노드가 같은지 검사 (길이 0)
        if element.start_node_id == element.end_node_id:
            errors.append(f"부재 {element.id}: 시작 노드와 끝 노드가 같습니다 (길이 0).")
        else:
            # 부재 길이 계산 및 검사
            from core.element import compute_element_length
            start_coord = (start_node.x, start_node.y)
            end_coord = (end_node.x, end_node.y)
            length = compute_element_length(start_coord, end_coord)
            if length < 1e-10:
                errors.append(f"부재 {element.id}: 부재 길이가 거의 0입니다.")
    
    return errors
