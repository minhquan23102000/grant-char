"""
Tests for hierarchical layout calculation system.

Tests indentation calculations, visual grouping, background colors,
and layout for different hierarchy depths.
"""

import pytest
from src.chart_generation.domain.hierarchical_layout import (
    HierarchicalLayoutCalculator,
    HierarchicalTaskLayout,
    LayoutDimensions,
    IndentationRules
)
from src.chart_generation.domain.visual_elements import Color
from src.contracts.gantt_schema import TaskType
from src.data_processing.domain.entities import ProcessedTask, Timeline
from datetime import date


class TestHierarchicalLayoutCalculator:
    """Test hierarchical layout calculation functionality."""
    
    def test_layout_calculator_initialization(self) -> None:
        """Test that layout calculator initializes with default settings."""
        calculator = HierarchicalLayoutCalculator()
        
        assert calculator.indent_per_level > 0
        assert calculator.row_height > 0
        assert calculator.indentation_rules is not None
    
    def test_calculate_indentation_for_levels(self) -> None:
        """Test indentation calculation for different hierarchy levels."""
        calculator = HierarchicalLayoutCalculator()
        
        level_0_indent = calculator.calculate_indentation(level=0)
        level_1_indent = calculator.calculate_indentation(level=1)
        level_2_indent = calculator.calculate_indentation(level=2)
        
        # Each level should have more indentation than the previous
        assert level_0_indent == 0  # Top level has no indentation
        assert level_1_indent > level_0_indent
        assert level_2_indent > level_1_indent
        
        # Indentation should increase consistently
        assert level_1_indent == calculator.indent_per_level
        assert level_2_indent == calculator.indent_per_level * 2
    
    def test_calculate_row_background_color(self) -> None:
        """Test row background color calculation for hierarchy levels."""
        calculator = HierarchicalLayoutCalculator()
        
        level_0_color = calculator.calculate_row_background_color(level=0, task_type=TaskType.PROGRAM)
        level_1_color = calculator.calculate_row_background_color(level=1, task_type=TaskType.PROJECT)
        level_2_color = calculator.calculate_row_background_color(level=2, task_type=TaskType.TASK)
        
        # Colors should be different for different levels
        assert level_0_color != level_1_color
        assert level_1_color != level_2_color
        assert level_0_color != level_2_color
        
        # All should be valid Color objects
        assert isinstance(level_0_color, Color)
        assert isinstance(level_1_color, Color)
        assert isinstance(level_2_color, Color)
    
    def test_calculate_hierarchical_layout_for_tasks(self) -> None:
        """Test hierarchical layout calculation for a set of tasks."""
        calculator = HierarchicalLayoutCalculator()
        
        # Create sample hierarchical tasks
        tasks = [
            self._create_test_task("1", "Program", TaskType.PROGRAM, level=0),
            self._create_test_task("2", "Project 1", TaskType.PROJECT, level=1, parent_id="1"),
            self._create_test_task("3", "Task 1.1", TaskType.TASK, level=2, parent_id="2"),
            self._create_test_task("4", "Task 1.2", TaskType.TASK, level=2, parent_id="2"),
            self._create_test_task("5", "Project 2", TaskType.PROJECT, level=1, parent_id="1"),
        ]
        
        layout = calculator.calculate_hierarchical_layout(tasks)
        
        # Should return layout for all tasks
        assert len(layout.task_layouts) == len(tasks)
        
        # Layout should respect hierarchy
        program_layout = layout.task_layouts[0]
        project_layout = layout.task_layouts[1]
        task_layout = layout.task_layouts[2]
        
        assert program_layout.indentation_pixels == 0
        assert project_layout.indentation_pixels > program_layout.indentation_pixels
        assert task_layout.indentation_pixels > project_layout.indentation_pixels
        
        # Verify background colors are set
        assert program_layout.background_color is not None
        assert project_layout.background_color is not None
        assert task_layout.background_color is not None
    
    def test_calculate_group_regions(self) -> None:
        """Test calculation of collapsible group regions."""
        calculator = HierarchicalLayoutCalculator()
        
        tasks = [
            self._create_test_task("1", "Program", TaskType.PROGRAM, level=0),
            self._create_test_task("2", "Project 1", TaskType.PROJECT, level=1, parent_id="1"),
            self._create_test_task("3", "Task 1.1", TaskType.TASK, level=2, parent_id="2"),
            self._create_test_task("4", "Task 1.2", TaskType.TASK, level=2, parent_id="2"),
        ]
        
        layout = calculator.calculate_hierarchical_layout(tasks)
        
        # Should create group regions for parent tasks
        assert len(layout.group_regions) >= 2  # Program and Project groups
        
        # Groups should have valid row ranges
        for group in layout.group_regions:
            assert group.start_row <= group.end_row
            assert group.start_row >= 0
            assert group.parent_task_id in ["1", "2"]  # Should be parent tasks
    
    def test_layout_dimensions_calculation(self) -> None:
        """Test overall layout dimensions calculation."""
        calculator = HierarchicalLayoutCalculator()
        
        tasks = [self._create_test_task(str(i), f"Task {i}", TaskType.TASK, level=i % 3) for i in range(10)]
        
        layout = calculator.calculate_hierarchical_layout(tasks)
        dimensions = layout.dimensions
        
        # Dimensions should accommodate all tasks and indentation
        assert dimensions.total_width > 0
        assert dimensions.total_height > 0
        assert dimensions.max_indentation >= 0
        
        # Height should accommodate all tasks
        expected_min_height = len(tasks) * calculator.row_height
        assert dimensions.total_height >= expected_min_height
    
    def test_font_sizing_for_hierarchy_levels(self) -> None:
        """Test font size calculation based on hierarchy level."""
        calculator = HierarchicalLayoutCalculator()
        
        program_font_size = calculator.calculate_font_size(TaskType.PROGRAM, level=0)
        project_font_size = calculator.calculate_font_size(TaskType.PROJECT, level=1)
        task_font_size = calculator.calculate_font_size(TaskType.TASK, level=2)
        
        # Higher level tasks should have larger fonts
        assert program_font_size >= project_font_size
        assert project_font_size >= task_font_size
        
        # All font sizes should be reasonable
        assert 10 <= program_font_size <= 20
        assert 10 <= project_font_size <= 20
        assert 10 <= task_font_size <= 20
    
    def test_font_weight_for_hierarchy_levels(self) -> None:
        """Test font weight assignment for hierarchy levels."""
        calculator = HierarchicalLayoutCalculator()
        
        program_weight = calculator.calculate_font_weight(TaskType.PROGRAM, level=0)
        project_weight = calculator.calculate_font_weight(TaskType.PROJECT, level=1)
        task_weight = calculator.calculate_font_weight(TaskType.TASK, level=2)
        
        # Program should be bold, tasks should be normal
        assert program_weight == "bold"
        assert task_weight == "normal"
        
        # Project weight should be bold or normal
        assert project_weight in ["bold", "normal"]
    
    def test_deep_hierarchy_handling(self) -> None:
        """Test layout calculation for very deep hierarchies."""
        calculator = HierarchicalLayoutCalculator()
        
        # Create tasks with deep nesting
        tasks = []
        for level in range(6):  # 6 levels deep
            tasks.append(self._create_test_task(str(level), f"Level {level}", TaskType.TASK, level=level))
        
        layout = calculator.calculate_hierarchical_layout(tasks)
        
        # Should handle deep hierarchies gracefully
        assert len(layout.task_layouts) == len(tasks)
        
        # Indentation should continue to increase
        indentations = [task_layout.indentation_pixels for task_layout in layout.task_layouts]
        for i in range(1, len(indentations)):
            assert indentations[i] > indentations[i-1]
        
        # Should not exceed reasonable maximum indentation
        max_indent = max(indentations)
        assert max_indent <= calculator.indent_per_level * 10  # Reasonable limit
    
    def _create_test_task(self, task_id: str, name: str, task_type: TaskType, 
                         level: int, parent_id: str | None = None) -> ProcessedTask:
        """Create a test ProcessedTask with hierarchy information."""
        timeline = Timeline(start_date=date(2025, 1, 1), end_date=date(2025, 1, 10))
        task = ProcessedTask(
            id=task_id,
            name=name,
            description=None,
            timeline=timeline,
            status="not_started",
            priority="medium",
            progress_percent=0
        )
        
        # Add hierarchy metadata (these would be added by data processing)
        task.hierarchy_level = level
        task.parent_task_id = parent_id
        task.task_type = task_type
        
        return task


class TestIndentationRules:
    """Test indentation rules configuration."""
    
    def test_indentation_rules_creation(self) -> None:
        """Test creating indentation rules with custom settings."""
        rules = IndentationRules(
            pixels_per_level=20,
            max_levels=5,
            min_text_width=100
        )
        
        assert rules.pixels_per_level == 20
        assert rules.max_levels == 5
        assert rules.min_text_width == 100
    
    def test_effective_indentation_with_limits(self) -> None:
        """Test indentation calculation with maximum level limits."""
        rules = IndentationRules(pixels_per_level=15, max_levels=3)
        
        level_2_indent = rules.calculate_effective_indentation(level=2)
        level_5_indent = rules.calculate_effective_indentation(level=5)  # Exceeds max
        
        assert level_2_indent == 15 * 2  # Normal calculation
        assert level_5_indent == 15 * 3  # Capped at max_levels
    
    def test_text_width_calculation_with_indentation(self) -> None:
        """Test available text width calculation considering indentation."""
        rules = IndentationRules(pixels_per_level=20, min_text_width=80)
        total_width = 300
        
        level_0_text_width = rules.calculate_available_text_width(total_width, level=0)
        level_2_text_width = rules.calculate_available_text_width(total_width, level=2)
        
        assert level_0_text_width == total_width  # No indentation
        assert level_2_text_width == total_width - (20 * 2)  # Minus indentation
        
        # Should respect minimum text width
        deep_level_width = rules.calculate_available_text_width(total_width, level=10)
        assert deep_level_width >= rules.min_text_width


class TestLayoutDimensions:
    """Test layout dimensions data structure."""
    
    def test_dimensions_creation(self) -> None:
        """Test creating layout dimensions."""
        dims = LayoutDimensions(
            total_width=800,
            total_height=600,
            max_indentation=80,
            content_width=720
        )
        
        assert dims.total_width == 800
        assert dims.total_height == 600
        assert dims.max_indentation == 80
        assert dims.content_width == 720
    
    def test_dimensions_validation(self) -> None:
        """Test dimension validation."""
        # Valid dimensions should not raise errors
        dims = LayoutDimensions(total_width=100, total_height=100, max_indentation=20, content_width=80)
        assert dims.total_width > 0
        assert dims.total_height > 0
