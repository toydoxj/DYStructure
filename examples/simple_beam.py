"""
단순보 검증 예제
단순지지보에 등분포하중이 작용하는 경우
"""

import sys
import os

# 상위 디렉토리 경로 추가
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data.models import Structure, Node, Element, Material, Section, PointLoad, BeamLoad
from main import run_analysis


def create_simple_beam_example():
    """
    단순지지보 예제 생성
    
    길이 L = 10m
    등분포하중 q = 10 kN/m
    E = 200,000,000 kN/m² (200 GPa)
    I = 0.01 m⁴
    A = 0.1 m²
    """
    # 노드 정의
    nodes = [
        Node(id=1, x=0.0, y=0.0, boundary_condition='hinged', 
             u_fixed=False, v_fixed=True, theta_fixed=False),  # 왼쪽 지지점 (힌지)
        Node(id=2, x=10.0, y=0.0, boundary_condition='roller',
             u_fixed=False, v_fixed=True, theta_fixed=False),  # 오른쪽 지지점 (롤러)
    ]
    
    # 재료 정의
    material = Material(E=200000000.0)  # 200 GPa
    
    # 단면 정의
    section = Section(A=0.1, I=0.01)
    
    # 부재 정의
    elements = [
        Element(id=1, start_node_id=1, end_node_id=2, 
                section=section, material=material)
    ]
    
    # 하중 정의
    point_loads = []  # 절점하중 없음
    
    beam_loads = [
        BeamLoad(element_id=1, load_type='UDL', q_start=10.0)  # 10 kN/m
    ]
    
    # 구조물 생성
    structure = Structure(
        nodes=nodes,
        elements=elements,
        point_loads=point_loads,
        beam_loads=beam_loads
    )
    
    return structure


def main():
    """
    예제 실행
    """
    print("=" * 60)
    print("단순지지보 검증 예제")
    print("=" * 60)
    
    # 구조물 생성
    structure = create_simple_beam_example()
    
    # 해석 실행
    try:
        analysis = run_analysis(structure)
        
        # 결과 출력
        print("\n[해석 완료]")
        print("\n[절점 변위]")
        displacements = analysis.get_node_displacements()
        for node_id, (u, v, theta) in displacements.items():
            print(f"노드 {node_id}: u = {u:.6f} m, v = {v:.6f} m, θ = {theta:.6f} rad")
        
        print("\n[부재력]")
        forces = analysis.get_element_forces()
        for elem_id, force_dict in forces.items():
            print(f"부재 {elem_id}:")
            print(f"  시작점: F = {force_dict['F1']:.2f} kN, "
                  f"V = {force_dict['V1']:.2f} kN, M = {force_dict['M1']:.2f} kN·m")
            print(f"  끝점:   F = {force_dict['F2']:.2f} kN, "
                  f"V = {force_dict['V2']:.2f} kN, M = {force_dict['M2']:.2f} kN·m")
        
        print("\n[이론값 비교]")
        print("중앙 처짐 (v_max): 이론값 = q*L⁴/(384*E*I)")
        print("최대 모멘트: 이론값 = q*L²/8")
        
    except Exception as e:
        print(f"\n[오류 발생] {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
