"""
Hierarchical Excel Gantt writer for enhanced visual hierarchy.

This module provides Excel export functionality with hierarchical indentation,
progressive font sizing, background color alternation, and collapsible groups.
"""

from datetime import date
from pathlib import Path
from typing import List, Optional

import openpyxl
from loguru import logger
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from ..chart_generation.domain.hierarchical_layout import (
    GroupRegion,
    HierarchicalLayout,
    HierarchicalLayoutCalculator,
    HierarchicalTaskLayout,
)
from ..chart_generation.domain.visual_elements import Color, ColorScheme
from ..data_processing.domain.entities import ProcessedResource, ProcessedTask, Timeline
from .excel_gantt_writer import ExcelGanttWriter


class HierarchicalExcelGanttWriter(ExcelGanttWriter):
    """
    Excel Gantt chart writer with hierarchical visualization capabilities.

    Extends the base ExcelGanttWriter to provide enhanced visual hierarchy through
    indentation, color coding, font scaling, and Excel outline groups.
    """

    def __init__(
        self,
        color_scheme: ColorScheme = ColorScheme.DEFAULT,
        enable_excel_groups: bool = True,
        indentation_character: str = "  ",
    ) -> None:
        """
        Initialize hierarchical Excel Gantt writer.

        Args:
            color_scheme: Color scheme for the chart
            enable_excel_groups: Whether to create Excel outline groups
            indentation_character: Character(s) to use for text indentation
        """
        super().__init__(color_scheme)
        self.hierarchical_layout_calculator = HierarchicalLayoutCalculator()
        self.enable_excel_groups = enable_excel_groups
        self.indentation_character = indentation_character

        logger.info(
            f"Initialized hierarchical Excel writer (groups: {enable_excel_groups}, indent: '{indentation_character}')"
        )

    def write_gantt_chart(
        self,
        tasks: List[ProcessedTask],
        resources: List[ProcessedResource],
        project_timeline: Timeline,
        output_path: Path,
        project_name: str = "Hierarchical Gantt Chart",
    ) -> None:
        """
        Write hierarchical Gantt chart to Excel file.

        Args:
            tasks: List of processed tasks with hierarchy information
            resources: List of processed resources
            project_timeline: Project timeline
            output_path: Path for output Excel file
            project_name: Name of the project for the chart title
        """
        logger.info(f"Writing hierarchical Gantt chart to {output_path}")

        # Calculate hierarchical layout
        hierarchical_layout = (
            self.hierarchical_layout_calculator.calculate_hierarchical_layout(tasks)
        )

        # Create new workbook
        wb = Workbook()
        ws = wb.active
        ws.title = "Hierarchical Gantt Chart"

        # Write chart components
        self._write_chart_headers(ws, project_name, project_timeline)
        self._write_hierarchical_task_rows(ws, hierarchical_layout, project_timeline)
        self._apply_hierarchical_formatting(ws, hierarchical_layout)

        # Create Excel outline groups if enabled
        if self.enable_excel_groups:
            self._create_excel_outline_groups(
                ws, hierarchical_layout.group_regions, start_row_offset=5
            )

        # Save workbook
        wb.save(output_path)
        logger.info(f"Successfully saved hierarchical Gantt chart to {output_path}")

    def _write_hierarchical_task_rows(
        self,
        worksheet: Worksheet,
        layout: HierarchicalLayout,
        project_timeline: Timeline,
    ) -> None:
        """Write task rows with hierarchical formatting."""
        start_row = 5  # Start after headers

        for i, task_layout in enumerate(layout.task_layouts):
            row_num = start_row + i

            # Write task information with indentation
            indented_name = self._calculate_indented_task_name(
                task_layout.task_name, task_layout.hierarchy_level
            )
            worksheet.cell(row=row_num, column=1, value=indented_name)

            # Write other task data (reuse parent class logic for timeline data)
            # This is a simplified version - in full implementation would integrate with timeline bars

            # Apply hierarchical formatting to this row
            self._apply_hierarchical_row_formatting(worksheet, task_layout, row_num)

        logger.debug(f"Wrote {len(layout.task_layouts)} hierarchical task rows")

    def _calculate_indented_task_name(self, task_name: str, level: int) -> str:
        """
        Calculate indented task name for hierarchical display.

        Args:
            task_name: Original task name
            level: Hierarchy level (0 = no indentation)

        Returns:
            Task name with appropriate indentation
        """
        if level <= 0:
            return task_name

        # Limit maximum indentation for readability
        effective_level = min(level, 10)  # Max 10 levels of indentation
        indentation = self.indentation_character * effective_level

        return f"{indentation}{task_name}"

    def _apply_hierarchical_row_formatting(
        self, worksheet: Worksheet, layout: HierarchicalTaskLayout, row_num: int
    ) -> None:
        """
        Apply hierarchical formatting to a specific row.

        Args:
            worksheet: Excel worksheet
            layout: Hierarchical task layout information
            row_num: Row number to format
        """
        # Apply formatting to task name column (Column A)
        task_name_cell = worksheet.cell(row=row_num, column=1)

        # Set font properties
        task_name_cell.font = Font(
            size=layout.font_size, bold=(layout.font_weight == "bold"), name="Calibri"
        )

        # Set background color
        excel_color = self._color_to_excel_format(layout.background_color)
        task_name_cell.fill = PatternFill(
            start_color=excel_color, end_color=excel_color, fill_type="solid"
        )

        # Apply border
        task_name_cell.border = Border(
            left=Side(border_style="thin"),
            right=Side(border_style="thin"),
            top=Side(border_style="thin"),
            bottom=Side(border_style="thin"),
        )

        # Apply alignment
        task_name_cell.alignment = Alignment(horizontal="left", vertical="center")

        # Extend formatting to other columns in the row (basic data columns)
        for col in range(2, 7):  # Columns B through F
            cell = worksheet.cell(row=row_num, column=col)
            cell.fill = PatternFill(
                start_color=excel_color, end_color=excel_color, fill_type="solid"
            )
            cell.border = Border(
                left=Side(border_style="thin"),
                right=Side(border_style="thin"),
                top=Side(border_style="thin"),
                bottom=Side(border_style="thin"),
            )

    def _color_to_excel_format(self, color: Color) -> str:
        """
        Convert Color object to Excel color format.

        Args:
            color: Color object to convert

        Returns:
            Color in Excel hex format
        """
        # Remove the '#' prefix if present and return hex color
        hex_color = color.to_hex().lstrip("#")
        return hex_color

    def _apply_hierarchical_formatting(
        self, worksheet: Worksheet, layout: HierarchicalLayout
    ) -> None:
        """Apply overall hierarchical formatting to the worksheet."""
        # Set column widths to accommodate indentation
        worksheet.column_dimensions["A"].width = 35  # Wider for indented text
        worksheet.column_dimensions["B"].width = 12
        worksheet.column_dimensions["C"].width = 12
        worksheet.column_dimensions["D"].width = 10
        worksheet.column_dimensions["E"].width = 10
        worksheet.column_dimensions["F"].width = 12

        # Set row heights for better readability
        start_row = 5
        for i, task_layout in enumerate(layout.task_layouts):
            row_num = start_row + i
            worksheet.row_dimensions[row_num].height = 22

        # Freeze panes to keep headers visible
        worksheet.freeze_panes = "A5"

        logger.debug(f"Applied hierarchical formatting to worksheet")

    def _create_excel_outline_groups(
        self,
        worksheet: Worksheet,
        group_regions: List[GroupRegion],
        start_row_offset: int = 5,
    ) -> None:
        """
        Create Excel outline groups for hierarchical structure.

        Args:
            worksheet: Excel worksheet
            group_regions: List of group regions to create
            start_row_offset: Offset to add to row numbers
        """
        if not self.enable_excel_groups:
            return

        try:
            for group in group_regions:
                # Calculate actual Excel row numbers
                start_row = group.start_row + start_row_offset
                end_row = group.end_row + start_row_offset

                # Create outline group
                # Note: openpyxl outline groups may need specific implementation
                # This is a placeholder that can be enhanced based on openpyxl capabilities

                # Group rows (this is a basic implementation)
                for row_num in range(start_row, end_row + 1):
                    row_dim = worksheet.row_dimensions[row_num]
                    row_dim.outline_level = group.level

                logger.debug(
                    f"Created outline group for parent {group.parent_task_id} (rows {start_row}-{end_row}, level {group.level})"
                )

        except Exception as e:
            logger.warning(f"Failed to create Excel outline groups: {e}")
            # Continue without groups rather than failing


# Export the hierarchical writer class
__all__ = [
    "HierarchicalExcelGanttWriter",
]
