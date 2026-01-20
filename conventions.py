"""
부호 규약 정의 및 변환 레이어 모듈

해석 코어 규약(LOCAL/CORE)과 도면 표시 규약(PLOT/BMD)을 분리하고,
이들 간의 변환을 담당하는 단일 변환 레이어를 제공합니다.
"""

import numpy as np
from enum import Enum
from typing import Tuple, Dict, Optional
from data.models import Element


class PlotConvention(Enum):
    """
    플롯 규약 옵션
    
    - SAGGING_POSITIVE: Sagging moment를 양수로 표시 (일반적인 BMD 규약)
    - HOGGING_POSITIVE: Hogging moment를 양수로 표시
    """
    SAGGING_POSITIVE = "sagging_positive"
    HOGGING_POSITIVE = "hogging_positive"


# 기본 플롯 규약
DEFAULT_PLOT_CONVENTION = PlotConvention.SAGGING_POSITIVE


# ============================================================================
# 코어 규약 정의 (문서화용 상수)
# ============================================================================

class CoreConvention:
    """
    해석 코어 규약 정의
    
    이 클래스는 코어 규약의 정의를 문서화하기 위한 것입니다.
    실제 변환 로직은 아래 변환 함수들에 구현되어 있습니다.
    """
    
    # 자유도 순서
    DOF_ORDER = ['u', 'v', 'θ']
    
    # 부호 규약
    # - v: 위쪽 변위가 양수
    # - θ: 반시계 방향 회전이 양수
    # - V: 위쪽 전단력이 양수
    # - M: 반시계 방향 모멘트가 양수
    
    @staticmethod
    def get_description() -> str:
        """코어 규약 설명 반환"""
        return """
        Core Convention (LOCAL/CORE):
        - Local x-axis: along element (i → j)
        - Local y-axis: perpendicular to element (counter-clockwise 90° from x)
        - v: positive upward
        - θ: positive counter-clockwise (about z-axis)
        - V: positive upward
        - M: positive counter-clockwise (about z-axis)
        """


# ============================================================================
# 변환 함수: 코어 규약 → 플롯 규약
# ============================================================================

def convert_end_forces_core_to_plot(
    end_forces_core: Dict[str, float],
    plot_convention: PlotConvention = DEFAULT_PLOT_CONVENTION
) -> Dict[str, float]:
    """
    부재 단부력을 코어 규약에서 플롯 규약으로 변환
    
    Parameters:
    -----------
    end_forces_core : Dict[str, float]
        코어 규약 단부력
        Keys: 'F1', 'V1', 'M1', 'F2', 'V2', 'M2'
    plot_convention : PlotConvention
        플롯 규약 옵션
    
    Returns:
    --------
    end_forces_plot : Dict[str, float]
        플롯 규약 단부력
        Keys: 'F1', 'V1', 'M1', 'F2', 'V2', 'M2'
    """
    end_forces_plot = {}
    
    # 축력과 전단력은 변환 불필요 (일반적으로)
    end_forces_plot['F1'] = end_forces_core['F1']
    end_forces_plot['F2'] = end_forces_core['F2']
    end_forces_plot['V1'] = end_forces_core['V1']
    end_forces_plot['V2'] = end_forces_core['V2']
    
    # 모멘트만 규약에 따라 변환
    if plot_convention == PlotConvention.SAGGING_POSITIVE:
        # Sagging positive: 코어 규약의 반시계 방향(양수) = hogging
        # 따라서 sagging(시계 방향)을 양수로 만들려면 부호 반전
        end_forces_plot['M1'] = -end_forces_core['M1']
        end_forces_plot['M2'] = -end_forces_core['M2']
    elif plot_convention == PlotConvention.HOGGING_POSITIVE:
        # Hogging positive: 코어 규약의 반시계 방향(양수) = hogging
        # 따라서 부호 유지
        end_forces_plot['M1'] = end_forces_core['M1']
        end_forces_plot['M2'] = end_forces_core['M2']
    else:
        raise ValueError(f"Unknown plot convention: {plot_convention}")
    
    return end_forces_plot


def convert_Mx_core_to_plot(
    Mx_core: np.ndarray,
    plot_convention: PlotConvention = DEFAULT_PLOT_CONVENTION
) -> np.ndarray:
    """
    부재 내 모멘트 분포를 코어 규약에서 플롯 규약으로 변환
    
    Parameters:
    -----------
    Mx_core : np.ndarray
        코어 규약 모멘트 분포 (부재 내 위치별)
    plot_convention : PlotConvention
        플롯 규약 옵션
    
    Returns:
    --------
    Mx_plot : np.ndarray
        플롯 규약 모멘트 분포
    """
    if plot_convention == PlotConvention.SAGGING_POSITIVE:
        # Sagging positive: 부호 반전
        return -Mx_core
    elif plot_convention == PlotConvention.HOGGING_POSITIVE:
        # Hogging positive: 부호 유지
        return Mx_core.copy()
    else:
        raise ValueError(f"Unknown plot convention: {plot_convention}")


def convert_Vx_core_to_plot(
    Vx_core: np.ndarray,
    plot_convention: PlotConvention = DEFAULT_PLOT_CONVENTION
) -> np.ndarray:
    """
    부재 내 전단력 분포를 코어 규약에서 플롯 규약으로 변환
    
    Parameters:
    -----------
    Vx_core : np.ndarray
        코어 규약 전단력 분포 (부재 내 위치별)
    plot_convention : PlotConvention
        플롯 규약 옵션 (현재는 전단력 변환 불필요하지만 일관성을 위해 제공)
    
    Returns:
    --------
    Vx_plot : np.ndarray
        플롯 규약 전단력 분포 (일반적으로 코어와 동일)
    """
    # 전단력은 일반적으로 변환 불필요
    return Vx_core.copy()


# ============================================================================
# 편의 함수: 부재력 딕셔너리 변환
# ============================================================================

def convert_element_forces_dict(
    forces_core: Dict[int, Dict[str, float]],
    plot_convention: PlotConvention = DEFAULT_PLOT_CONVENTION
) -> Dict[int, Dict[str, float]]:
    """
    모든 부재의 부재력을 코어 규약에서 플롯 규약으로 변환
    
    Parameters:
    -----------
    forces_core : Dict[int, Dict[str, float]]
        코어 규약 부재력 딕셔너리
        Key: element_id, Value: {'F1', 'V1', 'M1', 'F2', 'V2', 'M2'}
    plot_convention : PlotConvention
        플롯 규약 옵션
    
    Returns:
    --------
    forces_plot : Dict[int, Dict[str, float]]
        플롯 규약 부재력 딕셔너리
    """
    forces_plot = {}
    for elem_id, end_forces in forces_core.items():
        forces_plot[elem_id] = convert_end_forces_core_to_plot(
            end_forces, plot_convention
        )
    return forces_plot


# ============================================================================
# 부재 방향 처리 (향후 확장용)
# ============================================================================

def check_element_direction(
    element: Element,
    start_node_coord: Tuple[float, float],
    end_node_coord: Tuple[float, float]
) -> bool:
    """
    부재 방향이 정의된 대로인지 확인
    
    Parameters:
    -----------
    element : Element
        부재 정보
    start_node_coord : Tuple[float, float]
        시작 노드 좌표 (x, y)
    end_node_coord : Tuple[float, float]
        끝 노드 좌표 (x, y)
    
    Returns:
    --------
    is_forward : bool
        True: 정방향 (start → end), False: 역방향
    """
    # 현재 구현에서는 부재 방향이 항상 start → end로 가정
    # 향후 역방향 부재 처리가 필요하면 여기서 구현
    return True


def apply_element_direction_correction(
    end_forces: Dict[str, float],
    is_reversed: bool
) -> Dict[str, float]:
    """
    부재가 역방향인 경우 부재력 재배열/부호 변환
    
    Parameters:
    -----------
    end_forces : Dict[str, float]
        부재력 딕셔너리
    is_reversed : bool
        부재가 역방향인지 여부
    
    Returns:
    --------
    corrected_forces : Dict[str, float]
        보정된 부재력 딕셔너리
    """
    if not is_reversed:
        return end_forces.copy()
    
    # 역방향인 경우: 시작점과 끝점 교환, 일부 부호 반전
    corrected = {
        'F1': end_forces['F2'],  # 축력은 방향 유지
        'V1': -end_forces['V2'],  # 전단력은 부호 반전
        'M1': -end_forces['M2'],  # 모멘트는 부호 반전
        'F2': end_forces['F1'],
        'V2': -end_forces['V1'],
        'M2': -end_forces['M1'],
    }
    return corrected


# ============================================================================
# 규약 정보 조회 함수
# ============================================================================

def get_convention_info(plot_convention: PlotConvention) -> Dict[str, str]:
    """
    플롯 규약 정보 반환
    
    Parameters:
    -----------
    plot_convention : PlotConvention
        플롯 규약 옵션
    
    Returns:
    --------
    info : Dict[str, str]
        규약 정보 딕셔너리
    """
    if plot_convention == PlotConvention.SAGGING_POSITIVE:
        return {
            'name': 'Sagging Positive',
            'description': 'Sagging moment (bottom tension) is positive',
            'bmd_display': 'Positive values below beam centerline',
            'moment_conversion': 'M_plot = -M_core'
        }
    elif plot_convention == PlotConvention.HOGGING_POSITIVE:
        return {
            'name': 'Hogging Positive',
            'description': 'Hogging moment (top tension) is positive',
            'bmd_display': 'Positive values above beam centerline',
            'moment_conversion': 'M_plot = M_core'
        }
    else:
        raise ValueError(f"Unknown plot convention: {plot_convention}")
