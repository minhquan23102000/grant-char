"""
Chart layout calculation and positioning logic.

This module contains the core business logic for calculating Gantt chart layout,
including timeline rendering and task bar positioning within the ChartGeneration context.
"""

from datetime import date, timedelta
from typing import Optional, NamedTuple
from dataclasses import dataclass
from enum import Enum

from loguru import logger

from ...data_processing.domain.entities import ProcessedTask, ProcessedResource, Timeline


class TimeUnit(str, Enum):
    """Enumeration of supported time units for chart scaling."""
    
    DAY = "day"
    WEEK = "week" 
    MONTH = "month"
    QUARTER = "quarter"


class ChartOrientation(str, Enum):
    """Enumeration of chart orientations."""
    
    HORIZONTAL = "horizontal"
    VERTICAL = "vertical"


@dataclass
class ChartDimensions:
    """
    Value object representing chart dimensions and layout parameters.
    
    Contains all the sizing information needed to render a Gantt chart
    including margins, cell sizes, and overall dimensions.
    """
    
    # Overall chart dimensions
    chart_width: int
    chart_height: int
    
    # Layout parameters
    header_height: int = 50
    row_height: int = 30
    column_width: int = 60
    margin_left: int = 200
    margin_top: int = 50
    margin_right: int = 50
    margin_bottom: int = 30
    
    # Grid spacing
    grid_line_width: int = 1
    major_grid_width: int = 2
    
    def __post_init__(self) -> None:
        """Validate dimensions after initialization."""
        if self.chart_width <= 0 or self.chart_height <= 0:
            raise ValueError("Chart dimensions must be positive")
        
        if self.row_height <= 0 or self.column_width <= 0:
            raise ValueError("Row height and column width must be positive")
        
        logger.debug(f"Created chart dimensions: {self.chart_width}x{self.chart_height}")
    
    @property
    def content_width(self) -> int:
        """Calculate the available content width excluding margins."""
        return self.chart_width - self.margin_left - self.margin_right
    
    @property
    def content_height(self) -> int:
        """Calculate the available content height excluding margins and header."""
        return self.chart_height - self.margin_top - self.margin_bottom - self.header_height
    
    @property
    def timeline_width(self) -> int:
        """Calculate the width available for timeline display."""
        return self.content_width
    
    @property
    def task_area_height(self) -> int:
        """Calculate the height available for task bars."""
        return self.content_height


class Position(NamedTuple):
    """Represents a 2D position with x and y coordinates."""
    x: int
    y: int


class Rectangle(NamedTuple):
    """Represents a rectangle with position and dimensions."""
    x: int
    y: int
    width: int
    height: int
    
    @property
    def left(self) -> int:
        """Get the left edge position."""
        return self.x
    
    @property
    def right(self) -> int:
        """Get the right edge position."""
        return self.x + self.width
    
    @property
    def top(self) -> int:
        """Get the top edge position."""
        return self.y
    
    @property
    def bottom(self) -> int:
        """Get the bottom edge position."""
        return self.y + self.height
    
    @property
    def center_x(self) -> int:
        """Get the horizontal center position."""
        return self.x + self.width // 2
    
    @property
    def center_y(self) -> int:
        """Get the vertical center position."""
        return self.y + self.height // 2


@dataclass
class TaskBarLayout:
    """
    Layout information for a single task bar in the Gantt chart.
    
    Contains all positioning and styling information needed to render
    a task bar including its rectangle, labels, and visual properties.
    """
    
    task_id: str
    task_name: str
    rectangle: Rectangle
    progress_rectangle: Optional[Rectangle] = None
    
    # Visual properties
    fill_color: str = "#4A90E2"
    border_color: str = "#2E5F8A"
    progress_color: str = "#7BB547"
    text_color: str = "#FFFFFF"
    
    # Text positioning
    label_position: Optional[Position] = None
    show_label: bool = True
    
    # Status indicators
    is_critical_path: bool = False
    is_overdue: bool = False
    is_milestone: bool = False
    
    def __post_init__(self) -> None:
        """Calculate derived properties after initialization."""
        if self.label_position is None:
            self.label_position = Position(
                x=self.rectangle.center_x,
                y=self.rectangle.center_y
            )
        
        # Adjust colors based on status
        if self.is_critical_path:
            self.fill_color = "#E74C3C"
            self.border_color = "#C0392B"
        elif self.is_overdue:
            self.fill_color = "#F39C12"
            self.border_color = "#D68910"
        
        logger.debug(f"Created task bar layout for {self.task_id}: {self.rectangle}")


class TimelineScale:
    """
    Handles timeline scaling and date-to-position calculations.
    
    Responsible for converting between dates and pixel positions,
    managing time units, and calculating scale factors.
    """
    
    def __init__(
        self,
        start_date: date,
        end_date: date,
        available_width: int,
        time_unit: TimeUnit = TimeUnit.DAY
    ):
        """
        Initialize timeline scale.
        
        Args:
            start_date: Timeline start date
            end_date: Timeline end date
            available_width: Available width in pixels
            time_unit: Time unit for scaling
        """
        self.start_date = start_date
        self.end_date = end_date
        self.available_width = available_width
        self.time_unit = time_unit
        
        if end_date <= start_date:
            raise ValueError("End date must be after start date")
        
        if available_width <= 0:
            raise ValueError("Available width must be positive")
        
        self._calculate_scale_factors()
        
        logger.debug(
            f"Created timeline scale: {start_date} to {end_date}, "
            f"{available_width}px, unit: {time_unit}"
        )
    
    def _calculate_scale_factors(self) -> None:
        """Calculate internal scale factors for date-to-pixel conversion."""
        duration = (self.end_date - self.start_date).days
        
        if duration == 0:
            duration = 1  # Handle same-day timelines
        
        self.total_days = duration
        self.pixels_per_day = self.available_width / duration
        
        # Calculate major and minor grid intervals
        if self.time_unit == TimeUnit.DAY:
            self.major_interval_days = 7  # Weekly major grid
            self.minor_interval_days = 1  # Daily minor grid
        elif self.time_unit == TimeUnit.WEEK:
            self.major_interval_days = 30  # Monthly major grid
            self.minor_interval_days = 7   # Weekly minor grid
        elif self.time_unit == TimeUnit.MONTH:
            self.major_interval_days = 90  # Quarterly major grid
            self.minor_interval_days = 30  # Monthly minor grid
        else:  # QUARTER
            self.major_interval_days = 365  # Yearly major grid
            self.minor_interval_days = 90   # Quarterly minor grid
    
    def date_to_x_position(self, target_date: date) -> int:
        """
        Convert a date to x-coordinate position.
        
        Args:
            target_date: Date to convert
            
        Returns:
            X-coordinate position in pixels
        """
        if target_date < self.start_date:
            return 0
        
        if target_date > self.end_date:
            return self.available_width
        
        days_from_start = (target_date - self.start_date).days
        return int(days_from_start * self.pixels_per_day)
    
    def x_position_to_date(self, x_position: int) -> date:
        """
        Convert x-coordinate position to date.
        
        Args:
            x_position: X-coordinate position in pixels
            
        Returns:
            Corresponding date
        """
        if x_position <= 0:
            return self.start_date
        
        if x_position >= self.available_width:
            return self.end_date
        
        days_from_start = x_position / self.pixels_per_day
        return self.start_date + timedelta(days=int(days_from_start))
    
    def get_major_grid_positions(self) -> list[tuple[int, date]]:
        """
        Get positions for major grid lines.
        
        Returns:
            List of (x_position, date) tuples for major grid lines
        """
        positions = []
        current_date = self.start_date
        
        while current_date <= self.end_date:
            x_pos = self.date_to_x_position(current_date)
            positions.append((x_pos, current_date))
            current_date += timedelta(days=self.major_interval_days)
        
        return positions
    
    def get_minor_grid_positions(self) -> list[tuple[int, date]]:
        """
        Get positions for minor grid lines.
        
        Returns:
            List of (x_position, date) tuples for minor grid lines
        """
        positions = []
        current_date = self.start_date
        
        while current_date <= self.end_date:
            x_pos = self.date_to_x_position(current_date)
            positions.append((x_pos, current_date))
            current_date += timedelta(days=self.minor_interval_days)
        
        return positions


class GanttChartLayoutCalculator:
    """
    Main service for calculating Gantt chart layout and positioning.
    
    Orchestrates the layout calculation process including timeline scaling,
    task positioning, and overall chart dimensions.
    """
    
    def __init__(self):
        """Initialize the layout calculator."""
        self.timeline_scale: Optional[TimelineScale] = None
        self.chart_dimensions: Optional[ChartDimensions] = None
    
    def calculate_layout(
        self,
        tasks: list[ProcessedTask],
        resources: list[ProcessedResource],
        timeline: Timeline,
        target_width: int = 1200,
        target_height: int = 800,
        time_unit: TimeUnit = TimeUnit.DAY
    ) -> tuple[ChartDimensions, list[TaskBarLayout], TimelineScale]:
        """
        Calculate complete chart layout for given tasks and timeline.
        
        Args:
            tasks: List of processed tasks to layout
            resources: List of processed resources (for grouping)
            timeline: Project timeline
            target_width: Desired chart width in pixels
            target_height: Desired chart height in pixels
            time_unit: Time unit for timeline scaling
            
        Returns:
            Tuple of (chart_dimensions, task_bar_layouts, timeline_scale)
        """
        logger.info(f"Calculating layout for {len(tasks)} tasks")
        
        # Calculate chart dimensions based on content
        self.chart_dimensions = self._calculate_chart_dimensions(
            tasks, target_width, target_height
        )
        
        # Create timeline scale
        self.timeline_scale = TimelineScale(
            start_date=timeline.start_date,
            end_date=timeline.end_date,
            available_width=self.chart_dimensions.timeline_width,
            time_unit=time_unit
        )
        
        # Calculate task bar layouts
        task_bar_layouts = self._calculate_task_layouts(tasks)
        
        logger.info(f"Layout calculation complete: {len(task_bar_layouts)} task bars")
        
        return self.chart_dimensions, task_bar_layouts, self.timeline_scale
    
    def _calculate_chart_dimensions(
        self,
        tasks: list[ProcessedTask],
        target_width: int,
        target_height: int
    ) -> ChartDimensions:
        """
        Calculate optimal chart dimensions based on content.
        
        Args:
            tasks: List of tasks to accommodate
            target_width: Desired width
            target_height: Desired height
            
        Returns:
            Calculated chart dimensions
        """
        # Calculate minimum height needed for all tasks
        min_height = len(tasks) * 30 + 100  # 30px per task + headers/margins
        
        # Use larger of target height or minimum required height
        chart_height = max(target_height, min_height)
        
        return ChartDimensions(
            chart_width=target_width,
            chart_height=chart_height,
            row_height=30,
            column_width=60,
            margin_left=200,
            margin_top=50
        )
    
    def _calculate_task_layouts(
        self,
        tasks: list[ProcessedTask]
    ) -> list[TaskBarLayout]:
        """
        Calculate layout for all task bars.
        
        Args:
            tasks: List of tasks to layout
            
        Returns:
            List of task bar layouts
        """
        if not self.timeline_scale or not self.chart_dimensions:
            raise ValueError("Timeline scale and chart dimensions must be calculated first")
        
        task_layouts = []
        
        for i, task in enumerate(tasks):
            # Calculate vertical position
            y_position = (
                self.chart_dimensions.margin_top + 
                self.chart_dimensions.header_height + 
                (i * self.chart_dimensions.row_height)
            )
            
            # Calculate horizontal position and width
            start_x = self.timeline_scale.date_to_x_position(task.effective_start_date or task.timeline.start_date)
            end_x = self.timeline_scale.date_to_x_position(task.effective_end_date or task.timeline.end_date)
            
            # Adjust for margins
            start_x += self.chart_dimensions.margin_left
            end_x += self.chart_dimensions.margin_left
            
            # Ensure minimum width for very short tasks
            width = max(end_x - start_x, 20)
            
            # Create task rectangle
            task_rectangle = Rectangle(
                x=start_x,
                y=y_position,
                width=width,
                height=self.chart_dimensions.row_height - 2  # Small margin
            )
            
            # Calculate progress rectangle if task has progress
            progress_rectangle = None
            if task.progress_percent > 0:
                progress_width = int(width * task.progress_percent / 100)
                progress_rectangle = Rectangle(
                    x=start_x,
                    y=y_position,
                    width=progress_width,
                    height=self.chart_dimensions.row_height - 2
                )
            
            # Create task bar layout
            task_layout = TaskBarLayout(
                task_id=task.id,
                task_name=task.name,
                rectangle=task_rectangle,
                progress_rectangle=progress_rectangle,
                is_critical_path=task.is_critical_path,
                is_overdue=task.is_overdue
            )
            
            task_layouts.append(task_layout)
            
            logger.debug(f"Calculated layout for task {task.id}: {task_rectangle}")
        
        return task_layouts


# Export all layout classes and services
__all__ = [
    "TimeUnit",
    "ChartOrientation",
    "ChartDimensions",
    "Position",
    "Rectangle",
    "TaskBarLayout",
    "TimelineScale",
    "GanttChartLayoutCalculator",
]
