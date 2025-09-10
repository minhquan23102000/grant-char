"""
Integration tests for hierarchical Gantt chart comprehensive bug fixes.

Tests the end-to-end functionality with fixes from specification 005:
- Project/Phase column blank values fixed
- Custom colors from grant data applied
- Auto-fit column functionality working
- Complete integration with example.gantt data
"""

import pytest
from datetime import date
from pathlib import Path

import openpyxl
from openpyxl.utils import get_column_letter

# from src.cli.gantt_cli import main as cli_main
from src.file_export.hierarchical_excel_writer import HierarchicalExcelGanttWriter
from src.data_processing.domain.entities import (
    ProcessedTask,
    Timeline,
    ProcessedResource,
)
from src.chart_generation.domain.visual_elements import ColorScheme


class TestHierarchicalGanttComprehensive:
    """Integration tests for comprehensive bug fixes."""

    def test_fix_project_phase_blank_columns(self) -> None:
        """Integration test to verify Project/Phase columns are populated."""
        # Use real example.gantt data structure
        example_gantt_path = Path("data/example.gantt")
        if not example_gantt_path.exists():
            pytest.skip("example.gantt file not found for integration test")

        output_path = Path("test_output_project_phase.xlsx")

        try:
            # Generate chart using CLI (simulating real usage)
            from src.cli.gantt_cli import GanttCLI

            cli = GanttCLI()
            cli.generate_hierarchical_chart(
                input_file=str(example_gantt_path),
                output_file=str(output_path),
                color_scheme="default",
            )

            assert output_path.exists()

            # Load and verify Project/Phase columns are NOT blank
            wb = openpyxl.load_workbook(output_path)
            ws = wb.active

            # Check that we have proper headers
            assert ws["A4"].value == "Project"
            assert ws["B4"].value == "Phase"

            # Check first task row (should be a leaf task)
            program_value = ws["A5"].value
            project_value = ws["B5"].value

            # These should NOT be None or empty
            assert program_value is not None, "Program column (A) should not be None"
            assert program_value != "", "Program column (A) should not be empty"
            assert project_value is not None, "Project column (B) should not be None"
            assert project_value != "", "Project column (B) should not be empty"

            # Should contain expected program/project names from example.gantt
            assert "Program" in program_value or "Match V4" in program_value
            assert (
                "Project" in project_value
                or "Vector DB" in project_value
                or "Matching" in project_value
            )

        finally:
            if output_path.exists():
                output_path.unlink()

    def test_fix_custom_colors_from_grant_data(self) -> None:
        """Integration test to verify custom colors are applied from grant data."""
        example_gantt_path = Path("data/example.gantt")
        if not example_gantt_path.exists():
            pytest.skip("example.gantt file not found for integration test")

        output_path = Path("test_output_custom_colors.xlsx")

        try:
            from src.cli.gantt_cli import GanttCLI

            cli = GanttCLI()
            cli.generate_hierarchical_chart(
                input_file=str(example_gantt_path),
                output_file=str(output_path),
                color_scheme="default",
            )

            assert output_path.exists()

            # Load and verify timeline bars have custom colors
            wb = openpyxl.load_workbook(output_path)
            ws = wb.active

            # Look for timeline bars (starting from column J)
            timeline_start = 10  # Column J
            task_row = 5  # First task row

            found_custom_color = False

            # Check multiple timeline cells for custom colors
            for col_offset in range(0, 20):  # Check first 20 timeline columns
                col_num = timeline_start + col_offset
                if col_num > ws.max_column:
                    break

                col_letter = get_column_letter(col_num)
                cell = ws[f"{col_letter}{task_row}"]

                if cell.fill and cell.fill.start_color and cell.fill.start_color.rgb:
                    color_rgb = cell.fill.start_color.rgb

                    # Check if it's NOT the old hardcoded color (1C3A6E)
                    if color_rgb != "FF1C3A6E" and color_rgb != "1C3A6E":
                        found_custom_color = True
                        break

            assert (
                found_custom_color
            ), "Should find custom colors instead of hardcoded #1C3A6E"

        finally:
            if output_path.exists():
                output_path.unlink()

    def test_auto_fit_columns_integration(self) -> None:
        """Integration test to verify auto-fit functionality works end-to-end."""
        example_gantt_path = Path("data/example.gantt")
        if not example_gantt_path.exists():
            pytest.skip("example.gantt file not found for integration test")

        output_path = Path("test_output_autofit.xlsx")

        try:
            from src.cli.gantt_cli import GanttCLI

            cli = GanttCLI()
            cli.generate_hierarchical_chart(
                input_file=str(example_gantt_path),
                output_file=str(output_path),
                color_scheme="default",
            )

            assert output_path.exists()

            # Load and verify column widths are auto-fitted
            wb = openpyxl.load_workbook(output_path)
            ws = wb.active

            # Check main data columns have reasonable auto-fit widths
            col_a_width = ws.column_dimensions["A"].width  # Project
            col_b_width = ws.column_dimensions["B"].width  # Phase
            col_c_width = ws.column_dimensions["C"].width  # Task Name
            col_d_width = ws.column_dimensions["D"].width  # Start Date
            col_i_width = ws.column_dimensions["I"].width  # Resources

            # Should have minimum widths as per spec
            assert (
                col_a_width >= 20
            ), f"Project column should be >= 20, got {col_a_width}"
            assert col_b_width >= 15, f"Phase column should be >= 15, got {col_b_width}"
            assert (
                col_c_width >= 25
            ), f"Task Name column should be >= 25, got {col_c_width}"
            assert (
                col_d_width >= 12
            ), f"Start Date column should be >= 12, got {col_d_width}"
            assert (
                col_i_width >= 15
            ), f"Resources column should be >= 15, got {col_i_width}"

            # Should have maximum width constraints
            assert (
                col_a_width <= 40
            ), f"Project column should be <= 40, got {col_a_width}"
            assert col_b_width <= 35, f"Phase column should be <= 35, got {col_b_width}"
            assert (
                col_c_width <= 50
            ), f"Task Name column should be <= 50, got {col_c_width}"

            # Timeline columns should be compact
            timeline_col_j = ws.column_dimensions["J"].width
            if timeline_col_j > 0:  # Only check if timeline column exists
                assert (
                    timeline_col_j <= 4
                ), f"Timeline columns should be compact (<= 4), got {timeline_col_j}"

        finally:
            if output_path.exists():
                output_path.unlink()

    def test_comprehensive_bug_fixes_integration(self) -> None:
        """Test all bug fixes working together with real data."""
        example_gantt_path = Path("data/example.gantt")
        if not example_gantt_path.exists():
            pytest.skip("example.gantt file not found for integration test")

        output_path = Path("test_output_comprehensive.xlsx")

        try:
            from src.cli.gantt_cli import GanttCLI

            cli = GanttCLI()
            cli.generate_hierarchical_chart(
                input_file=str(example_gantt_path),
                output_file=str(output_path),
                color_scheme="default",
            )

            assert output_path.exists()

            # Load and verify all fixes work together
            wb = openpyxl.load_workbook(output_path)
            ws = wb.active

            # 1. Verify proper column structure (headers)
            expected_headers = [
                ("A4", "Project"),
                ("B4", "Phase"),
                ("C4", "Task Name"),
                ("D4", "Start Date"),
                ("E4", "End Date"),
                ("F4", "Duration"),
                ("G4", "Progress"),
                ("H4", "Status"),
                ("I4", "Assigned Resources"),
            ]

            for cell_ref, expected_value in expected_headers:
                actual_value = ws[cell_ref].value
                assert (
                    actual_value == expected_value
                ), f"Header {cell_ref}: expected '{expected_value}', got '{actual_value}'"

            # 2. Verify Project/Phase columns are populated (NOT blank)
            first_task_program = ws["A5"].value
            first_task_project = ws["B5"].value
            assert (
                first_task_program and first_task_program.strip()
            ), "Program column should not be blank"
            assert (
                first_task_project and first_task_project.strip()
            ), "Project column should not be blank"

            # 3. Verify task data is fully populated
            task_name = ws["C5"].value
            start_date = ws["D5"].value
            end_date = ws["E5"].value
            duration = ws["F5"].value
            progress = ws["G5"].value
            status = ws["H5"].value

            assert task_name, "Task name should be populated"
            assert start_date, "Start date should be populated"
            assert end_date, "End date should be populated"
            assert duration, "Duration should be populated"
            assert progress is not None, "Progress should be populated"
            assert status, "Status should be populated"

            # 4. Verify auto-fit is applied (reasonable column widths)
            assert ws.column_dimensions["A"].width >= 20  # Auto-fit minimum
            assert ws.column_dimensions["C"].width >= 25  # Task name minimum

            # 5. Verify timeline bars exist and have colors
            timeline_bars_found = False
            for col_num in range(10, 20):  # Check first several timeline columns
                col_letter = get_column_letter(col_num)
                cell = ws[f"{col_letter}5"]  # First task row
                if cell.fill and cell.fill.start_color and cell.fill.start_color.rgb:
                    timeline_bars_found = True
                    break

            assert timeline_bars_found, "Should have colored timeline bars"

            # 6. Verify Excel structure integrity
            assert ws.max_row >= 5, "Should have at least header and one task row"
            assert ws.max_column >= 10, "Should have data columns and timeline columns"

        finally:
            if output_path.exists():
                output_path.unlink()

    def test_hierarchical_structure_preserved(self) -> None:
        """Test that hierarchical relationships are preserved in the output."""
        example_gantt_path = Path("data/example.gantt")
        if not example_gantt_path.exists():
            pytest.skip("example.gantt file not found for integration test")

        output_path = Path("test_output_hierarchy.xlsx")

        try:
            from src.cli.gantt_cli import GanttCLI

            cli = GanttCLI()
            cli.generate_hierarchical_chart(
                input_file=str(example_gantt_path),
                output_file=str(output_path),
                color_scheme="default",
            )

            assert output_path.exists()

            # Load and verify hierarchical structure
            wb = openpyxl.load_workbook(output_path)
            ws = wb.active

            # Check that we have multiple task rows (leaf tasks from hierarchy)
            task_rows = []
            for row in range(5, ws.max_row + 1):  # Start from first task row
                task_name = ws.cell(row=row, column=3).value  # Column C
                if task_name:
                    task_rows.append((row, task_name))

            assert len(task_rows) >= 2, "Should have multiple leaf tasks"

            # Verify that tasks have proper Program/Project labels
            for row_num, task_name in task_rows:
                program = ws.cell(row=row_num, column=1).value  # Column A
                project = ws.cell(row=row_num, column=2).value  # Column B

                assert (
                    program
                ), f"Row {row_num} ('{task_name}') should have Program label"
                assert (
                    project
                ), f"Row {row_num} ('{task_name}') should have Project label"

                # Labels should be meaningful (not just task IDs)
                assert (
                    len(program) > 5
                ), f"Program name should be descriptive: '{program}'"
                assert (
                    len(project) > 5
                ), f"Project name should be descriptive: '{project}'"

        finally:
            if output_path.exists():
                output_path.unlink()


class TestRegressionPrevention:
    """Tests to prevent regression of the original functionality."""

    def test_basic_excel_generation_still_works(self) -> None:
        """Test that basic Excel generation functionality is not broken."""
        writer = HierarchicalExcelGanttWriter()

        # Create simple task structure
        task = ProcessedTask(
            id="simple-task",
            name="Simple Task",
            description=None,
            timeline=Timeline(start_date=date(2025, 1, 1), end_date=date(2025, 1, 15)),
            status="not_started",
            priority="medium",
            progress_percent=0,
            hierarchy_level=2,
        )

        resources = [ProcessedResource(id="dev", name="Developer")]
        project_timeline = Timeline(
            start_date=date(2025, 1, 1), end_date=date(2025, 1, 31)
        )
        temp_path = Path("temp_regression_test.xlsx")

        try:
            writer.write_gantt_chart(
                tasks=[task],
                resources=resources,
                project_timeline=project_timeline,
                output_path=temp_path,
                project_name="Regression Test",
            )

            assert temp_path.exists()

            # Basic validation
            wb = openpyxl.load_workbook(temp_path)
            ws = wb.active

            # Should still have project title
            assert "Regression Test" in str(ws["A1"].value)

            # Should still have task data
            assert ws["C5"].value == "Simple Task"  # Task name in column C

        finally:
            if temp_path.exists():
                temp_path.unlink()

    def test_color_scheme_selection_works(self) -> None:
        """Test that different color schemes still work."""
        # Test with high contrast color scheme
        writer = HierarchicalExcelGanttWriter(color_scheme=ColorScheme.HIGH_CONTRAST)

        assert writer.color_scheme == ColorScheme.HIGH_CONTRAST

        # Should initialize without errors
        assert writer.hierarchical_layout_calculator is not None

    def test_excel_groups_functionality_preserved(self) -> None:
        """Test that Excel outline groups functionality is preserved."""
        writer = HierarchicalExcelGanttWriter(enable_excel_groups=True)

        # Create worksheet
        wb = openpyxl.Workbook()
        ws = wb.active

        # Should work without errors (basic smoke test)
        from src.chart_generation.domain.hierarchical_layout import GroupRegion

        groups = [GroupRegion(parent_task_id="test", start_row=1, end_row=3, level=1)]

        # Should execute without exception
        writer._create_excel_outline_groups(ws, groups, start_row_offset=5)

        # Basic assertion
        assert True  # Method completed successfully
