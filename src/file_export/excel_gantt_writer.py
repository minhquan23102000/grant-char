"""
Excel Gantt chart writer.

This module provides functionality to export Gantt charts to Excel format
with proper formatting and visual elements.
"""

from datetime import date, datetime
from pathlib import Path
from typing import Optional

import openpyxl
from loguru import logger
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from ..chart_generation.domain.chart_layout import GanttChartLayoutCalculator, TimeUnit
from ..chart_generation.domain.visual_elements import ChartColorPalette, ColorScheme
from ..data_processing.domain.entities import ProcessedResource, ProcessedTask, Timeline


class ExcelGanttWriter:
    """
    Excel Gantt chart writer that creates formatted Excel files.

    Combines chart generation and file export functionality to create
    complete Excel Gantt charts from processed project data.
    """

    def __init__(self, color_scheme: ColorScheme = ColorScheme.DEFAULT, timeline_unit: str = "day"):
        """
        Initialize Excel Gantt writer.

        Args:
            color_scheme: Color scheme to use for the chart
            timeline_unit: Timeline unit for display ('day', 'week', 'half-sprint')
        """
        self.color_scheme = color_scheme
        self.color_palette = ChartColorPalette.create_scheme(color_scheme)
        self.layout_calculator = GanttChartLayoutCalculator()
        self.timeline_unit = timeline_unit

        logger.info(f"Initialized Excel Gantt writer with {color_scheme} color scheme and {timeline_unit} timeline unit")

    def write_gantt_chart(
        self,
        tasks: list[ProcessedTask],
        resources: list[ProcessedResource],
        project_timeline: Timeline,
        output_path: Path,
        project_name: str = "Gantt Chart",
    ) -> None:
        """
        Write Gantt chart to Excel file.

        Args:
            tasks: List of processed tasks
            resources: List of processed resources
            project_timeline: Project timeline
            output_path: Path for output Excel file
            project_name: Name of the project for the chart title
        """
        logger.info(f"Writing Gantt chart to {output_path}")

        # Create new workbook
        wb = Workbook()
        ws = wb.active
        ws.title = "Gantt Chart"

        # Convert string timeline unit to TimeUnit enum
        time_unit_mapping = {
            "day": TimeUnit.DAY,
            "week": TimeUnit.WEEK,
            "half_sprint": TimeUnit.HALF_SPRINT,
        }
        time_unit_enum = time_unit_mapping.get(self.timeline_unit, TimeUnit.DAY)
        
        # Calculate layout
        dimensions, task_layouts, timeline_scale = (
            self.layout_calculator.calculate_layout(
                tasks=tasks,
                resources=resources,
                timeline=project_timeline,
                time_unit=time_unit_enum,
            )
        )

        # Write chart to worksheet
        self._write_chart_headers(ws, project_name, project_timeline)
        self._write_timeline_header(ws, timeline_scale)
        self._write_task_rows(ws, tasks, timeline_scale, project_timeline)
        self._apply_formatting(ws, len(tasks))

        # Save workbook
        wb.save(output_path)
        logger.info(f"Successfully saved Gantt chart to {output_path}")

    def _write_chart_headers(
        self, worksheet, project_name: str, timeline: Timeline
    ) -> None:
        """Write chart title and project information."""
        # Project title
        worksheet["A1"] = project_name
        worksheet["A1"].font = Font(size=16, bold=True)
        worksheet["A1"].alignment = Alignment(horizontal="center")

        # Project timeline info
        worksheet["A2"] = (
            f"Project Timeline: {timeline.start_date} to {timeline.end_date}"
        )
        worksheet["A2"].font = Font(size=12)

        # Column headers
        worksheet["A4"] = "Task Name"
        worksheet["B4"] = "Start Date"
        worksheet["C4"] = "End Date"
        worksheet["D4"] = "Duration"
        worksheet["E4"] = "Progress"
        worksheet["F4"] = "Status"

        # Make headers bold
        for col in ["A4", "B4", "C4", "D4", "E4", "F4"]:
            worksheet[col].font = Font(bold=True)
            worksheet[col].alignment = Alignment(horizontal="center")

    def _write_timeline_header(self, worksheet, timeline_scale) -> None:
        """Write timeline dates across the top."""
        # Start timeline from column G (column 7)
        start_col = 7

        # Add dates for each day in the timeline
        current_date = timeline_scale.start_date
        col_num = start_col

        from datetime import timedelta

        while current_date <= timeline_scale.end_date:
            col_letter = get_column_letter(col_num)
            worksheet[f"{col_letter}3"] = current_date.strftime("%m/%d")
            worksheet[f"{col_letter}3"].font = Font(size=8)
            worksheet[f"{col_letter}3"].alignment = Alignment(
                horizontal="center", text_rotation=45
            )

            current_date += timedelta(days=1)
            col_num += 1

    def _write_task_rows(
        self,
        worksheet,
        tasks: list[ProcessedTask],
        timeline_scale,
        project_timeline: Timeline,
    ) -> None:
        """Write task information and visual bars."""
        start_row = 5
        start_col = 7  # Column G

        for i, task in enumerate(tasks):
            row = start_row + i

            # Task information columns
            worksheet[f"A{row}"] = task.name
            worksheet[f"B{row}"] = task.timeline.start_date
            worksheet[f"C{row}"] = task.timeline.end_date
            worksheet[f"D{row}"] = f"{task.duration_days} days"
            worksheet[f"E{row}"] = f"{task.progress_percent}%"
            worksheet[f"F{row}"] = task.status.replace("_", " ").title()

            # Calculate task bar position and length
            start_day = (task.timeline.start_date - project_timeline.start_date).days
            duration = task.duration_days

            # Fill cells for task duration
            for day in range(duration):
                col_num = start_col + start_day + day
                if col_num <= worksheet.max_column + 50:  # Reasonable limit
                    col_letter = get_column_letter(col_num)
                    cell = worksheet[f"{col_letter}{row}"]

                    # Choose color based on task status
                    if task.is_critical_path:
                        fill_color = "E74C3C"  # Red for critical
                    elif task.is_overdue:
                        fill_color = "F39C12"  # Orange for overdue
                    elif task.is_completed:
                        fill_color = "27AE60"  # Green for completed
                    else:
                        fill_color = "4A90E2"  # Blue for normal

                    cell.fill = PatternFill(
                        start_color=fill_color, end_color=fill_color, fill_type="solid"
                    )

                    # Add border
                    cell.border = Border(
                        left=Side(border_style="thin"),
                        right=Side(border_style="thin"),
                        top=Side(border_style="thin"),
                        bottom=Side(border_style="thin"),
                    )

            # Add progress indicator if task has progress
            if task.progress_percent > 0:
                progress_days = int(duration * task.progress_percent / 100)
                for day in range(progress_days):
                    col_num = start_col + start_day + day
                    if col_num <= worksheet.max_column + 50:
                        col_letter = get_column_letter(col_num)
                        cell = worksheet[f"{col_letter}{row}"]
                        # Make progress cells darker
                        current_fill = cell.fill
                        if current_fill and current_fill.start_color:
                            # Darken the existing color for progress
                            cell.fill = PatternFill(
                                start_color="2E5F8A",
                                end_color="2E5F8A",
                                fill_type="solid",
                            )

    def _apply_formatting(self, worksheet, num_tasks: int) -> None:
        """Apply general formatting to the worksheet."""
        # Set column widths
        worksheet.column_dimensions["A"].width = 25
        worksheet.column_dimensions["B"].width = 12
        worksheet.column_dimensions["C"].width = 12
        worksheet.column_dimensions["D"].width = 10
        worksheet.column_dimensions["E"].width = 10
        worksheet.column_dimensions["F"].width = 12

        # Set row heights for better visibility
        for row in range(5, 5 + num_tasks):
            worksheet.row_dimensions[row].height = 20

        # Freeze panes to keep headers visible
        worksheet.freeze_panes = "G5"

        # Add borders to main data area
        thin_border = Border(
            left=Side(border_style="thin"),
            right=Side(border_style="thin"),
            top=Side(border_style="thin"),
            bottom=Side(border_style="thin"),
        )

        for row in range(4, 5 + num_tasks):
            for col in range(1, 7):
                col_letter = get_column_letter(col)
                worksheet[f"{col_letter}{row}"].border = thin_border


# Export the writer class
__all__ = [
    "ExcelGanttWriter",
]
