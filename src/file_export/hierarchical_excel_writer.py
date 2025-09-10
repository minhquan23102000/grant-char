"""
Hierarchical Excel Gantt writer for enhanced visual hierarchy.

This module provides Excel export functionality with hierarchical indentation,
progressive font sizing, background color alternation, and collapsible groups.
"""

from datetime import date, datetime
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
from ..data_processing.domain.timeline_calculator import TimelineCalculator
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
        disable_sorting: bool = False,
        enable_merged_cells: bool = False,
        timeline_unit: str = "day",
        sprint_length_weeks: int = 2,
    ) -> None:
        """
        Initialize hierarchical Excel Gantt writer.

        Args:
            color_scheme: Color scheme for the chart
            enable_excel_groups: Whether to create Excel outline groups
            indentation_character: Character(s) to use for text indentation
            disable_sorting: Whether to disable task sorting (preserve original order)
            enable_merged_cells: Whether to merge adjacent cells in Project/Phase columns
            timeline_unit: Timeline unit for display ('day', 'week', 'half-sprint')
            sprint_length_weeks: Sprint length in weeks for half-sprint calculations
        """
        super().__init__(color_scheme)
        self.hierarchical_layout_calculator = HierarchicalLayoutCalculator()
        self.enable_excel_groups = enable_excel_groups
        self.indentation_character = indentation_character
        self.disable_sorting = disable_sorting
        self.enable_merged_cells = enable_merged_cells
        self.timeline_unit = timeline_unit
        self.sprint_length_weeks = sprint_length_weeks
        self._timeline_start_column = 10  # Column J (1-indexed)

        logger.info(
            f"Initialized hierarchical Excel writer (groups: {enable_excel_groups}, indent: '{indentation_character}', sort: {not disable_sorting}, merge: {enable_merged_cells}, unit: {timeline_unit})"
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
        self._write_hierarchical_task_rows_with_tasks(
            ws, tasks, resources, hierarchical_layout, project_timeline
        )
        self._apply_hierarchical_formatting(ws, hierarchical_layout)

        # Create Excel outline groups if enabled
        if self.enable_excel_groups:
            self._create_excel_outline_groups(
                ws, hierarchical_layout.group_regions, start_row_offset=5
            )

        # Save workbook
        wb.save(output_path)
        logger.info(f"Successfully saved hierarchical Gantt chart to {output_path}")

    def _write_chart_headers(
        self, worksheet: Worksheet, project_name: str, timeline: Timeline
    ) -> None:
        """Write hierarchical chart title and column headers."""
        # Project title
        worksheet["A1"] = project_name
        worksheet["A1"].font = Font(size=16, bold=True)
        worksheet["A1"].alignment = Alignment(horizontal="center")

        # Project timeline info
        worksheet["A2"] = (
            f"Project Timeline: {timeline.start_date} to {timeline.end_date}"
        )
        worksheet["A2"].font = Font(size=12)

        # Hierarchical column headers
        worksheet["A4"] = "Project"
        worksheet["B4"] = "Phase"
        worksheet["C4"] = "Task Name"
        worksheet["D4"] = "Start Date"
        worksheet["E4"] = "End Date"
        worksheet["F4"] = "Duration"
        worksheet["G4"] = "Progress"
        worksheet["H4"] = "Status"
        worksheet["I4"] = "Assigned Resources"

        # Make headers bold and centered
        for col in ["A4", "B4", "C4", "D4", "E4", "F4", "G4", "H4", "I4"]:
            worksheet[col].font = Font(bold=True)
            worksheet[col].alignment = Alignment(horizontal="center")

        # Write timeline headers starting from column J
        self._write_timeline_header(worksheet, timeline)

    def _write_timeline_header(self, worksheet: Worksheet, timeline: Timeline) -> None:
        """Write timeline dates across the top starting from column J."""
        from datetime import timedelta

        # Start timeline from column J (column 10)
        start_col = self._timeline_start_column

        if self.timeline_unit == "half_sprint":
            # Use TimelineCalculator for half-sprint headers
            timeline_calc = TimelineCalculator(self.sprint_length_weeks)
            headers = timeline_calc.generate_timeline_headers(
                timeline.start_date, timeline.end_date
            )
            
            for col_num, header in enumerate(headers, start=start_col):
                col_letter = get_column_letter(col_num)
                worksheet[f"{col_letter}3"] = header.label
                worksheet[f"{col_letter}3"].font = Font(size=8, bold=True)
                worksheet[f"{col_letter}3"].alignment = Alignment(
                    horizontal="center"
                )
        elif self.timeline_unit == "week":
            # Weekly timeline headers
            current_date = timeline.start_date
            col_num = start_col
            
            while current_date <= timeline.end_date:
                col_letter = get_column_letter(col_num)
                # Week format: "Wk 1" or date range
                week_end = min(current_date + timedelta(days=6), timeline.end_date)
                worksheet[f"{col_letter}3"] = f"{current_date.strftime('%m/%d')}-{week_end.strftime('%m/%d')}"
                worksheet[f"{col_letter}3"].font = Font(size=8)
                worksheet[f"{col_letter}3"].alignment = Alignment(
                    horizontal="center", text_rotation=45
                )
                
                current_date += timedelta(days=7)
                col_num += 1
        else:
            # Daily timeline headers (default)
            current_date = timeline.start_date
            col_num = start_col

            while current_date <= timeline.end_date:
                col_letter = get_column_letter(col_num)
                worksheet[f"{col_letter}3"] = current_date.strftime("%m/%d")
                worksheet[f"{col_letter}3"].font = Font(size=8)
                worksheet[f"{col_letter}3"].alignment = Alignment(
                    horizontal="center", text_rotation=45
                )

                current_date += timedelta(days=1)
                col_num += 1

    def _sort_tasks_by_hierarchy(
        self, tasks: List[ProcessedTask]
    ) -> List[ProcessedTask]:
        """Sort tasks by hierarchical structure: Program > Project > Phase > Task.

        Args:
            tasks: List of processed tasks with hierarchy information

        Returns:
            List of tasks sorted by hierarchical structure (or original order if sorting disabled)
        """
        # If sorting is disabled, return tasks in original order but still populate hierarchy labels
        if self.disable_sorting:
            logger.debug(f"Sorting disabled, preserving original order of {len(tasks)} tasks")
            return tasks
        # Group by hierarchy levels
        programs = [t for t in tasks if t.hierarchy_level == 0]  # Programs
        projects = [t for t in tasks if t.hierarchy_level == 1]  # Projects
        phases = [t for t in tasks if t.hierarchy_level == 2]  # Tasks/Phases

        sorted_tasks: List[ProcessedTask] = []

        # Sort within each level by start time for chronological ordering
        programs.sort(key=lambda t: t.timeline.start_date)
        projects.sort(key=lambda t: t.timeline.start_date)
        phases.sort(key=lambda t: t.timeline.start_date)

        for program in programs:
            sorted_tasks.append(program)

            # Find projects under this program, sorted by start time
            program_projects = [p for p in projects if p.parent_task_id == program.id]
            program_projects.sort(key=lambda t: t.timeline.start_date)

            for project in program_projects:
                sorted_tasks.append(project)

                # Find phases/tasks under this project, sorted by start time
                project_phases = [
                    ph for ph in phases if ph.parent_task_id == project.id
                ]
                project_phases.sort(key=lambda t: t.timeline.start_date)
                sorted_tasks.extend(project_phases)

        # Handle orphaned tasks (those without proper parent relationships)
        added_task_ids = {t.id for t in sorted_tasks}
        orphaned_tasks = [t for t in tasks if t.id not in added_task_ids]
        if orphaned_tasks:
            logger.warning(
                f"Found {len(orphaned_tasks)} orphaned tasks without proper hierarchy"
            )
            sorted_tasks.extend(orphaned_tasks)

        logger.debug(f"Sorted {len(tasks)} tasks into hierarchical order")
        return sorted_tasks

    def _write_hierarchical_task_rows_with_tasks(
        self,
        worksheet: Worksheet,
        tasks: List[ProcessedTask],
        resources: List[ProcessedResource],
        layout: HierarchicalLayout,
        project_timeline: Timeline,
    ) -> None:
        """Write task rows with hierarchical formatting using original task data.

        Only leaf tasks (level >= 2) are rendered in the Task Name column (C).
        Project (level 1) and Program (level 0) are shown via merged cells in
        columns A and B respectively.
        """
        start_row = 5  # Start after headers

        # Prepare resource lookup for role/name mapping
        resource_map = {r.id: r for r in resources}

        # Sort tasks by hierarchy and filter to leaf tasks (level >= 2)
        sorted_tasks = self._sort_tasks_by_hierarchy(tasks)
        leaf_tasks = [t for t in sorted_tasks if getattr(t, "hierarchy_level", 0) >= 2]

        # Helper to find ancestor by target level
        def get_ancestor(task: ProcessedTask, level: int) -> Optional[ProcessedTask]:
            if getattr(task, "hierarchy_level", 0) <= level:
                return task if getattr(task, "hierarchy_level", 0) == level else None
            parent_id = getattr(task, "parent_task_id", None)
            current_parent = next((p for p in sorted_tasks if p.id == parent_id), None)
            while (
                current_parent is not None
                and getattr(current_parent, "hierarchy_level", 0) > level
            ):
                parent_id = current_parent.parent_task_id
                current_parent = next(
                    (p for p in sorted_tasks if p.id == parent_id), None
                )
            if (
                current_parent is not None
                and getattr(current_parent, "hierarchy_level", 0) == level
            ):
                return current_parent
            return None

        # Write data rows for leaf tasks only
        for i, task in enumerate(leaf_tasks):
            row_num = start_row + i

            # Column C: Task Name (no project/phase rows here)
            worksheet.cell(row=row_num, column=3, value=task.name)

            # Columns D..I: Data fields
            worksheet.cell(
                row=row_num, column=4, value=task.timeline.start_date
            )  # Start Date
            worksheet.cell(
                row=row_num, column=5, value=task.timeline.end_date
            )  # End Date
            worksheet.cell(
                row=row_num, column=6, value=f"{task.duration_days} days"
            )  # Duration
            worksheet.cell(
                row=row_num, column=7, value=f"{task.progress_percent}%"
            )  # Progress
            worksheet.cell(
                row=row_num, column=8, value=task.status.replace("_", " ").title()
            )  # Status

            # Column I: Assigned Resources (show roles if available else names)
            roles_or_names = []
            for rid in getattr(task, "assigned_resources", []):
                res = resource_map.get(rid)
                if res is None:
                    roles_or_names.append(rid)
                else:
                    roles_or_names.append(res.name or res.role)
            worksheet.cell(
                row=row_num, column=9, value=", ".join([r for r in roles_or_names if r])
            )

        # Draw timeline bars for leaf tasks only
        self._write_timeline_bars(worksheet, leaf_tasks, project_timeline)

        if self.enable_merged_cells:
            # Use merged cells in columns A (Program) and B (Project)
            self._merge_project_phase_columns(
                worksheet=worksheet,
                leaf_tasks=leaf_tasks,
                all_tasks=sorted_tasks,
                start_row=start_row,
            )
        else:
            # Write repeated labels on each row (no merges)
            self._write_project_phase_labels(
                worksheet=worksheet,
                leaf_tasks=leaf_tasks,
                all_tasks=sorted_tasks,
                start_row=start_row,
            )

        # Apply hierarchical formatting to the rows we actually wrote
        self._apply_hierarchical_task_formatting(worksheet, leaf_tasks, layout)

        logger.debug(
            f"Wrote {len(leaf_tasks)} hierarchical task rows with complete data"
        )

    def _write_hierarchical_task_rows(
        self,
        worksheet: Worksheet,
        layout: HierarchicalLayout,
        project_timeline: Timeline,
    ) -> None:
        """Write task rows with hierarchical formatting and complete data population."""
        start_row = 5  # Start after headers

        # Extract actual tasks from layout and sort hierarchically
        tasks = [
            task_layout.task
            for task_layout in layout.task_layouts
            if hasattr(task_layout, "task")
        ]
        if not tasks:
            # Fallback: create tasks from layout if not available
            logger.warning("Tasks not available in layout, using layout data only")
            self._write_layout_based_rows(worksheet, layout, project_timeline)
            return

        # Sort tasks by hierarchy
        sorted_tasks = self._sort_tasks_by_hierarchy(tasks)

        # Write data for each task
        for i, task in enumerate(sorted_tasks):
            row_num = start_row + i

            # Task data columns C through I (task name in column C)
            indented_name = self._calculate_indented_task_name(
                task.name, task.hierarchy_level
            )
            worksheet.cell(
                row=row_num, column=3, value=indented_name
            )  # Task Name (Column C)
            worksheet.cell(
                row=row_num, column=4, value=task.timeline.start_date
            )  # Start Date
            worksheet.cell(
                row=row_num, column=5, value=task.timeline.end_date
            )  # End Date
            worksheet.cell(
                row=row_num, column=6, value=f"{task.duration_days} days"
            )  # Duration
            worksheet.cell(
                row=row_num, column=7, value=f"{task.progress_percent}%"
            )  # Progress
            worksheet.cell(
                row=row_num, column=8, value=task.status.replace("_", " ").title()
            )  # Status
            worksheet.cell(
                row=row_num, column=9, value=", ".join(task.assigned_resources)
            )  # Resources

        # Draw timeline bars starting from column J
        self._write_timeline_bars(worksheet, sorted_tasks, project_timeline)

        # Merge or write labels based on option
        if self.enable_merged_cells:
            # This path is legacy; for layout-based writing we can skip for now
            pass
        else:
            # No-op here; layout path not used in current flow
            pass

        # Apply hierarchical formatting
        self._apply_hierarchical_task_formatting(worksheet, sorted_tasks, layout)

        logger.debug(
            f"Wrote {len(sorted_tasks)} hierarchical task rows with complete data"
        )

    def _write_layout_based_rows(
        self,
        worksheet: Worksheet,
        layout: HierarchicalLayout,
        project_timeline: Timeline,
    ) -> None:
        """Fallback method to write rows based on layout when tasks are not available."""
        start_row = 5

        for i, task_layout in enumerate(layout.task_layouts):
            row_num = start_row + i

            # Write task information with indentation in column C
            indented_name = self._calculate_indented_task_name(
                task_layout.task_name, task_layout.hierarchy_level
            )
            worksheet.cell(row=row_num, column=3, value=indented_name)

            # Apply hierarchical formatting to this row
            self._apply_hierarchical_row_formatting(worksheet, task_layout, row_num)

    def _write_timeline_bars(
        self,
        worksheet: Worksheet,
        tasks: List[ProcessedTask],
        project_timeline: Timeline,
    ) -> None:
        """Write timeline bars for tasks starting from column J using custom colors."""
        start_row = 5
        start_col = self._timeline_start_column  # Column J

        for i, task in enumerate(tasks):
            row = start_row + i

            # Calculate task bar position and length based on timeline unit
            if self.timeline_unit == "half_sprint":
                timeline_calc = TimelineCalculator(self.sprint_length_weeks)
                start_position, end_position = timeline_calc.calculate_task_position(
                    task.timeline.start_date, task.timeline.end_date, project_timeline.start_date
                )
                duration_units = end_position - start_position + 1
                start_offset = start_position
            elif self.timeline_unit == "week":
                # Calculate weekly positions
                start_week = (task.timeline.start_date - project_timeline.start_date).days // 7
                end_week = (task.timeline.end_date - project_timeline.start_date).days // 7
                duration_units = end_week - start_week + 1
                start_offset = start_week
            else:
                # Daily positioning (default)
                start_offset = (task.timeline.start_date - project_timeline.start_date).days
                duration_units = task.duration_days

            # Determine base fill color with priority: custom > status > hierarchy
            base_fill_color = self._get_task_color(task)

            # Fill cells for task duration
            for unit in range(duration_units):
                col_num = start_col + start_offset + unit
                if col_num <= worksheet.max_column + 100:  # Reasonable limit
                    col_letter = get_column_letter(col_num)
                    cell = worksheet[f"{col_letter}{row}"]

                    cell.fill = PatternFill(
                        start_color=base_fill_color,
                        end_color=base_fill_color,
                        fill_type="solid",
                    )

                    # Add border for better visibility
                    cell.border = Border(
                        left=Side(border_style="thin"),
                        right=Side(border_style="thin"),
                        top=Side(border_style="thin"),
                        bottom=Side(border_style="thin"),
                    )

            # Add progress overlay if task has progress
            if task.progress_percent > 0:
                progress_units = int(duration_units * task.progress_percent / 100)
                progress_color = self._get_progress_color(base_fill_color)

                for unit in range(progress_units):
                    col_num = start_col + start_offset + unit
                    if col_num <= worksheet.max_column + 100:
                        col_letter = get_column_letter(col_num)
                        cell = worksheet[f"{col_letter}{row}"]
                        cell.fill = PatternFill(
                            start_color=progress_color,
                            end_color=progress_color,
                            fill_type="solid",
                        )

        logger.debug(f"Drew timeline bars for {len(tasks)} tasks using {self.timeline_unit} units")

    def _write_project_phase_labels(
        self,
        worksheet: Worksheet,
        leaf_tasks: List[ProcessedTask],
        all_tasks: List[ProcessedTask],
        start_row: int,
    ) -> None:
        """Write Project (A) and Phase (B) labels on every leaf task row (no merges)."""
        if not leaf_tasks:
            return

        # Efficient lookup by ID
        by_id: dict[str, ProcessedTask] = {t.id: t for t in all_tasks}

        def find_ancestor_by_level(
            task: ProcessedTask, target_level: int
        ) -> Optional[ProcessedTask]:
            """Recursively find ancestor task at specific hierarchy level."""
            current = task
            while current is not None:
                current_level = getattr(current, "hierarchy_level", 0)
                if current_level == target_level:
                    return current
                if current_level < target_level:
                    return None
                parent_id = getattr(current, "parent_task_id", None)
                current = by_id.get(parent_id) if parent_id else None
            return None

        for i, leaf_task in enumerate(leaf_tasks):
            row = start_row + i
            program = find_ancestor_by_level(leaf_task, 0)
            project = find_ancestor_by_level(leaf_task, 1)

            worksheet.cell(row=row, column=1, value=(program.name if program else ""))
            worksheet.cell(row=row, column=2, value=(project.name if project else ""))

            logger.debug(
                f"Task '{leaf_task.name}' -> Program: '{program.name if program else 'None'}', Project: '{project.name if project else 'None'}'"
            )

        # Optional: keep outline levels for collapsible groups
        try:
            i = 0
            while i < len(leaf_tasks):
                proj_anc = find_ancestor_by_level(leaf_tasks[i], 1)
                j = i
                while (
                    j + 1 < len(leaf_tasks)
                    and find_ancestor_by_level(leaf_tasks[j + 1], 1) == proj_anc
                ):
                    j += 1
                top = start_row + i
                bottom = start_row + j
                for row_idx in range(top, bottom + 1):
                    worksheet.row_dimensions[row_idx].outline_level = 1
                i = j + 1
        except Exception as e:
            logger.warning(f"Failed to assign outline levels: {e}")

    def _merge_project_phase_columns(
        self,
        worksheet: Worksheet,
        leaf_tasks: List[ProcessedTask],
        all_tasks: List[ProcessedTask],
        start_row: int,
    ) -> None:
        """Merge contiguous ranges in Project (A) and Phase (B) columns.

        This groups rows by their project and program ancestors and applies Excel merges
        so the label is shown once per group instead of repeated on every row.
        """
        if not leaf_tasks:
            return

        # Efficient lookup by ID
        by_id: dict[str, ProcessedTask] = {t.id: t for t in all_tasks}

        def find_ancestor_by_level(task: ProcessedTask, target_level: int) -> Optional[ProcessedTask]:
            current = task
            while current is not None:
                level = getattr(current, "hierarchy_level", 0)
                if level == target_level:
                    return current
                if level < target_level:
                    return None
                pid = getattr(current, "parent_task_id", None)
                current = by_id.get(pid) if pid else None
            return None

        # First, write values (top cell in each merge range will keep the value)
        self._write_project_phase_labels(worksheet, leaf_tasks, all_tasks, start_row)

        # Find all contiguous ranges for projects (even when tasks aren't sorted by project)
        merge_ranges = []  # (start_row, end_row, project_id, program_id)
        i = 0
        while i < len(leaf_tasks):
            current_project = find_ancestor_by_level(leaf_tasks[i], 1)
            current_program = find_ancestor_by_level(leaf_tasks[i], 0)
            
            # Find the end of this contiguous block
            j = i
            while (
                j + 1 < len(leaf_tasks) 
                and find_ancestor_by_level(leaf_tasks[j + 1], 1) == current_project
            ):
                j += 1
            
            # Only create merge range if there are multiple rows
            if j > i:
                start_merge_row = start_row + i
                end_merge_row = start_row + j
                project_id = current_project.id if current_project else None
                program_id = current_program.id if current_program else None
                merge_ranges.append((start_merge_row, end_merge_row, project_id, program_id))
                
                logger.debug(f"Found merge range: rows {start_merge_row}-{end_merge_row}, project: {current_project.name if current_project else 'None'}, program: {current_program.name if current_program else 'None'}")
            
            i = j + 1

        # Apply merges - clear values from non-top-left cells BEFORE merging
        for start_merge_row, end_merge_row, project_id, program_id in merge_ranges:
            # Clear values from non-top-left cells BEFORE merging
            for row in range(start_merge_row + 1, end_merge_row + 1):
                worksheet.cell(row=row, column=1).value = None  # Clear Program column
                worksheet.cell(row=row, column=2).value = None  # Clear Project column
            
            # Merge column B (Project)
            try:
                worksheet.merge_cells(start_row=start_merge_row, start_column=2, end_row=end_merge_row, end_column=2)
                worksheet.cell(row=start_merge_row, column=2).alignment = Alignment(vertical="center")
                logger.debug(f"Merged project column B: rows {start_merge_row}-{end_merge_row}")
            except Exception as e:
                logger.warning(f"Failed to merge project column B rows {start_merge_row}-{end_merge_row}: {e}")
            
            # Merge column A (Program) for the same range if all tasks have same program
            try:
                worksheet.merge_cells(start_row=start_merge_row, start_column=1, end_row=end_merge_row, end_column=1)
                worksheet.cell(row=start_merge_row, column=1).alignment = Alignment(vertical="center")
                logger.debug(f"Merged program column A: rows {start_merge_row}-{end_merge_row}")
            except Exception as e:
                logger.warning(f"Failed to merge program column A rows {start_merge_row}-{end_merge_row}: {e}")

    def _calculate_hierarchy_span(
        self, parent_task: ProcessedTask, all_tasks: List[ProcessedTask]
    ) -> int:
        """Calculate how many rows a parent task should span."""
        if parent_task.hierarchy_level == 0:  # Program
            # Count all descendant tasks
            descendants = [
                t
                for t in all_tasks
                if t.hierarchy_level > 0
                and (
                    t.parent_task_id == parent_task.id
                    or any(
                        p.parent_task_id == parent_task.id
                        for p in all_tasks
                        if p.id == t.parent_task_id
                    )
                )
            ]
            return len(descendants) + 1  # +1 for the program itself

        elif parent_task.hierarchy_level == 1:  # Project
            # Count direct child tasks
            children = [t for t in all_tasks if t.parent_task_id == parent_task.id]
            return len(children) + 1  # +1 for the project itself

        return 1  # Tasks don't span multiple rows

    def _apply_hierarchical_task_formatting(
        self,
        worksheet: Worksheet,
        tasks: List[ProcessedTask],
        layout: HierarchicalLayout,
    ) -> None:
        """Apply hierarchical formatting to task rows."""
        start_row = 5

        for i, task in enumerate(tasks):
            row_num = start_row + i

            # Find corresponding layout for styling
            task_layout = None
            for layout_item in layout.task_layouts:
                if layout_item.task_id == task.id:
                    task_layout = layout_item
                    break

            if task_layout:
                # Apply formatting to all data columns (A through I)
                for col in range(1, 10):  # Columns A through I
                    cell = worksheet.cell(row=row_num, column=col)

                    # Set background color
                    excel_color = self._color_to_excel_format(
                        task_layout.background_color
                    )
                    cell.fill = PatternFill(
                        start_color=excel_color,
                        end_color=excel_color,
                        fill_type="solid",
                    )

                    # Set font for task name column (C)
                    if col == 3:
                        cell.font = Font(
                            size=task_layout.font_size,
                            bold=(task_layout.font_weight == "bold"),
                            name="Calibri",
                        )

                    # Apply border
                    cell.border = Border(
                        left=Side(border_style="thin"),
                        right=Side(border_style="thin"),
                        top=Side(border_style="thin"),
                        bottom=Side(border_style="thin"),
                    )

                    # Apply alignment
                    cell.alignment = Alignment(horizontal="left", vertical="center")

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

    def _get_task_color(self, task: ProcessedTask) -> str:
        """Get color for task with priority: custom > status > hierarchy.

        Returns a hex color string without the leading '#'.
        """
        # Priority 1: Custom color from grant data
        custom = getattr(task, "color", None)
        if custom:
            return str(custom).lstrip("#")

        # Priority 2: Status-based colors
        if getattr(task, "is_critical_path", False):
            return "E74C3C"  # Red for critical path
        if getattr(task, "is_overdue", False):
            return "F39C12"  # Orange for overdue
        if task.is_completed:
            return "27AE60"  # Green for completed

        status = (task.status or "").lower()
        if status == "in_progress":
            return "3498DB"  # Blue for in progress
        if status == "not_started":
            return "95A5A6"  # Gray for not started

        # Priority 3: Hierarchy-based colors (fallback)
        level = getattr(task, "hierarchy_level", 0)
        if level == 0:
            return "2E4F99"  # Program dark blue
        if level == 1:
            return "4A90E2"  # Project medium blue
        return "87CEEB"  # Task light blue

    def _get_progress_color(self, base_color: str) -> str:
        """Return a darker shade (30%) of the base hex color (no '#')."""
        try:
            r = int(base_color[0:2], 16)
            g = int(base_color[2:4], 16)
            b = int(base_color[4:6], 16)
            r = int(r * 0.7)
            g = int(g * 0.7)
            b = int(b * 0.7)
            return f"{r:02X}{g:02X}{b:02X}"
        except (ValueError, IndexError):
            return "1C3A6E"  # Fallback dark blue

    def _apply_auto_fit_column_widths(self, worksheet: Worksheet) -> None:
        """Apply auto-fit column widths based on content length."""
        MIN_WIDTH = 8
        MAX_WIDTH = 50

        column_configs = {
            "A": {"min": 20, "max": 40, "name": "Project"},
            "B": {"min": 15, "max": 35, "name": "Phase"},
            "C": {"min": 25, "max": 50, "name": "Task Name"},
            "D": {"min": 12, "max": 15, "name": "Start Date"},
            "E": {"min": 12, "max": 15, "name": "End Date"},
            "F": {"min": 10, "max": 15, "name": "Duration"},
            "G": {"min": 10, "max": 12, "name": "Progress"},
            "H": {"min": 12, "max": 18, "name": "Status"},
            "I": {"min": 15, "max": 30, "name": "Resources"},
        }

        for col_letter, config in column_configs.items():
            col_num = ord(col_letter) - ord("A") + 1
            max_length = 0

            for row in range(1, worksheet.max_row + 1):
                cell_value = worksheet.cell(row=row, column=col_num).value
                if cell_value is not None:
                    if isinstance(cell_value, datetime):
                        length = len(cell_value.strftime("%Y-%m-%d"))
                    else:
                        length = len(str(cell_value))
                    max_length = max(max_length, length)

            optimal_width = max_length * 1.2
            final_width = max(config["min"], min(optimal_width, config["max"]))
            final_width = max(MIN_WIDTH, min(final_width, MAX_WIDTH))

            worksheet.column_dimensions[col_letter].width = final_width
            logger.debug(
                f"Column {col_letter} ({config['name']}): max_content={max_length}, width={final_width}"
            )

    def _apply_hierarchical_formatting(
        self, worksheet: Worksheet, layout: HierarchicalLayout
    ) -> None:
        """Apply overall hierarchical formatting with auto-fit columns."""
        # Auto-fit human-readable columns
        self._apply_auto_fit_column_widths(worksheet)

        # Set row heights for better readability
        start_row = 5
        for i, task_layout in enumerate(layout.task_layouts):
            row_num = start_row + i
            worksheet.row_dimensions[row_num].height = 25

        # Freeze panes to keep headers visible
        worksheet.freeze_panes = "A5"

        # Compact timeline columns (J onwards)
        timeline_col_width = 3.5
        for col_num in range(10, worksheet.max_column + 1):  # J onwards
            col_letter = get_column_letter(col_num)
            worksheet.column_dimensions[col_letter].width = timeline_col_width

        logger.info("Applied hierarchical formatting with auto-fit columns")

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
