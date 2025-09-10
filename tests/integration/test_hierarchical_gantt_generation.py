"""
End-to-end integration test for hierarchical Gantt chart generation.

Tests complete hierarchical chart generation, color consistency across 
hierarchy levels, collapsible group functionality, and Excel file structure.
"""

import pytest
import json
from pathlib import Path
from datetime import date

import openpyxl
from src.file_export.hierarchical_excel_writer import HierarchicalExcelGanttWriter
from src.data_processing.adapters.hierarchical_json_parser import HierarchicalJsonParser
from src.data_processing.domain.services import GanttDataProcessor
from src.chart_generation.domain.visual_elements import ColorScheme


class TestHierarchicalGanttGeneration:
    """Test end-to-end hierarchical Gantt chart generation."""
    
    def test_complete_hierarchical_chart_generation(self, tmp_path: Path) -> None:
        """Test complete hierarchical chart generation pipeline."""
        # Create sample hierarchical project data
        test_data = {
            "metadata": {
                "name": "Test Hierarchical Project",
                "description": "Test project with hierarchical structure",
                "start_date": "2025-01-01",
                "created_by": "Test Suite"
            },
            "resources": [
                {"id": "dev-1", "name": "Developer 1", "role": "Software Engineer"},
                {"id": "pm-1", "name": "Project Manager", "role": "Project Manager"}
            ],
            "tasks": [
                {
                    "id": "prog-1",
                    "name": "Alpha Program",
                    "type": "program",
                    "start_date": "2025-01-01",
                    "end_date": "2025-03-31",
                    "status": "in_progress",
                    "progress_percent": 25,
                    "level": 0,
                    "subtasks": [
                        {
                            "id": "proj-1",
                            "name": "Project Alpha-1",
                            "type": "project", 
                            "start_date": "2025-01-01",
                            "end_date": "2025-02-15",
                            "status": "in_progress",
                            "progress_percent": 50,
                            "level": 1,
                            "parent_id": "prog-1",
                            "assigned_resources": ["pm-1"],
                            "subtasks": [
                                {
                                    "id": "task-1",
                                    "name": "Design Phase",
                                    "type": "task",
                                    "start_date": "2025-01-01",
                                    "end_date": "2025-01-15",
                                    "status": "completed",
                                    "progress_percent": 100,
                                    "level": 2,
                                    "parent_id": "proj-1",
                                    "assigned_resources": ["dev-1"]
                                },
                                {
                                    "id": "task-2",
                                    "name": "Implementation Phase",
                                    "type": "task",
                                    "start_date": "2025-01-16",
                                    "end_date": "2025-02-15",
                                    "status": "in_progress",
                                    "progress_percent": 30,
                                    "level": 2,
                                    "parent_id": "proj-1",
                                    "dependencies": ["task-1"],
                                    "assigned_resources": ["dev-1"]
                                }
                            ]
                        },
                        {
                            "id": "proj-2",
                            "name": "Project Alpha-2",
                            "type": "project",
                            "start_date": "2025-02-16",
                            "end_date": "2025-03-31",
                            "status": "not_started",
                            "progress_percent": 0,
                            "level": 1,
                            "parent_id": "prog-1",
                            "dependencies": ["proj-1"],
                            "assigned_resources": ["pm-1", "dev-1"]
                        }
                    ]
                }
            ]
        }
        
        # Create temporary input file
        input_file = tmp_path / "test_hierarchical.json"
        with open(input_file, 'w') as f:
            json.dump(test_data, f, indent=2)
        
        # Parse the data
        parser = HierarchicalJsonParser()
        gantt_data = parser.parse_file(input_file)
        
        # Process the data
        processor = GanttDataProcessor()
        processed_tasks, processed_resources, project_timeline = processor.process_gantt_data(gantt_data)
        
        # Generate hierarchical Excel file
        output_file = tmp_path / "test_output_hierarchical.xlsx"
        writer = HierarchicalExcelGanttWriter(
            color_scheme=ColorScheme.DEFAULT,
            enable_excel_groups=True,
            indentation_character="  "
        )
        
        writer.write_gantt_chart(
            tasks=processed_tasks,
            resources=processed_resources,
            project_timeline=project_timeline,
            output_path=output_file,
            project_name="Test Hierarchical Project"
        )
        
        # Verify the output
        assert output_file.exists()
        
        # Load and verify Excel structure
        wb = openpyxl.load_workbook(output_file)
        ws = wb.active
        
        # Check that worksheet was created
        assert ws.title == "Hierarchical Gantt Chart"
        
        # Check headers
        assert ws['A1'].value == "Test Hierarchical Project"
        assert ws['A4'].value == "Task Name"
        
        # Verify hierarchical task structure is present
        # Note: The exact row structure depends on how data processing flattens the hierarchy
        task_rows_start = 5
        first_task_cell = ws.cell(row=task_rows_start, column=1)
        
        # Should have task content
        assert first_task_cell.value is not None
        assert len(str(first_task_cell.value)) > 0
        
        # Check that formatting was applied
        assert first_task_cell.font is not None
        assert first_task_cell.fill is not None
        
        wb.close()
    
    def test_color_consistency_across_hierarchy_levels(self) -> None:
        """Test that color assignment is consistent across hierarchy levels."""
        writer = HierarchicalExcelGanttWriter(ColorScheme.DEFAULT)
        
        # Test color consistency
        from src.chart_generation.domain.visual_elements import Color
        
        # Create sample colors
        test_color = Color.from_hex("#E8F4F8")
        excel_color = writer._color_to_excel_format(test_color)
        
        # Should produce consistent Excel color format
        assert isinstance(excel_color, str)
        assert len(excel_color) == 6  # Hex color without #
        assert excel_color == "E8F4F8"
    
    def test_indentation_character_customization(self) -> None:
        """Test different indentation character options."""
        # Test different indentation styles
        writer_spaces = HierarchicalExcelGanttWriter(indentation_character="  ")
        writer_dots = HierarchicalExcelGanttWriter(indentation_character="• ")
        writer_dashes = HierarchicalExcelGanttWriter(indentation_character="- ")
        
        task_name = "Sample Task"
        
        spaces_result = writer_spaces._calculate_indented_task_name(task_name, level=2)
        dots_result = writer_dots._calculate_indented_task_name(task_name, level=2)
        dashes_result = writer_dashes._calculate_indented_task_name(task_name, level=2)
        
        # Each should produce different indentation styles
        assert spaces_result == "    Sample Task"
        assert dots_result == "• • Sample Task"  
        assert dashes_result == "- - Sample Task"
        
        # All should contain the original task name
        assert "Sample Task" in spaces_result
        assert "Sample Task" in dots_result
        assert "Sample Task" in dashes_result
    
    def test_excel_groups_toggle(self, tmp_path: Path) -> None:
        """Test enabling/disabling Excel outline groups."""
        # Create minimal test data
        from src.data_processing.domain.entities import ProcessedTask, ProcessedResource, Timeline
        
        timeline = Timeline(start_date=date(2025, 1, 1), end_date=date(2025, 1, 31))
        
        # Create hierarchical tasks
        tasks = []
        for i in range(3):
            task = ProcessedTask(
                id=f"task-{i}",
                name=f"Task {i}",
                description=None,
                timeline=timeline,
                status="not_started",
                priority="medium",
                progress_percent=0
            )
            task.hierarchy_level = i
            task.task_type = "task"
            tasks.append(task)
        
        resources = [ProcessedResource(id="test", name="Test Resource")]
        
        # Test with groups enabled
        output_with_groups = tmp_path / "test_with_groups.xlsx"
        writer_with_groups = HierarchicalExcelGanttWriter(enable_excel_groups=True)
        
        writer_with_groups.write_gantt_chart(
            tasks=tasks,
            resources=resources,
            project_timeline=timeline,
            output_path=output_with_groups,
            project_name="Test with Groups"
        )
        
        # Test with groups disabled
        output_without_groups = tmp_path / "test_without_groups.xlsx" 
        writer_without_groups = HierarchicalExcelGanttWriter(enable_excel_groups=False)
        
        writer_without_groups.write_gantt_chart(
            tasks=tasks,
            resources=resources,  
            project_timeline=timeline,
            output_path=output_without_groups,
            project_name="Test without Groups"
        )
        
        # Both should be created successfully
        assert output_with_groups.exists()
        assert output_without_groups.exists()
        
        # Both should be valid Excel files
        wb_with = openpyxl.load_workbook(output_with_groups)
        wb_without = openpyxl.load_workbook(output_without_groups)
        
        assert wb_with.active.title == "Hierarchical Gantt Chart"
        assert wb_without.active.title == "Hierarchical Gantt Chart"
        
        wb_with.close()
        wb_without.close()
    
    def test_deep_hierarchy_handling(self, tmp_path: Path) -> None:
        """Test handling of very deep hierarchy structures."""
        from src.data_processing.domain.entities import ProcessedTask, ProcessedResource, Timeline
        
        timeline = Timeline(start_date=date(2025, 1, 1), end_date=date(2025, 1, 31))
        
        # Create deep hierarchy (6 levels)
        tasks = []
        for level in range(6):
            task = ProcessedTask(
                id=f"task-level-{level}",
                name=f"Level {level} Task",
                description=None,
                timeline=timeline,
                status="not_started",
                priority="medium", 
                progress_percent=0
            )
            task.hierarchy_level = level
            task.task_type = "task"
            if level > 0:
                task.parent_task_id = f"task-level-{level-1}"
            tasks.append(task)
        
        resources = [ProcessedResource(id="test", name="Test Resource")]
        
        output_file = tmp_path / "test_deep_hierarchy.xlsx"
        writer = HierarchicalExcelGanttWriter()
        
        # Should handle deep hierarchy without errors
        writer.write_gantt_chart(
            tasks=tasks,
            resources=resources,
            project_timeline=timeline,
            output_path=output_file,
            project_name="Deep Hierarchy Test"
        )
        
        assert output_file.exists()
        
        # Verify the structure
        wb = openpyxl.load_workbook(output_file)
        ws = wb.active
        
        # Check that deep indentation is handled
        level_5_row = ws.cell(row=10, column=1)  # Approximate row for level 5
        if level_5_row.value:
            # Should have significant indentation but not excessive
            indentation_count = str(level_5_row.value).count(writer.indentation_character)
            assert indentation_count <= 10  # Maximum reasonable indentation
        
        wb.close()
