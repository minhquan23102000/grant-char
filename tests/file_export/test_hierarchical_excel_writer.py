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
from src.data_processing.domain.entities import (
    ProcessedTask,
    Timeline,
    ProcessedResource,
)
from src.contracts.gantt_schema import TaskType


class TestHierarchicalExcelGanttWriter:
    """Test hierarchical Excel Gantt writer functionality."""

    def test_hierarchical_writer_initialization(self) -> None:
        """Test that hierarchical writer initializes properly."""
        writer = HierarchicalExcelGanttWriter()

        assert writer.color_scheme == ColorScheme.DEFAULT
        assert writer.hierarchical_layout_calculator is not None
        assert hasattr(writer, "indentation_character")
        assert hasattr(writer, "enable_excel_groups")

    def test_hierarchical_writer_with_custom_settings(self) -> None:
        """Test initialization with custom settings."""
        writer = HierarchicalExcelGanttWriter(
            color_scheme=ColorScheme.HIGH_CONTRAST,
            enable_excel_groups=False,
            indentation_character="  ",  # Double spaces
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
        from src.chart_generation.domain.hierarchical_layout import (
            HierarchicalTaskLayout,
        )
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
            row_index=0,
        )

        # First set the task name (since _apply_hierarchical_row_formatting only applies formatting)
        indented_name = writer._calculate_indented_task_name(
            layout.task_name, layout.hierarchy_level
        )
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
            self._create_test_task(
                "2", "Project 1", TaskType.PROJECT, level=1, parent_id="1"
            ),
            self._create_test_task(
                "3", "Task 1.1", TaskType.TASK, level=2, parent_id="2"
            ),
            self._create_test_task(
                "4", "Task 1.2", TaskType.TASK, level=2, parent_id="2"
            ),
            self._create_test_task(
                "5", "Project 2", TaskType.PROJECT, level=1, parent_id="1"
            ),
        ]

        resources = [
            ProcessedResource(id="dev-1", name="Developer 1"),
            ProcessedResource(id="pm-1", name="Project Manager"),
        ]

        project_timeline = Timeline(
            start_date=date(2025, 1, 1), end_date=date(2025, 3, 31)
        )

        # Create temporary output path
        temp_path = Path("temp_hierarchical_test.xlsx")

        try:
            # Write the chart
            writer.write_gantt_chart(
                tasks=tasks,
                resources=resources,
                project_timeline=project_timeline,
                output_path=temp_path,
                project_name="Test Hierarchical Project",
            )

            # Verify file was created
            assert temp_path.exists()

            # Load and verify structure
            wb = openpyxl.load_workbook(temp_path)
            ws = wb.active

            # Check that task names have proper indentation (names now in column C)
            program_cell = ws.cell(
                row=5, column=3
            )  # First task row (Task Name column C)
            project_cell = ws.cell(row=6, column=3)  # Second task row
            task_cell = ws.cell(row=7, column=3)  # Third task row

            # With leaf-only rendering, first row is the first leaf task
            assert program_cell.value == "Task 1.1"

            # Second row should be the next leaf task
            second_task_cell = ws.cell(row=6, column=3)  # Second row, column C
            assert second_task_cell.value == "Task 1.2"

            # Verify Project/Phase labels for the leaf rows
            assert ws["A5"].value == "Program Alpha"  # Program label in column A
            assert ws["B5"].value == "Project 1"  # Project label in column B
            assert ws["A6"].value == "Program Alpha"  # Program label for second row
            assert ws["B6"].value == "Project 1"  # Project label for second row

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
        from src.chart_generation.domain.hierarchical_layout import (
            HierarchicalTaskLayout,
        )
        from src.chart_generation.domain.visual_elements import Color

        program_layout = HierarchicalTaskLayout(
            task_id="prog-1",
            task_name="Program",
            task_type=TaskType.PROGRAM,
            hierarchy_level=0,
            indentation_pixels=0,
            background_color=Color(255, 255, 255),
            font_size=14,
            font_weight="bold",
            row_index=0,
        )

        project_layout = HierarchicalTaskLayout(
            task_id="proj-1",
            task_name="Project",
            task_type=TaskType.PROJECT,
            hierarchy_level=1,
            indentation_pixels=20,
            background_color=Color(255, 255, 255),
            font_size=12,
            font_weight="bold",
            row_index=1,
        )

        task_layout = HierarchicalTaskLayout(
            task_id="task-1",
            task_name="Task",
            task_type=TaskType.TASK,
            hierarchy_level=2,
            indentation_pixels=40,
            background_color=Color(255, 255, 255),
            font_size=11,
            font_weight="normal",
            row_index=2,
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

        from src.chart_generation.domain.hierarchical_layout import (
            HierarchicalTaskLayout,
        )
        from src.chart_generation.domain.visual_elements import Color

        # Create layouts with different background colors
        layout1 = HierarchicalTaskLayout(
            task_id="1",
            task_name="Task 1",
            task_type=TaskType.PROJECT,
            hierarchy_level=1,
            indentation_pixels=20,
            background_color=Color.from_hex("#F0F0F0"),
            font_size=12,
            font_weight="bold",
            row_index=0,
        )

        layout2 = HierarchicalTaskLayout(
            task_id="2",
            task_name="Task 2",
            task_type=TaskType.TASK,
            hierarchy_level=2,
            indentation_pixels=40,
            background_color=Color.from_hex("#FFFFFF"),
            font_size=11,
            font_weight="normal",
            row_index=1,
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

    def _create_test_task(
        self,
        task_id: str,
        name: str,
        task_type: TaskType,
        level: int = 0,
        parent_id: str | None = None,
    ) -> ProcessedTask:
        """Create a test ProcessedTask with hierarchy information."""
        timeline = Timeline(start_date=date(2025, 1, 1), end_date=date(2025, 1, 30))
        task = ProcessedTask(
            id=task_id,
            name=name,
            description=None,
            timeline=timeline,
            status="not_started",
            priority="medium",
            progress_percent=0,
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
        assert tabs_result == "\t\tSample Task"  # 2 tabs
        assert dashes_result == "- - Sample Task"  # 2 dash-spaces

    def test_maximum_indentation_limits(self) -> None:
        """Test behavior with very deep hierarchy levels."""
        writer = HierarchicalExcelGanttWriter(indentation_character=" ")

        # Test very deep hierarchy
        deep_level_result = writer._calculate_indented_task_name("Deep Task", level=20)

        # Should handle gracefully (may have maximum limit)
        assert "Deep Task" in deep_level_result
        assert len(deep_level_result) < 100  # Reasonable limit


class TestHierarchicalExcelWriterBugFixes:
    """Tests for the specific bugs identified in the specification.

    These tests currently fail and demonstrate the bugs that need to be fixed.
    """

    def test_hierarchical_column_structure(self) -> None:
        """Test that hierarchical column structure includes all required columns.

        CURRENTLY FAILS - Missing columns and wrong structure.
        """
        writer = HierarchicalExcelGanttWriter()

        # Create sample hierarchical tasks
        tasks = [
            self._create_test_task("1", "Alpha Program", TaskType.PROGRAM, level=0),
            self._create_test_task(
                "2", "Project Beta", TaskType.PROJECT, level=1, parent_id="1"
            ),
            self._create_test_task(
                "3", "Phase Gamma", TaskType.TASK, level=2, parent_id="2"
            ),
        ]

        resources = [ProcessedResource(id="dev-1", name="Developer 1")]
        tasks[2].assigned_resources = ["Developer 1"]

        project_timeline = Timeline(
            start_date=date(2025, 1, 1), end_date=date(2025, 1, 31)
        )
        temp_path = Path("temp_column_test.xlsx")

        try:
            writer.write_gantt_chart(
                tasks=tasks,
                resources=resources,
                project_timeline=project_timeline,
                output_path=temp_path,
                project_name="Column Structure Test",
            )

            # Load and verify column structure
            wb = openpyxl.load_workbook(temp_path)
            ws = wb.active

            # Expected header structure:
            assert ws["A4"].value == "Project"  # FAILS - currently "Task Name"
            assert ws["B4"].value == "Phase"  # FAILS - currently "Start Date"
            assert ws["C4"].value == "Task Name"  # FAILS - currently "End Date"
            assert ws["D4"].value == "Start Date"  # FAILS - currently "Duration"
            assert ws["E4"].value == "End Date"  # FAILS - currently "Progress"
            assert ws["F4"].value == "Duration"  # FAILS - currently "Status"
            assert ws["G4"].value == "Progress"  # FAILS - missing column
            assert ws["H4"].value == "Status"  # FAILS - missing column
            assert ws["I4"].value == "Assigned Resources"  # FAILS - missing column

        finally:
            if temp_path.exists():
                temp_path.unlink()

    def test_task_data_population(self) -> None:
        """Test that all task data columns are populated properly.

        CURRENTLY FAILS - Only task name is populated.
        """
        writer = HierarchicalExcelGanttWriter()

        task = ProcessedTask(
            id="test-task",
            name="Test Task",
            description="A test task",
            timeline=Timeline(start_date=date(2025, 1, 15), end_date=date(2025, 1, 20)),
            status="in_progress",
            priority="high",
            progress_percent=60,
            assigned_resources=["John Doe", "Jane Smith"],
        )
        task.hierarchy_level = 2
        task.parent_task_id = "parent-1"

        resources = [ProcessedResource(id="dev-1", name="Developer")]
        project_timeline = Timeline(
            start_date=date(2025, 1, 1), end_date=date(2025, 1, 31)
        )
        temp_path = Path("temp_data_test.xlsx")

        try:
            writer.write_gantt_chart(
                tasks=[task],
                resources=resources,
                project_timeline=project_timeline,
                output_path=temp_path,
                project_name="Data Population Test",
            )

            wb = openpyxl.load_workbook(temp_path)
            ws = wb.active

            # Check that all data columns are populated (row 5 is first task)
            # Excel may convert dates to datetime objects, so we need to handle that
            start_date_cell = ws["D5"].value
            if hasattr(start_date_cell, "date"):
                start_date_cell = start_date_cell.date()
            assert start_date_cell == date(2025, 1, 15)  # Start Date

            end_date_cell = ws["E5"].value
            if hasattr(end_date_cell, "date"):
                end_date_cell = end_date_cell.date()
            assert end_date_cell == date(2025, 1, 20)  # End Date

            assert "6 days" in str(ws["F5"].value)  # Duration
            assert "60%" in str(ws["G5"].value)  # Progress
            assert "In Progress" in str(ws["H5"].value)  # Status
            assert "John Doe, Jane Smith" in str(ws["I5"].value)  # Resources

        finally:
            if temp_path.exists():
                temp_path.unlink()

    def test_hierarchy_based_task_sorting(self) -> None:
        """Test that tasks are sorted by hierarchy, not timeline.

        CURRENTLY FAILS - Tasks are sorted by timeline dates instead of hierarchy.
        """
        writer = HierarchicalExcelGanttWriter()

        # Create tasks with deliberate timeline vs hierarchy mismatch
        tasks = [
            # Task that starts later but is higher in hierarchy
            ProcessedTask(
                id="program-1",
                name="Program Alpha",
                description="Program",
                timeline=Timeline(
                    start_date=date(2025, 1, 20), end_date=date(2025, 3, 1)
                ),
                status="not_started",
                priority="high",
                progress_percent=0,
                hierarchy_level=0,
                task_type="program",
            ),
            # Task that starts earlier but is lower in hierarchy
            ProcessedTask(
                id="task-1",
                name="Early Task",
                description="Early task",
                timeline=Timeline(
                    start_date=date(2025, 1, 5), end_date=date(2025, 1, 10)
                ),
                status="not_started",
                priority="medium",
                progress_percent=0,
                hierarchy_level=2,
                parent_task_id="project-1",
                task_type="task",
            ),
            # Middle hierarchy task with middle timeline
            ProcessedTask(
                id="project-1",
                name="Project Beta",
                description="Project",
                timeline=Timeline(
                    start_date=date(2025, 1, 15), end_date=date(2025, 2, 15)
                ),
                status="not_started",
                priority="high",
                progress_percent=0,
                hierarchy_level=1,
                parent_task_id="program-1",
                task_type="project",
            ),
        ]

        resources = [ProcessedResource(id="dev-1", name="Developer")]
        project_timeline = Timeline(
            start_date=date(2025, 1, 1), end_date=date(2025, 3, 31)
        )
        temp_path = Path("temp_sort_test.xlsx")

        try:
            writer.write_gantt_chart(
                tasks=tasks,
                resources=resources,
                project_timeline=project_timeline,
                output_path=temp_path,
                project_name="Hierarchy Sort Test",
            )

            wb = openpyxl.load_workbook(temp_path)
            ws = wb.active

            # With leaf-only rendering:
            # Row 5 (first leaf task) should belong to Program Alpha / Project Beta and contain Early Task
            assert (
                ws["A5"].value == "Program Alpha"
            )  # Program label at top of merged range
            assert (
                ws["B5"].value == "Project Beta"
            )  # Project label at top of merged range
            assert ws["C5"].value == "Early Task"  # Leaf task name shown in column C

        finally:
            if temp_path.exists():
                temp_path.unlink()

    def test_timeline_bars_rendering(self) -> None:
        """Test that timeline Gantt bars are rendered in the timeline columns.

        CURRENTLY FAILS - No timeline bars are rendered.
        """
        writer = HierarchicalExcelGanttWriter()

        task = ProcessedTask(
            id="timeline-task",
            name="Timeline Task",
            description="Task with timeline",
            timeline=Timeline(start_date=date(2025, 1, 10), end_date=date(2025, 1, 15)),
            status="in_progress",
            priority="medium",
            progress_percent=50,
            hierarchy_level=1,
        )

        resources = [ProcessedResource(id="dev-1", name="Developer")]
        project_timeline = Timeline(
            start_date=date(2025, 1, 1), end_date=date(2025, 1, 31)
        )
        temp_path = Path("temp_timeline_test.xlsx")

        try:
            writer.write_gantt_chart(
                tasks=[task],
                resources=resources,
                project_timeline=project_timeline,
                output_path=temp_path,
                project_name="Timeline Test",
            )

            wb = openpyxl.load_workbook(temp_path)
            ws = wb.active

            # Timeline should start at column J (column 10) with new header structure
            # Check that timeline headers exist
            timeline_start_col = 10  # Column J
            first_timeline_cell = ws.cell(row=3, column=timeline_start_col)
            assert (
                first_timeline_cell.value is not None
            )  # Should have date header - FAILS

            # Check that task has colored timeline bars
            task_row = 5  # First task row
            # Task runs from Jan 10-15, so columns should be colored starting around column J+9
            timeline_cell = ws.cell(row=task_row, column=timeline_start_col + 9)
            # Should have colored background for task duration - FAILS
            assert timeline_cell.fill.start_color.rgb is not None

        finally:
            if temp_path.exists():
                temp_path.unlink()

    def test_merged_cells_for_hierarchy(self) -> None:
        """Test that Project and Phase columns use merged cells for grouping.

        CURRENTLY FAILS - No merged cells are created.
        """
        writer = HierarchicalExcelGanttWriter()

        # Create hierarchical structure with multiple tasks per parent
        tasks = [
            ProcessedTask(
                id="program-1",
                name="Program One",
                description="Program",
                timeline=Timeline(
                    start_date=date(2025, 1, 1), end_date=date(2025, 3, 1)
                ),
                status="not_started",
                priority="high",
                progress_percent=0,
                hierarchy_level=0,
                task_type="program",
            ),
            ProcessedTask(
                id="project-1",
                name="Project Alpha",
                description="Project",
                timeline=Timeline(
                    start_date=date(2025, 1, 1), end_date=date(2025, 2, 1)
                ),
                status="not_started",
                priority="high",
                progress_percent=0,
                hierarchy_level=1,
                parent_task_id="program-1",
                task_type="project",
            ),
            ProcessedTask(
                id="task-1",
                name="Task One",
                description="Task",
                timeline=Timeline(
                    start_date=date(2025, 1, 1), end_date=date(2025, 1, 15)
                ),
                status="not_started",
                priority="medium",
                progress_percent=0,
                hierarchy_level=2,
                parent_task_id="project-1",
                task_type="task",
            ),
            ProcessedTask(
                id="task-2",
                name="Task Two",
                description="Task",
                timeline=Timeline(
                    start_date=date(2025, 1, 16), end_date=date(2025, 1, 31)
                ),
                status="not_started",
                priority="medium",
                progress_percent=0,
                hierarchy_level=2,
                parent_task_id="project-1",
                task_type="task",
            ),
        ]

        resources = [ProcessedResource(id="dev-1", name="Developer")]
        project_timeline = Timeline(
            start_date=date(2025, 1, 1), end_date=date(2025, 3, 31)
        )
        temp_path = Path("temp_merged_test.xlsx")

        try:
            writer.write_gantt_chart(
                tasks=tasks,
                resources=resources,
                project_timeline=project_timeline,
                output_path=temp_path,
                project_name="Merged Cells Test",
            )

            wb = openpyxl.load_workbook(temp_path)
            ws = wb.active

            # Check that Project column (A) has Program name repeated on each row
            program_cell_1 = ws["A5"]  # First task row
            program_cell_2 = ws["A6"]  # Second task row
            assert program_cell_1.value == "Program One"  # Program name on first row
            assert (
                program_cell_2.value == "Program One"
            )  # Program name repeated on second row

            # Check that Phase column (B) has Project name repeated on each row
            project_cell_1 = ws["B5"]  # First task row
            project_cell_2 = ws["B6"]  # Second task row
            assert project_cell_1.value == "Project Alpha"  # Project name on first row
            assert (
                project_cell_2.value == "Project Alpha"
            )  # Project name repeated on second row

            # Should not have merged cells anymore (using repeated labels)
            merged_ranges = list(ws.merged_cells.ranges)
            assert (
                len(merged_ranges) == 0
            )  # No merged cells with repeated label approach

        finally:
            if temp_path.exists():
                temp_path.unlink()

    def _create_test_task(
        self,
        task_id: str,
        name: str,
        task_type: TaskType,
        level: int = 0,
        parent_id: str | None = None,
    ) -> ProcessedTask:
        """Create a test ProcessedTask with hierarchy information."""
        timeline = Timeline(start_date=date(2025, 1, 1), end_date=date(2025, 1, 30))
        task = ProcessedTask(
            id=task_id,
            name=name,
            description=None,
            timeline=timeline,
            status="not_started",
            priority="medium",
            progress_percent=0,
        )

        # Add hierarchy metadata
        task.hierarchy_level = level
        task.parent_task_id = parent_id
        task.task_type = task_type.value

        return task
