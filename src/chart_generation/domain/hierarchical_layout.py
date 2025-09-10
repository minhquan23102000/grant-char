"""
Hierarchical layout calculation system for Gantt charts.

This module calculates indentation levels, visual grouping, spacing,
and collapsible group regions for hierarchical task visualization.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional

from loguru import logger

from ...contracts.gantt_schema import TaskType
from ...data_processing.domain.entities import ProcessedTask
from .hierarchy_colors import HierarchyColorGenerator
from .visual_elements import Color


@dataclass
class IndentationRules:
    """
    Configuration for indentation behavior in hierarchical layouts.

    Defines how tasks at different hierarchy levels should be indented
    and provides utilities for calculating effective indentation.
    """

    pixels_per_level: int = 20
    max_levels: int = 8
    min_text_width: int = 120

    def calculate_effective_indentation(self, level: int) -> int:
        """
        Calculate effective indentation pixels for a hierarchy level.

        Args:
            level: Hierarchy level (0 = top level)

        Returns:
            Indentation in pixels
        """
        effective_level = min(level, self.max_levels)
        return effective_level * self.pixels_per_level

    def calculate_available_text_width(self, total_width: int, level: int) -> int:
        """
        Calculate available width for text after accounting for indentation.

        Args:
            total_width: Total available width
            level: Hierarchy level

        Returns:
            Available width for text content
        """
        indentation = self.calculate_effective_indentation(level)
        available_width = total_width - indentation
        return max(available_width, self.min_text_width)


@dataclass
class LayoutDimensions:
    """
    Overall dimensions for hierarchical layout.

    Contains calculated dimensions for the complete hierarchical chart
    including total size, indentation requirements, and content areas.
    """

    total_width: int
    total_height: int
    max_indentation: int
    content_width: int

    def __post_init__(self) -> None:
        """Validate dimensions after initialization."""
        if self.total_width <= 0 or self.total_height <= 0:
            raise ValueError("Dimensions must be positive")

        if self.max_indentation < 0:
            raise ValueError("Max indentation cannot be negative")

        logger.debug(
            f"Created layout dimensions: {self.total_width}x{self.total_height}"
        )


@dataclass
class GroupRegion:
    """
    Represents a collapsible group region in the hierarchical layout.

    Defines the boundaries and properties of a group that can be
    expanded or collapsed in Excel or other visualization tools.
    """

    parent_task_id: str
    start_row: int
    end_row: int
    level: int
    is_expanded: bool = True

    def __post_init__(self) -> None:
        """Validate group region after initialization."""
        if self.start_row < 0 or self.end_row < 0:
            raise ValueError("Row numbers must be non-negative")

        if self.start_row > self.end_row:
            raise ValueError("Start row must not be greater than end row")


@dataclass
class HierarchicalTaskLayout:
    """
    Layout information for a single task in hierarchical visualization.

    Contains all visual layout properties for rendering a task with
    proper indentation, colors, and typography within a hierarchy.
    """

    task_id: str
    task_name: str
    task_type: TaskType
    hierarchy_level: int
    indentation_pixels: int
    background_color: Color
    font_size: int
    font_weight: str
    row_index: int

    # Text formatting
    available_text_width: int = 0
    text_color: Optional[Color] = None

    def __post_init__(self) -> None:
        """Initialize derived properties."""
        if self.text_color is None:
            # Default text color based on background
            luminance = (
                0.299 * self.background_color.red
                + 0.587 * self.background_color.green
                + 0.114 * self.background_color.blue
            )
            self.text_color = (
                Color(0, 0, 0) if luminance > 128 else Color(255, 255, 255)
            )


@dataclass
class HierarchicalLayout:
    """
    Complete hierarchical layout information.

    Contains all layout data needed to render a hierarchical Gantt chart
    including task layouts, group regions, and overall dimensions.
    """

    task_layouts: List[HierarchicalTaskLayout]
    group_regions: List[GroupRegion]
    dimensions: LayoutDimensions


class HierarchicalLayoutCalculator:
    """
    Calculator for hierarchical layout properties.

    Provides methods to calculate indentation, background colors, font styling,
    and overall layout dimensions for hierarchical task visualization.
    """

    def __init__(self, indent_per_level: int = 20, row_height: int = 25) -> None:
        """
        Initialize hierarchical layout calculator.

        Args:
            indent_per_level: Pixels to indent for each hierarchy level
            row_height: Height of each row in pixels
        """
        self.indent_per_level = indent_per_level
        self.row_height = row_height
        self.indentation_rules = IndentationRules(pixels_per_level=indent_per_level)
        self.color_generator = HierarchyColorGenerator()

        # Background colors for alternating rows by level
        self._level_background_colors = {
            0: Color.from_hex("#F8F9FA"),  # Light gray for programs
            1: Color.from_hex("#FFFFFF"),  # White for projects
            2: Color.from_hex("#F1F3F4"),  # Very light gray for tasks
        }

        logger.info(
            f"Initialized hierarchical layout calculator (indent: {indent_per_level}px, row height: {row_height}px)"
        )

    def calculate_indentation(self, level: int) -> int:
        """
        Calculate indentation pixels for hierarchy level.

        Args:
            level: Hierarchy level (0 = top level)

        Returns:
            Indentation in pixels
        """
        return self.indentation_rules.calculate_effective_indentation(level)

    def calculate_row_background_color(self, level: int, task_type: TaskType) -> Color:
        """
        Calculate background color for a row based on hierarchy level and task type.

        Args:
            level: Hierarchy level
            task_type: Type of task

        Returns:
            Background color for the row
        """
        # Use alternating colors based on level modulo
        level_key = level % 3
        base_color = self._level_background_colors.get(
            level_key, Color.from_hex("#FFFFFF")
        )

        # Slightly tint based on task type for additional distinction
        if task_type == TaskType.PROGRAM:
            return base_color.darken(0.02)
        elif task_type == TaskType.PROJECT:
            return base_color
        else:  # TASK
            return base_color.lighten(0.02)

    def calculate_font_size(self, task_type: TaskType, level: int) -> int:
        """
        Calculate font size based on task type and hierarchy level.

        Args:
            task_type: Type of task
            level: Hierarchy level

        Returns:
            Font size in pixels
        """
        base_sizes = {TaskType.PROGRAM: 14, TaskType.PROJECT: 12, TaskType.TASK: 11}

        base_size = base_sizes.get(task_type, 11)

        # Slightly reduce size for deeper levels
        size_reduction = min(level * 0.5, 2)  # Max reduction of 2px
        return max(10, int(base_size - size_reduction))

    def calculate_font_weight(self, task_type: TaskType, level: int) -> str:
        """
        Calculate font weight based on task type and hierarchy level.

        Args:
            task_type: Type of task
            level: Hierarchy level

        Returns:
            Font weight ("normal" or "bold")
        """
        if task_type == TaskType.PROGRAM:
            return "bold"
        elif task_type == TaskType.PROJECT and level <= 1:
            return "bold"
        else:
            return "normal"

    def calculate_hierarchical_layout(
        self, tasks: List[ProcessedTask]
    ) -> HierarchicalLayout:
        """
        Calculate complete hierarchical layout for a list of tasks.

        Args:
            tasks: List of processed tasks with hierarchy information

        Returns:
            Complete hierarchical layout
        """
        task_layouts = []
        group_regions = []

        # Calculate task layouts
        for i, task in enumerate(tasks):
            task_type = self._get_task_type(task)
            level = getattr(task, "hierarchy_level", 0)

            layout = HierarchicalTaskLayout(
                task_id=task.id,
                task_name=task.name,
                task_type=task_type,
                hierarchy_level=level,
                indentation_pixels=self.calculate_indentation(level),
                background_color=self.calculate_row_background_color(level, task_type),
                font_size=self.calculate_font_size(task_type, level),
                font_weight=self.calculate_font_weight(task_type, level),
                row_index=i,
            )

            task_layouts.append(layout)

        # Calculate group regions for collapsible sections
        group_regions = self._calculate_group_regions(tasks, task_layouts)

        # Calculate overall dimensions
        dimensions = self._calculate_dimensions(task_layouts)

        logger.info(
            f"Calculated hierarchical layout for {len(tasks)} tasks with {len(group_regions)} groups"
        )

        return HierarchicalLayout(
            task_layouts=task_layouts,
            group_regions=group_regions,
            dimensions=dimensions,
        )

    def _get_task_type(self, task: ProcessedTask) -> TaskType:
        """Get TaskType for a processed task."""
        task_type_str = getattr(task, "task_type", None)

        if task_type_str:
            if hasattr(TaskType, task_type_str.upper()):
                return getattr(TaskType, task_type_str.upper())

            # Try direct enum value matching
            for task_type in TaskType:
                if task_type.value == task_type_str:
                    return task_type

        # Default based on hierarchy level if no type specified
        level = getattr(task, "hierarchy_level", 0)
        if level == 0:
            return TaskType.PROGRAM
        elif level == 1:
            return TaskType.PROJECT
        else:
            return TaskType.TASK

    def _calculate_group_regions(
        self, tasks: List[ProcessedTask], layouts: List[HierarchicalTaskLayout]
    ) -> List[GroupRegion]:
        """Calculate collapsible group regions based on parent-child relationships."""
        groups = []
        parent_child_map: Dict[str, List[int]] = {}

        # Build parent-child mapping
        for i, task in enumerate(tasks):
            parent_id = getattr(task, "parent_task_id", None)
            if parent_id:
                if parent_id not in parent_child_map:
                    parent_child_map[parent_id] = []
                parent_child_map[parent_id].append(i)

        # Create group regions for parents with children
        for parent_id, child_indices in parent_child_map.items():
            if len(child_indices) > 0:
                start_row = min(child_indices)
                end_row = max(child_indices)

                # Find parent task level
                parent_task = next(
                    (task for task in tasks if task.id == parent_id), None
                )
                parent_level = (
                    getattr(parent_task, "hierarchy_level", 0) if parent_task else 0
                )

                group = GroupRegion(
                    parent_task_id=parent_id,
                    start_row=start_row,
                    end_row=end_row,
                    level=parent_level + 1,
                )
                groups.append(group)

        return groups

    def _calculate_dimensions(
        self, layouts: List[HierarchicalTaskLayout]
    ) -> LayoutDimensions:
        """Calculate overall layout dimensions."""
        if not layouts:
            return LayoutDimensions(
                total_width=800, total_height=100, max_indentation=0, content_width=800
            )

        max_indentation = max(
            (layout.indentation_pixels for layout in layouts), default=0
        )
        total_height = len(layouts) * self.row_height

        # Base content width + indentation space
        content_width = 600
        total_width = content_width + max_indentation + 50  # 50px padding

        # Update available text width for each layout
        for layout in layouts:
            layout.available_text_width = (
                self.indentation_rules.calculate_available_text_width(
                    content_width, layout.hierarchy_level
                )
            )

        return LayoutDimensions(
            total_width=total_width,
            total_height=total_height,
            max_indentation=max_indentation,
            content_width=content_width,
        )


# Export all hierarchical layout classes
__all__ = [
    "IndentationRules",
    "LayoutDimensions",
    "GroupRegion",
    "HierarchicalTaskLayout",
    "HierarchicalLayout",
    "HierarchicalLayoutCalculator",
]
