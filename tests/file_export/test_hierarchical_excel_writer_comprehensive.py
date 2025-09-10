"""
Comprehensive tests for hierarchical Excel writer bug fixes.

Tests the specific fixes implemented in specification 005:
- Project/Phase column population (bug fix)
- Custom color application from grant data
- Auto-fit column width functionality
- Enhanced debugging and error handling
"""

import pytest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import Mock, patch

import openpyxl
from openpyxl.styles import PatternFill
from openpyxl.utils import get_column_letter

from src.file_export.hierarchical_excel_writer import HierarchicalExcelGanttWriter
from src.chart_generation.domain.visual_elements import ColorScheme
from src.data_processing.domain.entities import (
    ProcessedTask,
    Timeline,
    ProcessedResource,
)
from src.contracts.gantt_schema import TaskType


class TestProjectPhaseColumnPopulation:
    """Test fixes for Project/Phase column population (Columns A & B)."""

    def test_find_ancestor_by_level_basic(self) -> None:
        """Test basic ancestor finding functionality."""
        writer = HierarchicalExcelGanttWriter()

        # Create hierarchical task structure
        program = ProcessedTask(
            id="prog-1",
            name="Test Program",
            description=None,
            timeline=Timeline(start_date=date(2025, 1, 1), end_date=date(2025, 3, 1)),
            status="not_started",
            priority="high",
            progress_percent=0,
            hierarchy_level=0,
            task_type="program",
        )

        project = ProcessedTask(
            id="proj-1",
            name="Test Project",
            description=None,
            timeline=Timeline(start_date=date(2025, 1, 1), end_date=date(2025, 2, 1)),
            status="not_started",
            priority="high",
            progress_percent=0,
            hierarchy_level=1,
            parent_task_id="prog-1",
            task_type="project",
        )

        task = ProcessedTask(
            id="task-1",
            name="Test Task",
            description=None,
            timeline=Timeline(start_date=date(2025, 1, 1), end_date=date(2025, 1, 15)),
            status="not_started",
            priority="medium",
            progress_percent=0,
            hierarchy_level=2,
            parent_task_id="proj-1",
            task_type="task",
        )

        all_tasks = [program, project, task]
        leaf_tasks = [task]

        # Create worksheet
        wb = openpyxl.Workbook()
        ws = wb.active

        # Call the method
        writer._write_project_phase_labels(ws, leaf_tasks, all_tasks, start_row=5)

        # Verify Project (A) and Phase (B) columns are populated
        assert ws.cell(row=5, column=1).value == "Test Program"  # Program in column A
        assert ws.cell(row=5, column=2).value == "Test Project"  # Project in column B

    def test_orphaned_task_handling(self) -> None:
        """Test handling of tasks without proper parent relationships."""
        writer = HierarchicalExcelGanttWriter()

        # Create orphaned task (parent doesn't exist)
        orphaned_task = ProcessedTask(
            id="orphan-1",
            name="Orphaned Task",
            description=None,
            timeline=Timeline(start_date=date(2025, 1, 1), end_date=date(2025, 1, 15)),
            status="not_started",
            priority="medium",
            progress_percent=0,
            hierarchy_level=2,
            parent_task_id="missing-parent",
            task_type="task",
        )

        # Create worksheet
        wb = openpyxl.Workbook()
        ws = wb.active

        # Call the method
        writer._write_project_phase_labels(
            ws, [orphaned_task], [orphaned_task], start_row=5
        )

        # Should handle gracefully with empty values
        assert ws.cell(row=5, column=1).value == ""  # No program found
        assert ws.cell(row=5, column=2).value == ""  # No project found

    def test_multiple_leaf_tasks_same_project(self) -> None:
        """Test multiple leaf tasks under the same project show consistent labels."""
        writer = HierarchicalExcelGanttWriter()

        # Create hierarchical structure
        program = ProcessedTask(
            id="prog-1",
            name="Shared Program",
            description=None,
            timeline=Timeline(start_date=date(2025, 1, 1), end_date=date(2025, 3, 1)),
            status="not_started",
            priority="high",
            progress_percent=0,
            hierarchy_level=0,
            task_type="program",
        )

        project = ProcessedTask(
            id="proj-1",
            name="Shared Project",
            description=None,
            timeline=Timeline(start_date=date(2025, 1, 1), end_date=date(2025, 2, 1)),
            status="not_started",
            priority="high",
            progress_percent=0,
            hierarchy_level=1,
            parent_task_id="prog-1",
            task_type="project",
        )

        task1 = ProcessedTask(
            id="task-1",
            name="Task One",
            description=None,
            timeline=Timeline(start_date=date(2025, 1, 1), end_date=date(2025, 1, 15)),
            status="not_started",
            priority="medium",
            progress_percent=0,
            hierarchy_level=2,
            parent_task_id="proj-1",
            task_type="task",
        )

        task2 = ProcessedTask(
            id="task-2",
            name="Task Two",
            description=None,
            timeline=Timeline(start_date=date(2025, 1, 16), end_date=date(2025, 1, 31)),
            status="not_started",
            priority="medium",
            progress_percent=0,
            hierarchy_level=2,
            parent_task_id="proj-1",
            task_type="task",
        )

        all_tasks = [program, project, task1, task2]
        leaf_tasks = [task1, task2]

        # Create worksheet
        wb = openpyxl.Workbook()
        ws = wb.active

        # Call the method
        writer._write_project_phase_labels(ws, leaf_tasks, all_tasks, start_row=5)

        # Both tasks should show same program and project
        assert ws.cell(row=5, column=1).value == "Shared Program"
        assert ws.cell(row=5, column=2).value == "Shared Project"
        assert ws.cell(row=6, column=1).value == "Shared Program"
        assert ws.cell(row=6, column=2).value == "Shared Project"


class TestCustomColorSupport:
    """Test custom color application from grant data."""

    def test_get_task_color_custom_priority(self) -> None:
        """Test that custom colors from task data take highest priority."""
        writer = HierarchicalExcelGanttWriter()

        # Create task with custom color
        task = ProcessedTask(
            id="colored-task",
            name="Colored Task",
            description=None,
            timeline=Timeline(start_date=date(2025, 1, 1), end_date=date(2025, 1, 15)),
            status="in_progress",
            priority="high",
            progress_percent=50,
            color="#E74C3C",  # Custom red color
        )

        color = writer._get_task_color(task)
        assert color == "E74C3C"  # Should return custom color without '#'

    def test_get_task_color_status_priority(self) -> None:
        """Test status-based color priority when no custom color."""
        writer = HierarchicalExcelGanttWriter()

        # Use future dates to avoid overdue status
        future_start = date.today() + timedelta(days=30)
        future_end = future_start + timedelta(days=14)

        # Completed task
        completed_task = ProcessedTask(
            id="completed",
            name="Done Task",
            description=None,
            timeline=Timeline(start_date=future_start, end_date=future_end),
            status="completed",
            priority="medium",
            progress_percent=100,
        )

        color = writer._get_task_color(completed_task)
        assert color == "27AE60"  # Green for completed

        # Not started task (more predictable than in_progress)
        not_started_task = ProcessedTask(
            id="not-started",
            name="Pending Task",
            description=None,
            timeline=Timeline(start_date=future_start, end_date=future_end),
            status="not_started",
            priority="medium",
            progress_percent=0,
        )

        color = writer._get_task_color(not_started_task)
        assert color == "95A5A6"  # Gray for not started

    def test_get_task_color_hierarchy_fallback(self) -> None:
        """Test hierarchy-based color fallback."""
        writer = HierarchicalExcelGanttWriter()

        # Use future dates to avoid overdue status
        future_start = date.today() + timedelta(days=30)
        future_end_long = future_start + timedelta(days=60)
        future_end_short = future_start + timedelta(days=30)

        # Program level task (no custom color, neutral status that won't trigger status colors)
        program_task = ProcessedTask(
            id="program",
            name="Program Task",
            description=None,
            timeline=Timeline(start_date=future_start, end_date=future_end_long),
            status="planned",
            priority="high",
            progress_percent=0,  # Use 'planned' status
            hierarchy_level=0,
        )

        color = writer._get_task_color(program_task)
        # Should reach hierarchy fallback since status is not in predefined list
        assert color == "2E4F99"  # Dark blue for program level

        # Project level task
        project_task = ProcessedTask(
            id="project",
            name="Project Task",
            description=None,
            timeline=Timeline(start_date=future_start, end_date=future_end_short),
            status="planned",
            priority="high",
            progress_percent=0,  # Use 'planned' status
            hierarchy_level=1,
        )

        color = writer._get_task_color(project_task)
        assert color == "4A90E2"  # Medium blue for project level

    def test_get_progress_color_calculation(self) -> None:
        """Test progress color calculation (30% darker)."""
        writer = HierarchicalExcelGanttWriter()

        # Test with known base color
        base_color = "FF0000"  # Pure red (255, 0, 0)
        progress_color = writer._get_progress_color(base_color)

        # Should be ~30% darker: (178, 0, 0) -> B20000
        assert progress_color == "B20000"

        # Test with invalid color (should return fallback)
        invalid_color = "INVALID"
        progress_color = writer._get_progress_color(invalid_color)
        assert progress_color == "1C3A6E"  # Fallback dark blue

    def test_timeline_bars_use_custom_colors(self) -> None:
        """Test that timeline bars use custom colors when available."""
        writer = HierarchicalExcelGanttWriter()

        # Create task with custom color
        task = ProcessedTask(
            id="custom-color-task",
            name="Custom Task",
            description=None,
            timeline=Timeline(start_date=date(2025, 1, 5), end_date=date(2025, 1, 10)),
            status="in_progress",
            priority="medium",
            progress_percent=0,
            hierarchy_level=2,
            color="#F39C12",  # Custom orange
        )

        # Create worksheet
        wb = openpyxl.Workbook()
        ws = wb.active

        project_timeline = Timeline(
            start_date=date(2025, 1, 1), end_date=date(2025, 1, 31)
        )

        # Call the method
        writer._write_timeline_bars(ws, [task], project_timeline)

        # Check that timeline cells have the custom color
        # Task starts on day 5, so timeline column J+4 should be colored
        timeline_col = 10 + 4  # Column J is 10, task starts on day 5 (0-indexed = 4)
        col_letter = get_column_letter(timeline_col)
        cell = ws[f"{col_letter}5"]  # Row 5 is first task row

        # Excel may format colors differently (00 vs FF prefix)
        actual_color = cell.fill.start_color.rgb
        assert "F39C12" in actual_color  # Should contain custom color


class TestAutoFitColumnWidths:
    """Test auto-fit column width functionality."""

    def test_apply_auto_fit_column_widths_basic(self) -> None:
        """Test basic auto-fit column width calculation."""
        writer = HierarchicalExcelGanttWriter()

        # Create worksheet with sample data
        wb = openpyxl.Workbook()
        ws = wb.active

        # Add sample data with varying lengths
        ws["A1"] = "Short Program"  # 13 chars
        ws["B1"] = "Very Long Project Name That Should Expand Column"  # 50+ chars
        ws["C1"] = "Medium Task Name"  # 17 chars
        ws["D1"] = date(2025, 1, 1)  # Date

        # Apply auto-fit
        writer._apply_auto_fit_column_widths(ws)

        # Check that columns have reasonable widths
        col_a_width = ws.column_dimensions["A"].width
        col_b_width = ws.column_dimensions["B"].width
        col_c_width = ws.column_dimensions["C"].width
        col_d_width = ws.column_dimensions["D"].width

        # Column A should be at least 20 (min for Project)
        assert col_a_width >= 20

        # Column B should be capped at 35 (max for Phase)
        assert col_b_width <= 35

        # Column C should be wider than A (longer content)
        assert col_c_width >= 25  # Min for Task Name

        # Column D should be reasonable for dates
        assert 12 <= col_d_width <= 15

    def test_auto_fit_respects_min_max_constraints(self) -> None:
        """Test that auto-fit respects min/max width constraints."""
        writer = HierarchicalExcelGanttWriter()

        # Create worksheet
        wb = openpyxl.Workbook()
        ws = wb.active

        # Add very short content
        ws["A1"] = "X"
        # Add very long content
        ws["C1"] = "X" * 100  # Extremely long task name

        # Apply auto-fit
        writer._apply_auto_fit_column_widths(ws)

        col_a_width = ws.column_dimensions["A"].width
        col_c_width = ws.column_dimensions["C"].width

        # Should respect minimum width for A
        assert col_a_width >= 20  # Min for Project column

        # Should respect maximum width for C
        assert col_c_width <= 50  # Max for Task Name column

    def test_hierarchical_formatting_calls_auto_fit(self) -> None:
        """Test that hierarchical formatting includes auto-fit functionality."""
        writer = HierarchicalExcelGanttWriter()

        # Create mock layout
        from src.chart_generation.domain.hierarchical_layout import HierarchicalLayout

        mock_layout = Mock(spec=HierarchicalLayout)
        mock_layout.task_layouts = []

        # Create worksheet
        wb = openpyxl.Workbook()
        ws = wb.active

        # Mock the auto-fit method to verify it's called
        with patch.object(writer, "_apply_auto_fit_column_widths") as mock_auto_fit:
            writer._apply_hierarchical_formatting(ws, mock_layout)
            mock_auto_fit.assert_called_once_with(ws)

    def test_timeline_column_compact_width(self) -> None:
        """Test that timeline columns get compact width (3.5)."""
        writer = HierarchicalExcelGanttWriter()

        # Create mock layout
        from src.chart_generation.domain.hierarchical_layout import HierarchicalLayout

        mock_layout = Mock(spec=HierarchicalLayout)
        mock_layout.task_layouts = []

        # Create worksheet with timeline columns
        wb = openpyxl.Workbook()
        ws = wb.active

        # Add some timeline columns (simulate data up to column M)
        for col_num in range(10, 14):  # J, K, L, M
            col_letter = get_column_letter(col_num)
            ws[f"{col_letter}1"] = "Timeline"

        # Apply hierarchical formatting
        writer._apply_hierarchical_formatting(ws, mock_layout)

        # Check timeline columns have compact width
        for col_num in range(10, 14):
            col_letter = get_column_letter(col_num)
            width = ws.column_dimensions[col_letter].width
            assert width == 3.5  # Compact timeline width


class TestIntegratedBugFixes:
    """Test that all bug fixes work together in integration."""

    def test_complete_hierarchical_excel_generation(self) -> None:
        """End-to-end test with all fixes applied."""
        writer = HierarchicalExcelGanttWriter()

        # Create comprehensive task structure with custom colors
        program = ProcessedTask(
            id="prog-1",
            name="Match V4 Platform Enhancement",
            description=None,
            timeline=Timeline(start_date=date(2025, 1, 1), end_date=date(2025, 3, 31)),
            status="not_started",
            priority="critical",
            progress_percent=0,
            hierarchy_level=0,
            task_type="program",
            color="#2E86C1",
        )

        project = ProcessedTask(
            id="proj-1",
            name="Vector DB Migration",
            description=None,
            timeline=Timeline(start_date=date(2025, 1, 1), end_date=date(2025, 2, 15)),
            status="in_progress",
            priority="high",
            progress_percent=25,
            hierarchy_level=1,
            parent_task_id="prog-1",
            task_type="project",
        )

        task = ProcessedTask(
            id="task-1",
            name="Setup Qdrant PoC Environment",
            description=None,
            timeline=Timeline(start_date=date(2025, 1, 5), end_date=date(2025, 1, 10)),
            status="in_progress",
            priority="medium",
            progress_percent=60,
            hierarchy_level=2,
            parent_task_id="proj-1",
            task_type="task",
            color="#E74C3C",
            assigned_resources=["nguyen_minh_quan"],
        )

        resources = [
            ProcessedResource(
                id="nguyen_minh_quan",
                name="Nguyen Minh Quan",
                role="Senior AI Engineer",
            )
        ]
        project_timeline = Timeline(
            start_date=date(2025, 1, 1), end_date=date(2025, 3, 31)
        )
        temp_path = Path("temp_comprehensive_test.xlsx")

        try:
            # Generate the complete chart
            writer.write_gantt_chart(
                tasks=[program, project, task],
                resources=resources,
                project_timeline=project_timeline,
                output_path=temp_path,
                project_name="Comprehensive Bug Fix Test",
            )

            assert temp_path.exists()

            # Load and verify all fixes
            wb = openpyxl.load_workbook(temp_path)
            ws = wb.active

            # Verify headers are correct
            assert ws["A4"].value == "Project"
            assert ws["B4"].value == "Phase"
            assert ws["C4"].value == "Task Name"
            assert ws["I4"].value == "Assigned Resources"

            # Verify Project/Phase labels are populated (only leaf task shown)
            assert (
                ws["A5"].value == "Match V4 Platform Enhancement"
            )  # Program in column A
            assert ws["B5"].value == "Vector DB Migration"  # Project in column B
            assert ws["C5"].value == "Setup Qdrant PoC Environment"  # Task in column C
            assert "Nguyen Minh Quan" in str(ws["I5"].value)  # Resource name

            # Verify auto-fit applied (columns have reasonable widths)
            assert ws.column_dimensions["A"].width >= 20  # Auto-fit applied
            assert ws.column_dimensions["C"].width >= 25  # Task name column

            # Verify timeline bars with custom color
            timeline_col = 10 + 4  # Task starts on day 5 (0-indexed = 4)
            col_letter = get_column_letter(timeline_col)
            timeline_cell = ws[f"{col_letter}5"]
            assert timeline_cell.fill.start_color.rgb is not None  # Has color

        finally:
            if temp_path.exists():
                temp_path.unlink()
