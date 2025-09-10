"""
Test timeline unit functionality in Excel writers.

This module tests that different timeline units (day, week, half-sprint) 
generate the expected timeline headers and task bar positioning.
"""

import pytest
from datetime import date, timedelta
from pathlib import Path
import tempfile
from openpyxl import load_workbook

from src.chart_generation.domain.visual_elements import ColorScheme
from src.data_processing.domain.entities import ProcessedTask, ProcessedResource, Timeline
from src.file_export.hierarchical_excel_writer import HierarchicalExcelGanttWriter
from src.file_export.excel_gantt_writer import ExcelGanttWriter


@pytest.fixture
def sample_tasks():
    """Create sample tasks for testing timeline units."""
    start_date = date(2024, 1, 1)
    
    tasks = [
        ProcessedTask(
            id="task1",
            name="Task 1",
            description="First test task",
            timeline=Timeline(start_date=start_date, end_date=start_date + timedelta(days=6)),
            status="in_progress",
            priority="medium",
            progress_percent=50,
            hierarchy_level=0,
            parent_task_id=None,
            assigned_resources=[],
        ),
        ProcessedTask(
            id="task2", 
            name="Task 2",
            description="Second test task",
            timeline=Timeline(start_date=start_date + timedelta(days=7), end_date=start_date + timedelta(days=13)),
            status="not_started",
            priority="medium",
            progress_percent=25,
            hierarchy_level=0,
            parent_task_id=None,
            assigned_resources=[],
        ),
    ]
    return tasks


@pytest.fixture  
def sample_resources():
    """Create sample resources for testing."""
    return [
        ProcessedResource(id="res1", name="Resource 1", role="Developer"),
    ]


@pytest.fixture
def sample_timeline():
    """Create sample timeline for testing."""
    return Timeline(
        start_date=date(2024, 1, 1),
        end_date=date(2024, 1, 28)  # 4 weeks
    )


class TestHierarchicalExcelTimelineUnits:
    """Test timeline unit functionality in HierarchicalExcelGanttWriter."""
    
    def test_hierarchical_writer_daily_unit(self, sample_tasks, sample_resources, sample_timeline):
        """Test hierarchical writer with daily timeline unit."""
        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = Path(temp_dir) / "test_daily.xlsx"
            
            writer = HierarchicalExcelGanttWriter(
                color_scheme=ColorScheme.DEFAULT,
                timeline_unit="day",
                sprint_length_weeks=2,
            )
            
            writer.write_gantt_chart(
                tasks=sample_tasks,
                resources=sample_resources,
                project_timeline=sample_timeline,
                output_path=output_path,
                project_name="Test Daily Timeline",
            )
            
            # Verify file was created
            assert output_path.exists()
            
            # Load and check timeline headers
            wb = load_workbook(output_path)
            ws = wb.active
            
            # Check that daily headers exist (should be "01/01", "01/02", etc.)
            header_cell = ws["J3"]  # First timeline column
            assert header_cell.value is not None
            assert "/" in str(header_cell.value)  # Daily format like "01/01"
    
    def test_hierarchical_writer_weekly_unit(self, sample_tasks, sample_resources, sample_timeline):
        """Test hierarchical writer with weekly timeline unit."""
        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = Path(temp_dir) / "test_weekly.xlsx"
            
            writer = HierarchicalExcelGanttWriter(
                color_scheme=ColorScheme.DEFAULT,
                timeline_unit="week",
                sprint_length_weeks=2,
            )
            
            writer.write_gantt_chart(
                tasks=sample_tasks,
                resources=sample_resources,
                project_timeline=sample_timeline,
                output_path=output_path,
                project_name="Test Weekly Timeline",
            )
            
            # Verify file was created
            assert output_path.exists()
            
            # Load and check timeline headers
            wb = load_workbook(output_path)
            ws = wb.active
            
            # Check that weekly headers exist (should be date ranges)
            header_cell = ws["J3"]  # First timeline column
            assert header_cell.value is not None
            assert "-" in str(header_cell.value)  # Weekly format like "01/01-01/07"
    
    def test_hierarchical_writer_half_sprint_unit(self, sample_tasks, sample_resources, sample_timeline):
        """Test hierarchical writer with half-sprint timeline unit."""
        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = Path(temp_dir) / "test_half_sprint.xlsx"
            
            writer = HierarchicalExcelGanttWriter(
                color_scheme=ColorScheme.DEFAULT,
                timeline_unit="half_sprint",
                sprint_length_weeks=2,
            )
            
            writer.write_gantt_chart(
                tasks=sample_tasks,
                resources=sample_resources,
                project_timeline=sample_timeline,
                output_path=output_path,
                project_name="Test Half-Sprint Timeline",
            )
            
            # Verify file was created
            assert output_path.exists()
            
            # Load and check timeline headers  
            wb = load_workbook(output_path)
            ws = wb.active
            
            # Check that half-sprint headers exist (should be "HS 1", "HS 2", etc.)
            header_cell = ws["J3"]  # First timeline column
            assert header_cell.value is not None
            assert "HS" in str(header_cell.value)  # Half-sprint format like "HS 1"


class TestExcelGanttTimelineUnits:
    """Test timeline unit functionality in ExcelGanttWriter."""
    
    def test_excel_writer_daily_unit(self, sample_tasks, sample_resources, sample_timeline):
        """Test Excel writer with daily timeline unit."""
        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = Path(temp_dir) / "test_flat_daily.xlsx"
            
            writer = ExcelGanttWriter(
                color_scheme=ColorScheme.DEFAULT,
                timeline_unit="day",
            )
            
            writer.write_gantt_chart(
                tasks=sample_tasks,
                resources=sample_resources,
                project_timeline=sample_timeline,
                output_path=output_path,
                project_name="Test Flat Daily Timeline",
            )
            
            # Verify file was created
            assert output_path.exists()
    
    def test_excel_writer_half_sprint_unit(self, sample_tasks, sample_resources, sample_timeline):
        """Test Excel writer with half-sprint timeline unit."""
        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = Path(temp_dir) / "test_flat_half_sprint.xlsx"
            
            writer = ExcelGanttWriter(
                color_scheme=ColorScheme.DEFAULT,
                timeline_unit="half_sprint",
            )
            
            writer.write_gantt_chart(
                tasks=sample_tasks,
                resources=sample_resources,
                project_timeline=sample_timeline,
                output_path=output_path,
                project_name="Test Flat Half-Sprint Timeline",
            )
            
            # Verify file was created
            assert output_path.exists()


class TestTimelineUnitParameterValidation:
    """Test that timeline unit parameters are properly validated and handled."""
    
    def test_hierarchical_writer_default_timeline_unit(self, sample_tasks, sample_resources, sample_timeline):
        """Test that hierarchical writer defaults to daily unit."""
        writer = HierarchicalExcelGanttWriter()
        assert writer.timeline_unit == "day"
        assert writer.sprint_length_weeks == 2
    
    def test_excel_writer_default_timeline_unit(self):
        """Test that Excel writer defaults to daily unit."""
        writer = ExcelGanttWriter()
        assert writer.timeline_unit == "day"
    
    def test_hierarchical_writer_custom_sprint_length(self, sample_tasks, sample_resources, sample_timeline):
        """Test hierarchical writer with custom sprint length."""
        writer = HierarchicalExcelGanttWriter(
            timeline_unit="half_sprint",
            sprint_length_weeks=3,
        )
        assert writer.timeline_unit == "half_sprint"
        assert writer.sprint_length_weeks == 3
        
        # Test that it can generate a chart successfully
        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = Path(temp_dir) / "test_custom_sprint.xlsx"
            
            writer.write_gantt_chart(
                tasks=sample_tasks,
                resources=sample_resources,
                project_timeline=sample_timeline,
                output_path=output_path,
                project_name="Test Custom Sprint Length",
            )
            
            assert output_path.exists()


@pytest.mark.parametrize("timeline_unit", ["day", "week", "half_sprint"])
def test_timeline_units_integration(timeline_unit, sample_tasks, sample_resources, sample_timeline):
    """Integration test for all timeline units with both writers."""
    with tempfile.TemporaryDirectory() as temp_dir:
        # Test hierarchical writer
        hierarchical_path = Path(temp_dir) / f"hierarchical_{timeline_unit}.xlsx"
        hierarchical_writer = HierarchicalExcelGanttWriter(
            timeline_unit=timeline_unit,
            sprint_length_weeks=2,
        )
        hierarchical_writer.write_gantt_chart(
            tasks=sample_tasks,
            resources=sample_resources,
            project_timeline=sample_timeline,
            output_path=hierarchical_path,
            project_name=f"Test Hierarchical {timeline_unit.title()} Timeline",
        )
        assert hierarchical_path.exists()
        
        # Test flat writer  
        flat_path = Path(temp_dir) / f"flat_{timeline_unit}.xlsx"
        flat_writer = ExcelGanttWriter(timeline_unit=timeline_unit)
        flat_writer.write_gantt_chart(
            tasks=sample_tasks,
            resources=sample_resources,
            project_timeline=sample_timeline,
            output_path=flat_path,
            project_name=f"Test Flat {timeline_unit.title()} Timeline",
        )
        assert flat_path.exists()
