"""
구조해석 결과 시각화 모듈
구조물 형상, 변위, 부재력, 처짐 곡선을 그래프로 표시합니다.
"""

import numpy as np
import matplotlib.pyplot as plt
from typing import Dict, Tuple, List
from data.models import Structure, Node, Element
from conventions import (
    PlotConvention, DEFAULT_PLOT_CONVENTION,
    convert_Mx_core_to_plot, convert_Vx_core_to_plot
)


class StructurePlotter:
    """
    구조해석 결과 시각화 클래스
    """
    
    def __init__(self, structure: Structure, analysis=None, 
                 plot_convention: PlotConvention = DEFAULT_PLOT_CONVENTION):
        """
        초기화
        
        Parameters:
        -----------
        structure : Structure
            구조물 정보
        analysis : BeamAnalysis, optional
            해석 결과 객체
        plot_convention : PlotConvention, optional
            플롯 규약 (기본값: SAGGING_POSITIVE)
        """
        self.structure = structure
        self.analysis = analysis
        self.plot_convention = plot_convention
        self.node_dict = {node.id: node for node in structure.nodes}
        self.element_dict = {elem.id: elem for elem in structure.elements}
        
        # 한글 폰트 설정 (Windows)
        try:
            plt.rcParams['font.family'] = 'Malgun Gothic'
        except:
            plt.rcParams['font.family'] = 'DejaVu Sans'
    
    def plot_structure(self, ax=None, show_node_ids=True, show_element_ids=True,
                      scale=1.0, title="Structure"):
        """
        구조물 형상 그리기
        
        Parameters:
        -----------
        ax : matplotlib.axes.Axes, optional
            축 객체 (None이면 새로 생성)
        show_node_ids : bool
            노드 ID 표시 여부
        show_element_ids : bool
            부재 ID 표시 여부
        scale : float
            스케일 팩터
        title : str
            그래프 제목
        """
        if ax is None:
            fig, ax = plt.subplots(figsize=(12, 6))
        
        # 부재 그리기
        for element in self.structure.elements:
            start_node = self.node_dict[element.start_node_id]
            end_node = self.node_dict[element.end_node_id]
            
            x_coords = [start_node.x, end_node.x]
            y_coords = [start_node.y, end_node.y]
            
            ax.plot(x_coords, y_coords, 'b-', linewidth=2, label='Element' if element.id == 1 else '')
            
            # 부재 ID 표시
            if show_element_ids:
                mid_x = (start_node.x + end_node.x) / 2
                mid_y = (start_node.y + end_node.y) / 2
                ax.text(mid_x, mid_y + 0.5, f'E{element.id}', 
                       ha='center', va='bottom', fontsize=8, color='blue')
        
        # 노드 그리기
        for node in self.structure.nodes:
            # 경계조건에 따라 마커 색상 변경
            if node.v_fixed and node.u_fixed:
                color = 'red'  # 고정
                marker = 's'  # 사각형
            elif node.v_fixed:
                color = 'orange'  # 롤러
                marker = '^'  # 삼각형
            else:
                color = 'black'  # 자유
                marker = 'o'  # 원
            
            ax.plot(node.x, node.y, marker=marker, markersize=8, 
                   color=color, markeredgecolor='black', markeredgewidth=1)
            
            # 노드 ID 표시
            if show_node_ids:
                ax.text(node.x, node.y - 0.5, f'N{node.id}', 
                       ha='center', va='top', fontsize=9, fontweight='bold')
        
        ax.set_xlabel('X (m)', fontsize=10)
        ax.set_ylabel('Y (m)', fontsize=10)
        ax.set_title(title, fontsize=12, fontweight='bold')
        ax.grid(True, alpha=0.3)
        ax.set_aspect('equal', adjustable='box')
        ax.legend(loc='upper right')
        
        return ax
    
    def plot_deformed_shape(self, scale=100, ax=None, title="Deformed Shape"):
        """
        변형된 구조물 형상 그리기
        
        Parameters:
        -----------
        scale : float
            변위 확대 배율
        ax : matplotlib.axes.Axes, optional
            축 객체
        title : str
            그래프 제목
        """
        if self.analysis is None:
            raise ValueError("Analysis results are required. Run analysis first.")
        
        if ax is None:
            fig, ax = plt.subplots(figsize=(12, 6))
        
        displacements = self.analysis.get_node_displacements()
        
        # 원래 형상 그리기 (회색)
        for element in self.structure.elements:
            start_node = self.node_dict[element.start_node_id]
            end_node = self.node_dict[element.end_node_id]
            ax.plot([start_node.x, end_node.x], [start_node.y, end_node.y], 
                   'gray', linewidth=1, linestyle='--', alpha=0.5)
        
        # 변형된 형상 그리기
        for element in self.structure.elements:
            start_node = self.node_dict[element.start_node_id]
            end_node = self.node_dict[element.end_node_id]
            
            # 변위 적용
            u1, v1, _ = displacements[element.start_node_id]
            u2, v2, _ = displacements[element.end_node_id]
            
            x1_def = start_node.x + u1 * scale
            y1_def = start_node.y + v1 * scale
            x2_def = end_node.x + u2 * scale
            y2_def = end_node.y + v2 * scale
            
            ax.plot([x1_def, x2_def], [y1_def, y2_def], 
                   'r-', linewidth=2, label='Deformed' if element.id == 1 else '')
        
        # 변형된 노드 그리기
        for node in self.structure.nodes:
            u, v, _ = displacements[node.id]
            ax.plot(node.x + u * scale, node.y + v * scale, 
                   'ro', markersize=6, alpha=0.7)
        
        ax.set_xlabel('X (m)', fontsize=10)
        ax.set_ylabel('Y (m)', fontsize=10)
        ax.set_title(f"{title} (Displacement scale: {scale}x)", fontsize=12, fontweight='bold')
        ax.grid(True, alpha=0.3)
        ax.set_aspect('equal', adjustable='box')
        ax.legend(loc='upper right')
        
        return ax
    
    def plot_deflection(self, element_id=None, ax=None, title="Deflection Curve"):
        """
        처짐 곡선 그리기
        
        Parameters:
        -----------
        element_id : int, optional
            특정 부재 ID (None이면 모든 부재)
        ax : matplotlib.axes.Axes, optional
            축 객체
        title : str
            그래프 제목
        """
        if self.analysis is None:
            raise ValueError("Analysis results are required. Run analysis first.")
        
        if ax is None:
            fig, ax = plt.subplots(figsize=(12, 6))
        
        deflections = self.analysis.get_element_deflections()
        
        elements_to_plot = [elem for elem in self.structure.elements 
                           if element_id is None or elem.id == element_id]
        
        x_global_all = []
        v_global_all = []
        
        for element in elements_to_plot:
            if element.id not in deflections:
                continue
            
            x_local, v_local = deflections[element.id]
            start_node = self.node_dict[element.start_node_id]
            
            # 국부 좌표를 전역 좌표로 변환
            x_global = start_node.x + x_local
            v_global = v_local  # 처짐은 y 방향
            
            x_global_all.extend(x_global)
            v_global_all.extend(v_global)
            
            ax.plot(x_global, v_global, linewidth=2, 
                   label=f'Element {element.id}')
        
        ax.axhline(y=0, color='k', linestyle='--', linewidth=0.5, alpha=0.5)
        ax.set_xlabel('X (m)', fontsize=10)
        ax.set_ylabel('Deflection v (m)', fontsize=10)
        ax.set_title(title, fontsize=12, fontweight='bold')
        ax.grid(True, alpha=0.3)
        ax.legend(loc='best')
        
        return ax
    
    def plot_sfd_bmd(self, element_id=None, ax=None, title="SFD & BMD"):
        """
        전단력도(SFD) 및 휨모멘트도(BMD) 그리기
        
        Parameters:
        -----------
        element_id : int, optional
            특정 부재 ID (None이면 모든 부재)
        ax : matplotlib.axes.Axes, optional
            축 객체 (2개 서브플롯)
        title : str
            그래프 제목
        """
        if self.analysis is None:
            raise ValueError("Analysis results are required. Run analysis first.")
        
        from core.forces import compute_sfd_bmd
        
        elements_to_plot = [elem for elem in self.structure.elements 
                           if element_id is None or elem.id == element_id]
        
        if ax is None:
            fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 8), sharex=True)
        else:
            ax1, ax2 = ax
        
        forces = self.analysis.get_element_forces()
        
        for element in elements_to_plot:
            if element.id not in forces:
                continue
            
            force_dict = forces[element.id]
            start_node = self.node_dict[element.start_node_id]
            
            # 부재하중 찾기
            beam_load = None
            for bl in self.structure.beam_loads:
                if bl.element_id == element.id:
                    beam_load = bl
                    break
            
            # SFD/BMD 계산
            x, V, M = compute_sfd_bmd(
                element,
                force_dict['F1'], force_dict['V1'], force_dict['M1'],
                force_dict['F2'], force_dict['V2'], force_dict['M2'],
                beam_load
            )
            
            # 전역 좌표로 변환
            x_global = start_node.x + x
            
            # 규약 변환 레이어를 통한 변환
            V_plot = convert_Vx_core_to_plot(V, self.plot_convention)
            M_plot = convert_Mx_core_to_plot(M, self.plot_convention)
            
            # 전단력도
            ax1.plot(x_global, V_plot, linewidth=2, label=f'Element {element.id}')
            ax1.axhline(y=0, color='k', linestyle='--', linewidth=0.5, alpha=0.5)
            
            # 휨모멘트도 (플롯 규약 적용됨)
            ax2.plot(x_global, M_plot, linewidth=2, label=f'Element {element.id}')
            ax2.axhline(y=0, color='k', linestyle='--', linewidth=0.5, alpha=0.5)
        
        ax1.set_ylabel('Shear Force V (kN)', fontsize=10)
        ax1.set_title('Shear Force Diagram (SFD)', fontsize=11, fontweight='bold')
        ax1.grid(True, alpha=0.3)
        ax1.legend(loc='best')
        
        ax2.set_xlabel('X (m)', fontsize=10)
        ax2.set_ylabel('Bending Moment M (kN·m)', fontsize=10)
        ax2.set_title('Bending Moment Diagram (BMD)', fontsize=11, fontweight='bold')
        ax2.grid(True, alpha=0.3)
        ax2.legend(loc='best')
        
        if ax is None:
            plt.suptitle(title, fontsize=12, fontweight='bold', y=0.995)
            plt.tight_layout()
        
        return (ax1, ax2)
    
    def plot_all(self, save_path=None, dpi=150):
        """
        모든 그래프를 한 번에 그리기
        
        Parameters:
        -----------
        save_path : str, optional
            저장 경로 (None이면 표시만)
        dpi : int
            해상도
        """
        fig = plt.figure(figsize=(16, 10))
        
        # 구조물 형상
        ax1 = plt.subplot(2, 3, 1)
        self.plot_structure(ax=ax1, title="Original Structure")
        
        # 변형된 형상
        ax2 = plt.subplot(2, 3, 2)
        self.plot_deformed_shape(ax=ax2, scale=100, title="Deformed Shape")
        
        # 처짐 곡선
        ax3 = plt.subplot(2, 3, 3)
        self.plot_deflection(ax=ax3, title="Deflection Curve")
        
        # 전단력도
        ax4 = plt.subplot(2, 3, 4)
        forces = self.analysis.get_element_forces() if self.analysis else {}
        for element in self.structure.elements:
            if element.id in forces:
                force_dict = forces[element.id]
                start_node = self.node_dict[element.start_node_id]
                from core.forces import compute_sfd_bmd
                
                # 부재하중 찾기
                beam_load = None
                for bl in self.structure.beam_loads:
                    if bl.element_id == element.id:
                        beam_load = bl
                        break
                
                x, V, M = compute_sfd_bmd(
                    element,
                    force_dict['F1'], force_dict['V1'], force_dict['M1'],
                    force_dict['F2'], force_dict['V2'], force_dict['M2'],
                    beam_load
                )
                x_global = start_node.x + x
                # 규약 변환 레이어를 통한 변환
                V_plot = convert_Vx_core_to_plot(V, self.plot_convention)
                ax4.plot(x_global, V_plot, linewidth=2, label=f'Element {element.id}')
        ax4.set_xlabel('X (m)', fontsize=10)
        ax4.set_ylabel('Shear Force V (kN)', fontsize=10)
        ax4.set_title('Shear Force Diagram (SFD)', fontsize=11, fontweight='bold')
        ax4.grid(True, alpha=0.3)
        ax4.legend(loc='best')
        ax4.axhline(y=0, color='k', linestyle='--', linewidth=0.5, alpha=0.5)
        
        # 휨모멘트도
        ax5 = plt.subplot(2, 3, 5)
        for element in self.structure.elements:
            if element.id in forces:
                force_dict = forces[element.id]
                start_node = self.node_dict[element.start_node_id]
                from core.forces import compute_sfd_bmd
                
                # 부재하중 찾기
                beam_load = None
                for bl in self.structure.beam_loads:
                    if bl.element_id == element.id:
                        beam_load = bl
                        break
                
                x, V, M = compute_sfd_bmd(
                    element,
                    force_dict['F1'], force_dict['V1'], force_dict['M1'],
                    force_dict['F2'], force_dict['V2'], force_dict['M2'],
                    beam_load
                )
                x_global = start_node.x + x
                # 규약 변환 레이어를 통한 변환
                M_plot = convert_Mx_core_to_plot(M, self.plot_convention)
                ax5.plot(x_global, M_plot, linewidth=2, label=f'Element {element.id}')
        ax5.set_xlabel('X (m)', fontsize=10)
        ax5.set_ylabel('Bending Moment M (kN·m)', fontsize=10)
        ax5.set_title('Bending Moment Diagram (BMD)', fontsize=11, fontweight='bold')
        ax5.grid(True, alpha=0.3)
        ax5.legend(loc='best')
        ax5.axhline(y=0, color='k', linestyle='--', linewidth=0.5, alpha=0.5)
        
        # 요약 정보
        ax6 = plt.subplot(2, 3, 6)
        ax6.axis('off')
        self._plot_summary(ax6)
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=dpi, bbox_inches='tight')
            print(f"Graph saved to: {save_path}")
        else:
            plt.show()
    
    def _plot_summary(self, ax):
        """요약 정보 텍스트 표시"""
        if self.analysis is None:
            ax.text(0.1, 0.5, "No analysis results", fontsize=12)
            return
        
        displacements = self.analysis.get_node_displacements()
        forces = self.analysis.get_element_forces()
        
        summary_text = "Analysis Summary\n" + "="*30 + "\n\n"
        
        # 최대 처짐
        max_deflection = 0.0
        max_def_node = None
        for node_id, (u, v, theta) in displacements.items():
            if abs(v) > abs(max_deflection):
                max_deflection = v
                max_def_node = node_id
        
        summary_text += f"Max Deflection:\n"
        summary_text += f"  Node {max_def_node}: {max_deflection:.6f} m\n\n"
        
        # 최대 모멘트
        max_moment = 0.0
        max_moment_elem = None
        for elem_id, force_dict in forces.items():
            for key in ['M1', 'M2']:
                if abs(force_dict[key]) > abs(max_moment):
                    max_moment = force_dict[key]
                    max_moment_elem = elem_id
        
        summary_text += f"Max Moment:\n"
        summary_text += f"  Element {max_moment_elem}: {max_moment:.2f} kN·m\n\n"
        
        # 반력
        summary_text += "Reactions:\n"
        for node in self.structure.nodes:
            if node.v_fixed:
                # 해당 노드에 연결된 부재 찾기
                for element in self.structure.elements:
                    if element.start_node_id == node.id and element.id in forces:
                        R = abs(forces[element.id]['V1'])
                        summary_text += f"  Node {node.id}: {R:.2f} kN\n"
                        break
                    elif element.end_node_id == node.id and element.id in forces:
                        R = abs(forces[element.id]['V2'])
                        summary_text += f"  Node {node.id}: {R:.2f} kN\n"
                        break
        
        ax.text(0.1, 0.95, summary_text, fontsize=10, family='monospace',
               verticalalignment='top', transform=ax.transAxes)


def plot_analysis_results(structure: Structure, analysis, save_path=None,
                         plot_convention: PlotConvention = DEFAULT_PLOT_CONVENTION):
    """
    해석 결과를 시각화하는 편의 함수
    
    Parameters:
    -----------
    structure : Structure
        구조물 정보
    analysis : BeamAnalysis
        해석 결과 객체
    save_path : str, optional
        저장 경로
    plot_convention : PlotConvention, optional
        플롯 규약 (기본값: SAGGING_POSITIVE)
    """
    plotter = StructurePlotter(structure, analysis, plot_convention=plot_convention)
    plotter.plot_all(save_path=save_path)
