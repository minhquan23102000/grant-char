"""
Abstract interface for chart rendering operations.

This module defines the chart renderer port for the ChartGeneration context,
following hexagonal architecture principles.
"""

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Dict, Optional

from ..domain.chart_layout import ChartDimensions, TaskBarLayout, TimelineScale
from ..domain.visual_elements import TaskBarElement, GridLineElement, LabelElement


class ChartRendererPort(ABC):
    """
    Abstract port for rendering Gantt charts.
    
    This interface defines the contract that concrete chart renderer
    adapters must implement to integrate with the domain layer.
    """
    
    @abstractmethod
    def render_chart(
        self,
        dimensions: ChartDimensions,
        task_bars: list[TaskBarElement],
        grid_lines: list[GridLineElement],
        labels: list[LabelElement],
        timeline_scale: TimelineScale
    ) -> Any:
        """
        Render a complete Gantt chart.
        
        Args:
            dimensions: Chart dimensions and layout
            task_bars: Task bar elements to render
            grid_lines: Grid line elements to render
            labels: Label elements to render
            timeline_scale: Timeline scaling information
            
        Returns:
            Rendered chart object (format depends on implementation)
        """
        pass
    
    @abstractmethod
    def save_chart(self, chart_data: Any, output_path: Path) -> None:
        """
        Save rendered chart to file.
        
        Args:
            chart_data: Rendered chart data
            output_path: Path where to save the chart
            
        Raises:
            IOError: If saving fails
        """
        pass
    
    @abstractmethod
    def get_supported_formats(self) -> list[str]:
        """
        Get list of supported output formats.
        
        Returns:
            List of supported format extensions (e.g., ['.xlsx', '.png'])
        """
        pass
    
    @abstractmethod
    def set_rendering_options(self, options: Dict[str, Any]) -> None:
        """
        Set renderer-specific options.
        
        Args:
            options: Dictionary of rendering options
        """
        pass


class RenderingError(Exception):
    """
    Exception raised when chart rendering fails.
    
    Contains information about the rendering failure including
    the stage where it failed and any relevant context.
    """
    
    def __init__(
        self,
        message: str,
        stage: str = "unknown",
        details: Optional[Dict[str, Any]] = None
    ):
        """
        Initialize rendering error.
        
        Args:
            message: Error message
            stage: Rendering stage where error occurred
            details: Additional error details
        """
        super().__init__(message)
        self.stage = stage
        self.details = details or {}
    
    def __str__(self) -> str:
        """Return formatted error message."""
        base_msg = super().__str__()
        if self.stage != "unknown":
            return f"Rendering failed at {self.stage}: {base_msg}"
        return base_msg


# Export the port interface and exception
__all__ = [
    "ChartRendererPort",
    "RenderingError",
]
