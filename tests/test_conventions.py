"""
부호 규약 변환 레이어 검증 테스트

3가지 케이스로 규약이 올바르게 적용되는지 검증:
1. 단순지지보 + 중앙 집중하중
2. 캔틸레버 + 단부 집중하중
3. 단순지지보 + 등분포하중
"""

import sys
import os
import numpy as np

# 상위 디렉토리 경로 추가
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data.models import Structure, Node, Element, Material, Section, PointLoad, BeamLoad
from main import run_analysis
from conventions import (
    PlotConvention, DEFAULT_PLOT_CONVENTION,
    convert_Mx_core_to_plot, convert_end_forces_core_to_plot
)
from core.forces import compute_sfd_bmd


def create_simple_beam_center_load():
    """단순지지보 + 중앙 집중하중"""
    L = 10.0
    P = 100.0
    
    nodes = [
        Node(id=1, x=0.0, y=0.0, boundary_condition='hinged',
             u_fixed=True, v_fixed=True, theta_fixed=False),
        Node(id=2, x=5.0, y=0.0, boundary_condition='free',
             u_fixed=False, v_fixed=False, theta_fixed=False),
        Node(id=3, x=10.0, y=0.0, boundary_condition='roller',
             u_fixed=False, v_fixed=True, theta_fixed=False),
    ]
    
    material = Material(E=200000000.0)
    section = Section(A=0.1, I=0.01)
    
    elements = [
        Element(id=1, start_node_id=1, end_node_id=2, section=section, material=material),
        Element(id=2, start_node_id=2, end_node_id=3, section=section, material=material),
    ]
    
    point_loads = [PointLoad(node_id=2, Fx=0.0, Fy=-100.0, M=0.0)]
    beam_loads = []
    
    return Structure(nodes=nodes, elements=elements, point_loads=point_loads, beam_loads=beam_loads)


def create_cantilever_tip_load():
    """캔틸레버 + 단부 집중하중"""
    L = 10.0
    P = 100.0
    
    nodes = [
        Node(id=1, x=0.0, y=0.0, boundary_condition='fixed',
             u_fixed=True, v_fixed=True, theta_fixed=True),
        Node(id=2, x=L, y=0.0, boundary_condition='free',
             u_fixed=False, v_fixed=False, theta_fixed=False),
    ]
    
    material = Material(E=200000000.0)
    section = Section(A=0.1, I=0.01)
    
    elements = [
        Element(id=1, start_node_id=1, end_node_id=2, section=section, material=material),
    ]
    
    point_loads = [PointLoad(node_id=2, Fx=0.0, Fy=-P, M=0.0)]
    beam_loads = []
    
    return Structure(nodes=nodes, elements=elements, point_loads=point_loads, beam_loads=beam_loads)


def create_simple_beam_udl():
    """단순지지보 + 등분포하중"""
    L = 10.0
    w = 10.0  # kN/m
    
    nodes = [
        Node(id=1, x=0.0, y=0.0, boundary_condition='hinged',
             u_fixed=True, v_fixed=True, theta_fixed=False),
        Node(id=2, x=L, y=0.0, boundary_condition='roller',
             u_fixed=False, v_fixed=True, theta_fixed=False),
    ]
    
    material = Material(E=200000000.0)
    section = Section(A=0.1, I=0.01)
    
    elements = [
        Element(id=1, start_node_id=1, end_node_id=2, section=section, material=material),
    ]
    
    point_loads = []
    beam_loads = [BeamLoad(element_id=1, load_type='UDL', q_start=w, q_end=None)]
    
    return Structure(nodes=nodes, elements=elements, point_loads=point_loads, beam_loads=beam_loads)


def test_case_1_simple_beam_center_load():
    """
    테스트 케이스 1: 단순지지보 + 중앙 집중하중
    
    검증 사항:
    - BMD는 중앙에서 +최대 (sagging positive 기준)
    - 지점 단부 모멘트는 0
    - 좌우 대칭
    """
    print("\n" + "="*60)
    print("Test Case 1: Simple Beam + Center Point Load")
    print("="*60)
    
    structure = create_simple_beam_center_load()
    analysis = run_analysis(structure)
    
    forces = analysis.get_element_forces()
    
    # 이론값
    L = 10.0
    P = 100.0
    M_max_theory = P * L / 4  # 250 kN·m (sagging, 양수)
    
    print(f"\n[Theoretical Values]")
    print(f"Maximum Moment (center): M_max = {M_max_theory:.2f} kN·m (sagging, positive)")
    print(f"End Moments: M1 = 0, M3 = 0")
    
    print(f"\n[Core Convention Results]")
    for elem_id, force_dict in forces.items():
        print(f"Element {elem_id}:")
        print(f"  M1 (core): {force_dict['M1']:.2f} kN·m")
        print(f"  M2 (core): {force_dict['M2']:.2f} kN·m")
    
    # 플롯 규약으로 변환
    print(f"\n[Plot Convention (SAGGING_POSITIVE) Results]")
    for elem_id, force_dict in forces.items():
        force_plot = convert_end_forces_core_to_plot(
            force_dict, PlotConvention.SAGGING_POSITIVE
        )
        print(f"Element {elem_id}:")
        print(f"  M1 (plot): {force_plot['M1']:.2f} kN·m")
        print(f"  M2 (plot): {force_plot['M2']:.2f} kN·m")
    
    # SFD/BMD 데이터 검증
    print(f"\n[SFD/BMD Data Verification]")
    for elem_id, force_dict in forces.items():
        element = structure.elements[elem_id - 1]
        x, V, M = compute_sfd_bmd(
            element,
            force_dict['F1'], force_dict['V1'], force_dict['M1'],
            force_dict['F2'], force_dict['V2'], force_dict['M2'],
            None
        )
        
        # 플롯 규약으로 변환
        M_plot = convert_Mx_core_to_plot(M, PlotConvention.SAGGING_POSITIVE)
        
        # 중앙 모멘트 확인 (Element 1의 끝점, Element 2의 시작점)
        if elem_id == 1:
            M_center_core = M[-1]  # Element 1 끝점
            M_center_plot = M_plot[-1]
            print(f"Element {elem_id} (end, center):")
            print(f"  M_core: {M_center_core:.2f} kN·m")
            print(f"  M_plot: {M_center_plot:.2f} kN·m (should be +{M_max_theory:.2f})")
            assert abs(M_center_plot - M_max_theory) < 1.0, \
                f"Center moment mismatch: {M_center_plot} vs {M_max_theory}"
        elif elem_id == 2:
            M_center_core = M[0]  # Element 2 시작점
            M_center_plot = M_plot[0]
            print(f"Element {elem_id} (start, center):")
            print(f"  M_core: {M_center_core:.2f} kN·m")
            print(f"  M_plot: {M_center_plot:.2f} kN·m (should be +{M_max_theory:.2f})")
            assert abs(M_center_plot - M_max_theory) < 1.0, \
                f"Center moment mismatch: {M_center_plot} vs {M_max_theory}"
        
        # 지점 모멘트 확인 (0이어야 함)
        if elem_id == 1:
            M_start_core = M[0]
            M_start_plot = M_plot[0]
            print(f"Element {elem_id} (start, support):")
            print(f"  M_core: {M_start_core:.2f} kN·m")
            print(f"  M_plot: {M_start_plot:.2f} kN·m (should be 0)")
            assert abs(M_start_plot) < 0.1, \
                f"Support moment should be 0: {M_start_plot}"
        elif elem_id == 2:
            M_end_core = M[-1]
            M_end_plot = M_plot[-1]
            print(f"Element {elem_id} (end, support):")
            print(f"  M_core: {M_end_core:.2f} kN·m")
            print(f"  M_plot: {M_end_plot:.2f} kN·m (should be 0)")
            assert abs(M_end_plot) < 0.1, \
                f"Support moment should be 0: {M_end_plot}"
    
    print("\n[✓] Test Case 1 PASSED")
    return True


def test_case_2_cantilever_tip_load():
    """
    테스트 케이스 2: 캔틸레버 + 단부 집중하중
    
    검증 사항:
    - 고정단에서 최대 모멘트 (hogging, 음수)
    - sagging positive 기준으로 음수
    """
    print("\n" + "="*60)
    print("Test Case 2: Cantilever + Tip Point Load")
    print("="*60)
    
    structure = create_cantilever_tip_load()
    analysis = run_analysis(structure)
    
    forces = analysis.get_element_forces()
    
    # 이론값
    L = 10.0
    P = 100.0
    M_fixed_theory = -P * L  # -1000 kN·m (hogging, 음수)
    
    print(f"\n[Theoretical Values]")
    print(f"Fixed End Moment: M_fixed = {M_fixed_theory:.2f} kN·m (hogging, negative)")
    
    print(f"\n[Core Convention Results]")
    for elem_id, force_dict in forces.items():
        print(f"Element {elem_id}:")
        print(f"  M1 (core, fixed): {force_dict['M1']:.2f} kN·m")
        print(f"  M2 (core, tip): {force_dict['M2']:.2f} kN·m")
    
    # 플롯 규약으로 변환
    print(f"\n[Plot Convention (SAGGING_POSITIVE) Results]")
    for elem_id, force_dict in forces.items():
        force_plot = convert_end_forces_core_to_plot(
            force_dict, PlotConvention.SAGGING_POSITIVE
        )
        print(f"Element {elem_id}:")
        print(f"  M1 (plot, fixed): {force_plot['M1']:.2f} kN·m (should be {M_fixed_theory:.2f})")
        print(f"  M2 (plot, tip): {force_plot['M2']:.2f} kN·m (should be 0)")
    
    # 검증
    for elem_id, force_dict in forces.items():
        force_plot = convert_end_forces_core_to_plot(
            force_dict, PlotConvention.SAGGING_POSITIVE
        )
        # 고정단 모멘트는 hogging이므로 음수
        assert abs(force_plot['M1'] - M_fixed_theory) < 10.0, \
            f"Fixed end moment mismatch: {force_plot['M1']} vs {M_fixed_theory}"
        # 자유단 모멘트는 0
        assert abs(force_plot['M2']) < 0.1, \
            f"Tip moment should be 0: {force_plot['M2']}"
    
    print("\n[✓] Test Case 2 PASSED")
    return True


def test_case_3_simple_beam_udl():
    """
    테스트 케이스 3: 단순지지보 + 등분포하중
    
    검증 사항:
    - 포물선 BMD
    - 중앙 최대 모멘트 (sagging, 양수)
    """
    print("\n" + "="*60)
    print("Test Case 3: Simple Beam + Uniformly Distributed Load")
    print("="*60)
    
    structure = create_simple_beam_udl()
    analysis = run_analysis(structure)
    
    forces = analysis.get_element_forces()
    
    # 이론값
    L = 10.0
    w = 10.0  # kN/m
    M_max_theory = w * L**2 / 8  # 125 kN·m (sagging, 양수)
    
    print(f"\n[Theoretical Values]")
    print(f"Maximum Moment (center): M_max = {M_max_theory:.2f} kN·m (sagging, positive)")
    
    print(f"\n[Core Convention Results]")
    for elem_id, force_dict in forces.items():
        print(f"Element {elem_id}:")
        print(f"  M1 (core): {force_dict['M1']:.2f} kN·m")
        print(f"  M2 (core): {force_dict['M2']:.2f} kN·m")
    
    # SFD/BMD 데이터 검증
    print(f"\n[SFD/BMD Data Verification]")
    for elem_id, force_dict in forces.items():
        element = structure.elements[elem_id - 1]
        beam_load = structure.beam_loads[0] if structure.beam_loads else None
        
        x, V, M = compute_sfd_bmd(
            element,
            force_dict['F1'], force_dict['V1'], force_dict['M1'],
            force_dict['F2'], force_dict['V2'], force_dict['M2'],
            beam_load
        )
        
        # 플롯 규약으로 변환
        M_plot = convert_Mx_core_to_plot(M, PlotConvention.SAGGING_POSITIVE)
        
        # 중앙 모멘트 확인
        center_idx = len(M) // 2
        M_center_core = M[center_idx]
        M_center_plot = M_plot[center_idx]
        
        print(f"Element {elem_id} (center):")
        print(f"  M_core: {M_center_core:.2f} kN·m")
        print(f"  M_plot: {M_center_plot:.2f} kN·m (should be +{M_max_theory:.2f})")
        
        assert abs(M_center_plot - M_max_theory) < 5.0, \
            f"Center moment mismatch: {M_center_plot} vs {M_max_theory}"
        
        # 지점 모멘트 확인 (0이어야 함)
        M_start_plot = M_plot[0]
        M_end_plot = M_plot[-1]
        print(f"  M_start (plot): {M_start_plot:.2f} kN·m (should be 0)")
        print(f"  M_end (plot): {M_end_plot:.2f} kN·m (should be 0)")
        
        assert abs(M_start_plot) < 0.1, \
            f"Start moment should be 0: {M_start_plot}"
        assert abs(M_end_plot) < 0.1, \
            f"End moment should be 0: {M_end_plot}"
    
    print("\n[✓] Test Case 3 PASSED")
    return True


def run_all_tests():
    """모든 테스트 실행"""
    print("\n" + "="*60)
    print("Sign Convention Conversion Layer Tests")
    print("="*60)
    
    try:
        test_case_1_simple_beam_center_load()
        test_case_2_cantilever_tip_load()
        test_case_3_simple_beam_udl()
        
        print("\n" + "="*60)
        print("ALL TESTS PASSED ✓")
        print("="*60)
        return True
    except AssertionError as e:
        print(f"\n[✗] TEST FAILED: {e}")
        return False
    except Exception as e:
        print(f"\n[✗] ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
