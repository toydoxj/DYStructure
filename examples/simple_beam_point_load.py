"""
단순지지보 중앙 집중하중 예제
단순지지보 중앙에 집중하중이 작용하는 경우
"""

import sys
import os

# 상위 디렉토리 경로 추가
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data.models import Structure, Node, Element, Material, Section, PointLoad, BeamLoad
from main import run_analysis
from visualization.plotter import plot_analysis_results


def create_simple_beam_point_load_example():
    """
    단순지지보 중앙 집중하중 예제 생성
    
    길이 L = 10m
    중앙 집중하중 P = 100 kN
    E = 200,000,000 kN/m² (200 GPa)
    I = 0.01 m⁴
    A = 0.1 m²
    
    이론값:
    - 중앙 처짐: v_max = P*L³/(48*E*I) = 100*10³/(48*200000000*0.01) = 0.0104167 m
    - 최대 모멘트: M_max = P*L/4 = 100*10/4 = 250 kN·m
    - 반력: R = P/2 = 50 kN (양쪽 각각)
    """
    # 노드 정의
    # 노드 1: 왼쪽 지지점 (x=0)
    # 노드 2: 중앙 (x=5m) - 집중하중 작용점
    # 노드 3: 오른쪽 지지점 (x=10m)
    nodes = [
        Node(id=1, x=0.0, y=0.0, boundary_condition='hinged', 
             u_fixed=True, v_fixed=True, theta_fixed=False),  # 왼쪽 지지점 (힌지) - u, v 고정
        Node(id=2, x=5.0, y=0.0, boundary_condition='free',
             u_fixed=False, v_fixed=False, theta_fixed=False),  # 중앙 (자유)
        Node(id=3, x=10.0, y=0.0, boundary_condition='roller',
             u_fixed=False, v_fixed=True, theta_fixed=False),  # 오른쪽 지지점 (롤러) - v만 고정
    ]
    
    # 재료 정의
    material = Material(E=200000000.0)  # 200 GPa
    
    # 단면 정의
    section = Section(A=0.1, I=0.01)
    
    # 부재 정의 (2개의 부재로 분할)
    elements = [
        Element(id=1, start_node_id=1, end_node_id=2, 
                section=section, material=material),  # 왼쪽 반
        Element(id=2, start_node_id=2, end_node_id=3, 
                section=section, material=material),  # 오른쪽 반
    ]
    
    # 하중 정의
    # 중앙 노드(노드 2)에 수직 하향 집중하중 100 kN
    point_loads = [
        PointLoad(node_id=2, Fx=0.0, Fy=-100.0, M=0.0)  # -100 kN (하향)
    ]
    
    beam_loads = []  # 부재하중 없음
    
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
    print("Simple Beam - Center Point Load Example")
    print("=" * 60)
    
    # 구조물 생성
    structure = create_simple_beam_point_load_example()
    
    # 이론값 계산
    L = 10.0  # 보 길이 (m)
    P = 100.0  # 집중하중 (kN)
    E = 200000000.0  # 탄성계수 (kN/m²)
    I = 0.01  # 단면 2차모멘트 (m⁴)
    
    v_max_theory = P * L**3 / (48 * E * I)  # 중앙 처짐
    M_max_theory = P * L / 4  # 최대 모멘트
    R_theory = P / 2  # 반력
    
    print(f"\n[Input Conditions]")
    print(f"Beam Length: L = {L} m")
    print(f"Point Load: P = {P} kN (center, downward)")
    print(f"Young's Modulus: E = {E/1e6:.0f} GPa")
    print(f"Moment of Inertia: I = {I} m^4")
    
    print(f"\n[Theoretical Values]")
    print(f"Center Deflection: v_max = {v_max_theory:.6f} m")
    print(f"Maximum Moment: M_max = {M_max_theory:.2f} kN·m")
    print(f"Reaction: R = {R_theory:.2f} kN (each side)")
    
    # 해석 실행
    try:
        analysis = run_analysis(structure)
        
        # 결과 출력
        print("\n" + "=" * 60)
        print("[Analysis Results]")
        print("=" * 60)
        
        print("\n[Node Displacements]")
        displacements = analysis.get_node_displacements()
        for node_id, (u, v, theta) in displacements.items():
            print(f"Node {node_id}: u = {u:.6f} m, v = {v:.6f} m, theta = {theta:.6f} rad")
        
        # 중앙 처짐 비교
        if 2 in displacements:
            v_center = displacements[2][1]  # 노드 2의 v 변위
            # 하향 하중이므로 처짐은 음수 (이론값도 음수로 계산)
            v_max_theory_actual = -v_max_theory  # 하향 하중이므로 음수
            error = abs(v_center - v_max_theory_actual) / abs(v_max_theory_actual) * 100
            print(f"\nCenter Deflection Comparison:")
            print(f"  Analysis: {v_center:.6f} m")
            print(f"  Theory:   {v_max_theory_actual:.6f} m (downward load)")
            print(f"  Error:    {error:.2f} %")
        
        print("\n[Element Forces]")
        forces = analysis.get_element_forces()
        for elem_id, force_dict in forces.items():
            print(f"Element {elem_id}:")
            print(f"  Start: F = {force_dict['F1']:.2f} kN, "
                  f"V = {force_dict['V1']:.2f} kN, M = {force_dict['M1']:.2f} kN·m")
            print(f"  End:   F = {force_dict['F2']:.2f} kN, "
                  f"V = {force_dict['V2']:.2f} kN, M = {force_dict['M2']:.2f} kN·m")
        
        # 반력 확인 (노드 1, 3의 전단력)
        print("\n[Reaction Forces]")
        if 1 in forces:  # 부재 1이 존재하는지 확인
            # 노드 1의 반력 (부재 1의 시작점 전단력)
            # 전단력 V1이 양수면 반력은 하향(음수), 하지만 반력은 보통 절댓값으로 표시
            R1 = abs(forces[1]['V1'])  # 반력은 전단력의 절댓값
            print(f"Left Reaction (Node 1): R1 = {R1:.2f} kN (Theory: {R_theory:.2f} kN)")
        if 2 in forces:  # 부재 2가 존재하는지 확인
            # 노드 3의 반력 (부재 2의 끝점 전단력)
            R3 = abs(forces[2]['V2'])  # 반력은 전단력의 절댓값
            print(f"Right Reaction (Node 3): R3 = {R3:.2f} kN (Theory: {R_theory:.2f} kN)")
        
        # 최대 모멘트 확인
        print("\n[Maximum Moment Check]")
        max_moment = 0.0
        for elem_id, force_dict in forces.items():
            max_moment = max(max_moment, abs(force_dict['M1']), abs(force_dict['M2']))
        print(f"Analysis: M_max = {max_moment:.2f} kN·m")
        print(f"Theory:   M_max = {M_max_theory:.2f} kN·m")
        if max_moment > 0:
            error = abs(max_moment - M_max_theory) / M_max_theory * 100
            print(f"Error:    {error:.2f} %")
        
        # 결과 시각화
        print("\n" + "=" * 60)
        print("[Generating Visualization...]")
        print("=" * 60)
        try:
            plot_analysis_results(structure, analysis, save_path="beam_analysis_results.png")
            print("Visualization saved to: beam_analysis_results.png")
        except Exception as viz_error:
            print(f"Visualization error: {viz_error}")
            import traceback
            traceback.print_exc()
        
    except Exception as e:
        print(f"\n[Error] {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
