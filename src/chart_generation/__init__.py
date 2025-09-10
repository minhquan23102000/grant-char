"""
ChartGeneration bounded context.

This context handles Gantt chart layout calculation and visual element generation
following hexagonal architecture principles.
"""

from .domain.chart_layout import (
    GanttChartLayoutCalculator,
    ChartDimensions,
    TaskBarLayout,
    TimelineScale,
    TimeUnit
)

from .domain.visual_elements import (
    ChartColorPalette,
    ColorScheme,
    ChartElementFactory,
    Color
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
