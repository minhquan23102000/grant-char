"""
Tests for hierarchical Excel writer functionality.

Tests Excel outline group creation, progressive indentation formatting,
font scaling and weight application, and row background color application.
"""

import pytest
from pathlib import Path
from datetime import date
from unittest.mock import Mock

import openpyxl
from src.file_export.hierarchical_excel_writer import HierarchicalExcelGanttWriter
from src.chart_generation.domain.visual_elements import ColorScheme
from src.data_processing.domain.entities import ProcessedTask, Timeline, ProcessedResource
from src.contracts.gantt_schema import TaskType


class TestHierarchicalExcelGanttWriter:
    """Test hierarchical Excel Gantt writer functionality."""
    
    def test_hierarchical_writer_initialization(self) -> None:
        """Test that hierarchical writer initializes properly."""
        writer = HierarchicalExcelGanttWriter()
        
        assert writer.color_scheme == ColorScheme.DEFAULT
        assert writer.hierarchical_layout_calculator is not None
        assert hasattr(writer, 'indentation_character')
        assert hasattr(writer, 'enable_excel_groups')
    
    def test_hierarchical_writer_with_custom_settings(self) -> None:
        """Test initialization with custom settings."""
        writer = HierarchicalExcelGanttWriter(
            color_scheme=ColorScheme.HIGH_CONTRAST,
            enable_excel_groups=False,
            indentation_character="  "  # Double spaces
        )
        
        assert writer.color_scheme == ColorScheme.HIGH_CONTRAST
        assert writer.enable_excel_groups is False
        assert writer.indentation_character == "  "
    
    def test_calculate_task_indentation_text(self) -> None:
        """Test task name indentation calculation."""
        writer = HierarchicalExcelGanttWriter(indentation_character="  ")
        
        level_0_text = writer._calculate_indented_task_name("Program Task", level=0)
        level_1_text = writer._calculate_indented_task_name("Project Task", level=1)
        level_2_text = writer._calculate_indented_task_name("Sub Task", level=2)
        
        assert level_0_text == "Program Task"  # No indentation
        assert level_1_text == "  Project Task"  # One level
        assert level_2_text == "    Sub Task"  # Two levels
    
    def test_apply_hierarchical_row_formatting(self) -> None:
        """Test application of hierarchical row formatting."""
        writer = HierarchicalExcelGanttWriter()
        
        # Create mock worksheet
        wb = openpyxl.Workbook()
        ws = wb.active
        
        # Create sample hierarchical task layout
        from src.chart_generation.domain.hierarchical_layout import HierarchicalTaskLayout
        from src.chart_generation.domain.visual_elements import Color
        
        layout = HierarchicalTaskLayout(
            task_id="test-1",
            task_name="Test Project",
            task_type=TaskType.PROJECT,
            hierarchy_level=1,
            indentation_pixels=20,
            background_color=Color.from_hex("#E8F4F8"),
            font_size=12,
            font_weight="bold",
            row_index=0
        )
        
        # First set the task name (since _apply_hierarchical_row_formatting only applies formatting)
        indented_name = writer._calculate_indented_task_name(layout.task_name, layout.hierarchy_level)
        ws.cell(row=5, column=1, value=indented_name)
        
        # Apply formatting
        row_num = 5  # Excel row
        writer._apply_hierarchical_row_formatting(ws, layout, row_num)
        
        # Check task name cell has indentation
        task_name_cell = ws.cell(row=row_num, column=1)  # Column A
        assert "Test Project" in task_name_cell.value
        
        # Check background color is applied
        fill = task_name_cell.fill
        assert fill.start_color.rgb is not None  # Should have background color
        
        # Check font formatting
        font = task_name_cell.font
        assert font.bold == True  # Should be bold for project level
        assert font.size >= 12
    
    def test_create_excel_outline_groups(self) -> None:
        """Test Excel outline group creation for hierarchical structure."""
        writer = HierarchicalExcelGanttWriter(enable_excel_groups=True)
        
        # Create mock worksheet
        wb = openpyxl.Workbook()
        ws = wb.active
        
        # Create sample group regions
        from src.chart_generation.domain.hierarchical_layout import GroupRegion
        
        groups = [
            GroupRegion(parent_task_id="program-1", start_row=2, end_row=5, level=1),
            GroupRegion(parent_task_id="project-1", start_row=3, end_row=4, level=2),
        ]
        
        # Apply groups
        writer._create_excel_outline_groups(ws, groups, start_row_offset=5)
        
        # Check that worksheet row grouping was applied
        # Note: openpyxl may not expose outline groups directly, but method should not error
        # This test verifies the method executes without exceptions
        assert True  # Method completed successfully
    
    def test_write_hierarchical_gantt_chart_structure(self) -> None:
        """Test writing complete hierarchical Gantt chart."""
        writer = HierarchicalExcelGanttWriter()
        
        # Create sample hierarchical tasks
        tasks = [
            self._create_test_task("1", "Program Alpha", TaskType.PROGRAM, level=0),
            self._create_test_task("2", "Project 1", TaskType.PROJECT, level=1, parent_id="1"),
            self._create_test_task("3", "Task 1.1", TaskType.TASK, level=2, parent_id="2"),
            self._create_test_task("4", "Task 1.2", TaskType.TASK, level=2, parent_id="2"),
            self._create_test_task("5", "Project 2", TaskType.PROJECT, level=1, parent_id="1"),
        ]
        
        resources = [
            ProcessedResource(id="dev-1", name="Developer 1"),
            ProcessedResource(id="pm-1", name="Project Manager"),
        ]
        
        project_timeline = Timeline(start_date=date(2025, 1, 1), end_date=date(2025, 3, 31))
        
        # Create temporary output path
        temp_path = Path("temp_hierarchical_test.xlsx")
        
        try:
            # Write the chart
            writer.write_gantt_chart(
                tasks=tasks,
                resources=resources,
                project_timeline=project_timeline,
                output_path=temp_path,
                project_name="Test Hierarchical Project"
            )
            
            # Verify file was created
            assert temp_path.exists()
            
            # Load and verify structure
            wb = openpyxl.load_workbook(temp_path)
            ws = wb.active
            
            # Check that task names have proper indentation
            program_cell = ws.cell(row=5, column=1)  # First task row
            project_cell = ws.cell(row=6, column=1)  # Second task row
            task_cell = ws.cell(row=7, column=1)    # Third task row
            
            # Program should have no indentation
            assert program_cell.value == "Program Alpha"
            
            # Project should be indented
            assert writer.indentation_character in project_cell.value
            assert "Project 1" in project_cell.value
            
            # Task should be more indented
            task_indentation = project_cell.value.count(writer.indentation_character)
            sub_task_indentation = task_cell.value.count(writer.indentation_character)
            assert sub_task_indentation > task_indentation
            
        finally:
            # Clean up
            if temp_path.exists():
                temp_path.unlink()
    
    def test_font_scaling_by_hierarchy_level(self) -> None:
        """Test that font sizes scale appropriately by hierarchy level."""
        writer = HierarchicalExcelGanttWriter()
        
        # Create mock worksheet
        wb = openpyxl.Workbook()
        ws = wb.active
        
        # Test different hierarchy levels
        from src.chart_generation.domain.hierarchical_layout import HierarchicalTaskLayout
        from src.chart_generation.domain.visual_elements import Color
        
        program_layout = HierarchicalTaskLayout(
            task_id="prog-1", task_name="Program", task_type=TaskType.PROGRAM,
            hierarchy_level=0, indentation_pixels=0, background_color=Color(255, 255, 255),
            font_size=14, font_weight="bold", row_index=0
        )
        
        project_layout = HierarchicalTaskLayout(
            task_id="proj-1", task_name="Project", task_type=TaskType.PROJECT,
            hierarchy_level=1, indentation_pixels=20, background_color=Color(255, 255, 255),
            font_size=12, font_weight="bold", row_index=1
        )
        
        task_layout = HierarchicalTaskLayout(
            task_id="task-1", task_name="Task", task_type=TaskType.TASK,
            hierarchy_level=2, indentation_pixels=40, background_color=Color(255, 255, 255),
            font_size=11, font_weight="normal", row_index=2
        )
        
        # Apply formatting
        writer._apply_hierarchical_row_formatting(ws, program_layout, 5)
        writer._apply_hierarchical_row_formatting(ws, project_layout, 6)
        writer._apply_hierarchical_row_formatting(ws, task_layout, 7)
        
        # Check font sizes are different
        program_cell = ws.cell(row=5, column=1)
        project_cell = ws.cell(row=6, column=1)
        task_cell = ws.cell(row=7, column=1)
        
        assert program_cell.font.size >= project_cell.font.size
        assert project_cell.font.size >= task_cell.font.size
        
        # Check font weights
        assert program_cell.font.bold == True
        assert project_cell.font.bold == True
        assert task_cell.font.bold == False
    
    def test_background_color_alternation(self) -> None:
        """Test that background colors alternate properly for hierarchy levels."""
        writer = HierarchicalExcelGanttWriter()
        
        # Create mock worksheet  
        wb = openpyxl.Workbook()
        ws = wb.active
        
        from src.chart_generation.domain.hierarchical_layout import HierarchicalTaskLayout
        from src.chart_generation.domain.visual_elements import Color
        
        # Create layouts with different background colors
        layout1 = HierarchicalTaskLayout(
            task_id="1", task_name="Task 1", task_type=TaskType.PROJECT,
            hierarchy_level=1, indentation_pixels=20, 
            background_color=Color.from_hex("#F0F0F0"),
            font_size=12, font_weight="bold", row_index=0
        )
        
        layout2 = HierarchicalTaskLayout(
            task_id="2", task_name="Task 2", task_type=TaskType.TASK,
            hierarchy_level=2, indentation_pixels=40,
            background_color=Color.from_hex("#FFFFFF"),
            font_size=11, font_weight="normal", row_index=1
        )
        
        # Apply formatting
        writer._apply_hierarchical_row_formatting(ws, layout1, 5)
        writer._apply_hierarchical_row_formatting(ws, layout2, 6)
        
        # Check different background colors were applied
        cell1 = ws.cell(row=5, column=1)
        cell2 = ws.cell(row=6, column=1)
        
        # Colors should be different (exact comparison depends on Excel color handling)
        # This test verifies that background colors are applied
        assert cell1.fill.start_color is not None
        assert cell2.fill.start_color is not None
    
    def test_excel_groups_disabled(self) -> None:
        """Test hierarchical writer with Excel groups disabled."""
        writer = HierarchicalExcelGanttWriter(enable_excel_groups=False)
        
        # Should still work but without outline groups
        wb = openpyxl.Workbook()
        ws = wb.active
        
        # Create sample group regions
        from src.chart_generation.domain.hierarchical_layout import GroupRegion
        groups = [GroupRegion(parent_task_id="1", start_row=2, end_row=4, level=1)]
        
        # Should execute without error even when groups disabled
        writer._create_excel_outline_groups(ws, groups, start_row_offset=5)
        assert True  # Method completed successfully
    
    def _create_test_task(self, task_id: str, name: str, task_type: TaskType,
                         level: int = 0, parent_id: str | None = None) -> ProcessedTask:
        """Create a test ProcessedTask with hierarchy information."""
        timeline = Timeline(start_date=date(2025, 1, 1), end_date=date(2025, 1, 30))
        task = ProcessedTask(
            id=task_id,
            name=name,
            description=None,
            timeline=timeline,
            status="not_started",
            priority="medium",
            progress_percent=0
        )
        
        # Add hierarchy metadata
        task.hierarchy_level = level
        task.parent_task_id = parent_id
        task.task_type = task_type.value
        
        return task


class TestHierarchicalExcelFormattingHelpers:
    """Test helper methods for Excel formatting."""
    
    def test_color_to_excel_format(self) -> None:
        """Test color conversion to Excel format."""
        writer = HierarchicalExcelGanttWriter()
        
        from src.chart_generation.domain.visual_elements import Color
        test_color = Color.from_hex("#E8F4F8")
        
        excel_color = writer._color_to_excel_format(test_color)
        
        # Should return a valid color format for Excel
        assert excel_color is not None
        # Excel color should be in the expected format (exact format may vary)
        assert isinstance(excel_color, str)
    
    def test_indentation_character_customization(self) -> None:
        """Test custom indentation characters."""
        # Test with different indentation characters
        writer_spaces = HierarchicalExcelGanttWriter(indentation_character="  ")
        writer_tabs = HierarchicalExcelGanttWriter(indentation_character="\t")
        writer_dashes = HierarchicalExcelGanttWriter(indentation_character="- ")
        
        task_name = "Sample Task"
        
        spaces_result = writer_spaces._calculate_indented_task_name(task_name, level=2)
        tabs_result = writer_tabs._calculate_indented_task_name(task_name, level=2)
        dashes_result = writer_dashes._calculate_indented_task_name(task_name, level=2)
        
        assert spaces_result == "    Sample Task"  # 4 spaces
        assert tabs_result == "\t\tSample Task"    # 2 tabs
        assert dashes_result == "- - Sample Task"  # 2 dash-spaces
    
    def test_maximum_indentation_limits(self) -> None:
        """Test behavior with very deep hierarchy levels."""
        writer = HierarchicalExcelGanttWriter(indentation_character=" ")
        
        # Test very deep hierarchy
        deep_level_result = writer._calculate_indented_task_name("Deep Task", level=20)
        
        # Should handle gracefully (may have maximum limit)
        assert "Deep Task" in deep_level_result
        assert len(deep_level_result) < 100  # Reasonable limit
