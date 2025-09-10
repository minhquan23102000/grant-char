"""
ChartGeneration bounded context.

This context handles Gantt chart layout calculation and visual element generation
following hexagonal architecture principles.
"""

from .domain.chart_layout import (
    ChartDimensions,
    GanttChartLayoutCalculator,
    TaskBarLayout,
    TimelineScale,
    TimeUnit,
)
from .domain.visual_elements import (
    ChartColorPalette,
    ChartElementFactory,
    Color,
    ColorScheme,
)

__all__ = [
    # Domain services
    "GanttChartLayoutCalculator",
    # Domain entities
    "ChartDimensions",
    "TaskBarLayout",
    "TimelineScale",
    "TimeUnit",
    # Visual elements
    "ChartColorPalette",
    "ColorScheme",
    "ChartElementFactory",
    "Color",
]
