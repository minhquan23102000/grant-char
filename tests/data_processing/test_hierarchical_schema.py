"""
Test suite for hierarchical Gantt schema extensions.

Tests the new hierarchical data structures and their validation logic,
ensuring backward compatibility with existing flat schemas.
"""

import pytest
from datetime import date
from pydantic import ValidationError

from src.contracts.gantt_schema import (
    TaskType, TimeUnit, HierarchicalTask, TimelineConfig,
    GanttData, ProjectMetadata, TaskStatus, TaskPriority
)


class TestTaskType:
    """Test the TaskType enumeration."""
    
    def test_task_type_values(self):
        """Test that TaskType enum contains expected values."""
        assert TaskType.PROGRAM == "program"
        assert TaskType.PROJECT == "project" 
        assert TaskType.TASK == "task"
        
    def test_task_type_serialization(self):
        """Test TaskType serialization for JSON output."""
        assert TaskType.PROGRAM.value == "program"
        assert TaskType.PROJECT.value == "project"
        assert TaskType.TASK.value == "task"


class TestTimeUnit:
    """Test the TimeUnit enumeration."""
    
    def test_time_unit_values(self):
        """Test that TimeUnit enum contains expected values."""
        assert TimeUnit.DAY == "day"
        assert TimeUnit.WEEK == "week"
        assert TimeUnit.HALF_SPRINT == "half_sprint"


class TestHierarchicalTask:
    """Test the HierarchicalTask model."""
    
    def test_create_minimal_hierarchical_task(self):
        """Test creating a hierarchical task with minimal required fields."""
        task = HierarchicalTask(
            id="task_1",
            name="Test Task",
            type=TaskType.TASK,
            start_date=date(2024, 1, 1),
            end_date=date(2024, 1, 5)
        )
        
        assert task.id == "task_1"
        assert task.name == "Test Task"
        assert task.type == TaskType.TASK
        assert task.start_date == date(2024, 1, 1)
        assert task.end_date == date(2024, 1, 5)
        assert task.status == TaskStatus.NOT_STARTED  # Default
        assert task.priority == TaskPriority.MEDIUM   # Default
        assert task.progress_percent == 0             # Default
        assert task.assigned_resources == []          # Default
        assert task.dependencies == []               # Default
        assert task.subtasks == []                   # Default
        assert task.parent_id is None               # Default
        assert task.level == 0                      # Default
        assert task.color is None                   # Default
    
    def test_create_hierarchical_task_with_all_fields(self):
        """Test creating a hierarchical task with all fields populated."""
        subtask = HierarchicalTask(
            id="subtask_1",
            name="Subtask 1",
            type=TaskType.TASK,
            start_date=date(2024, 1, 2),
            end_date=date(2024, 1, 4),
            parent_id="task_1",
            level=1
        )
        
        task = HierarchicalTask(
            id="task_1",
            name="Parent Task",
            description="A test parent task",
            type=TaskType.PROJECT,
            start_date=date(2024, 1, 1),
            end_date=date(2024, 1, 5),
            status=TaskStatus.IN_PROGRESS,
            priority=TaskPriority.HIGH,
            progress_percent=50,
            assigned_resources=["dev_1", "dev_2"],
            dependencies=["task_0"],
            subtasks=[subtask],
            parent_id=None,
            level=0,
            color="#FF5733"
        )
        
        assert task.description == "A test parent task"
        assert task.type == TaskType.PROJECT
        assert task.status == TaskStatus.IN_PROGRESS
        assert task.priority == TaskPriority.HIGH
        assert task.progress_percent == 50
        assert task.assigned_resources == ["dev_1", "dev_2"]
        assert task.dependencies == ["task_0"]
        assert len(task.subtasks) == 1
        assert task.subtasks[0].id == "subtask_1"
        assert task.color == "#FF5733"
    
    def test_hierarchical_task_validation_progress_range(self):
        """Test that progress_percent is validated to be 0-100."""
        # Valid progress values
        for progress in [0, 50, 100]:
            task = HierarchicalTask(
                id="task_1",
                name="Test Task",
                type=TaskType.TASK,
                start_date=date(2024, 1, 1),
                end_date=date(2024, 1, 5),
                progress_percent=progress
            )
            assert task.progress_percent == progress
        
        # Invalid progress values
        with pytest.raises(ValidationError) as exc_info:
            HierarchicalTask(
                id="task_1",
                name="Test Task",
                type=TaskType.TASK,
                start_date=date(2024, 1, 1),
                end_date=date(2024, 1, 5),
                progress_percent=-1
            )
        assert "greater than or equal to 0" in str(exc_info.value)
        
        with pytest.raises(ValidationError) as exc_info:
            HierarchicalTask(
                id="task_1",
                name="Test Task", 
                type=TaskType.TASK,
                start_date=date(2024, 1, 1),
                end_date=date(2024, 1, 5),
                progress_percent=101
            )
        assert "less than or equal to 100" in str(exc_info.value)
    
    def test_recursive_subtask_structure(self):
        """Test that subtasks can contain their own subtasks (recursive)."""
        leaf_task = HierarchicalTask(
            id="leaf_1",
            name="Leaf Task",
            type=TaskType.TASK,
            start_date=date(2024, 1, 3),
            end_date=date(2024, 1, 4),
            parent_id="sub_1",
            level=2
        )
        
        sub_task = HierarchicalTask(
            id="sub_1", 
            name="Sub Task",
            type=TaskType.TASK,
            start_date=date(2024, 1, 2),
            end_date=date(2024, 1, 4),
            parent_id="parent_1",
            level=1,
            subtasks=[leaf_task]
        )
        
        parent_task = HierarchicalTask(
            id="parent_1",
            name="Parent Task",
            type=TaskType.PROJECT,
            start_date=date(2024, 1, 1),
            end_date=date(2024, 1, 5),
            level=0,
            subtasks=[sub_task]
        )
        
        assert len(parent_task.subtasks) == 1
        assert len(parent_task.subtasks[0].subtasks) == 1
        assert parent_task.subtasks[0].subtasks[0].id == "leaf_1"


class TestTimelineConfig:
    """Test the TimelineConfig model."""
    
    def test_create_default_timeline_config(self):
        """Test creating timeline config with default values."""
        config = TimelineConfig(
            start_date=date(2024, 1, 1),
            end_date=date(2024, 3, 31)
        )
        
        assert config.unit == TimeUnit.HALF_SPRINT  # Default
        assert config.sprint_length_weeks == 2      # Default
        assert config.start_date == date(2024, 1, 1)
        assert config.end_date == date(2024, 3, 31)
    
    def test_create_custom_timeline_config(self):
        """Test creating timeline config with custom values."""
        config = TimelineConfig(
            unit=TimeUnit.WEEK,
            sprint_length_weeks=3,
            start_date=date(2024, 1, 1),
            end_date=date(2024, 6, 30)
        )
        
        assert config.unit == TimeUnit.WEEK
        assert config.sprint_length_weeks == 3
        assert config.start_date == date(2024, 1, 1)
        assert config.end_date == date(2024, 6, 30)


class TestGanttDataBackwardCompatibility:
    """Test that GanttData maintains backward compatibility."""
    
    def test_gantt_data_with_flat_tasks(self):
        """Test that GanttData still works with flat task structure."""
        # This simulates existing flat task data
        metadata = ProjectMetadata(
            name="Test Project",
            start_date=date(2024, 1, 1)
        )
        
        flat_task_data = {
            "id": "task_1",
            "name": "Simple Task",
            "type": "task",
            "start_date": date(2024, 1, 1),
            "end_date": date(2024, 1, 5)
        }
        
        # Should work with HierarchicalTask as well
        task = HierarchicalTask(**flat_task_data)
        
        gantt_data = GanttData(
            metadata=metadata,
            tasks=[task]
        )
        
        assert len(gantt_data.tasks) == 1
        assert gantt_data.tasks[0].id == "task_1"
        assert len(gantt_data.tasks[0].subtasks) == 0  # No subtasks in flat structure
    
    def test_gantt_data_with_hierarchical_tasks(self):
        """Test GanttData with hierarchical task structure."""
        metadata = ProjectMetadata(
            name="Hierarchical Project",
            start_date=date(2024, 1, 1)
        )
        
        subtask = HierarchicalTask(
            id="sub_1",
            name="Subtask",
            type=TaskType.TASK,
            start_date=date(2024, 1, 2),
            end_date=date(2024, 1, 4),
            parent_id="parent_1",
            level=1
        )
        
        parent_task = HierarchicalTask(
            id="parent_1",
            name="Parent Project",
            type=TaskType.PROJECT,
            start_date=date(2024, 1, 1),
            end_date=date(2024, 1, 5),
            level=0,
            subtasks=[subtask]
        )
        
        gantt_data = GanttData(
            metadata=metadata,
            tasks=[parent_task],
            timeline_config=TimelineConfig(
                unit=TimeUnit.HALF_SPRINT,
                start_date=date(2024, 1, 1),
                end_date=date(2024, 3, 31)
            )
        )
        
        assert len(gantt_data.tasks) == 1
        assert gantt_data.tasks[0].type == TaskType.PROJECT
        assert len(gantt_data.tasks[0].subtasks) == 1
        assert gantt_data.timeline_config is not None
        assert gantt_data.timeline_config.unit == TimeUnit.HALF_SPRINT


class TestHierarchicalTaskIntegration:
    """Test integration scenarios for hierarchical tasks."""
    
    def test_three_level_hierarchy(self):
        """Test a complete 3-level hierarchy: Program -> Project -> Task."""
        task_phase = HierarchicalTask(
            id="phase_1",
            name="Phase 1: Implementation",
            type=TaskType.TASK,
            start_date=date(2024, 1, 15),
            end_date=date(2024, 1, 30),
            parent_id="project_1", 
            level=2,
            assigned_resources=["dev_1"],
            progress_percent=25
        )
        
        project = HierarchicalTask(
            id="project_1",
            name="Project 1: Core Features",
            type=TaskType.PROJECT,
            start_date=date(2024, 1, 1),
            end_date=date(2024, 2, 28),
            parent_id="program_1",
            level=1,
            subtasks=[task_phase],
            assigned_resources=["pm_1"]
        )
        
        program = HierarchicalTask(
            id="program_1",
            name="Program: Platform Enhancement",
            type=TaskType.PROGRAM,
            start_date=date(2024, 1, 1),
            end_date=date(2024, 6, 30),
            level=0,
            subtasks=[project]
        )
        
        # Validate structure
        assert program.level == 0
        assert program.type == TaskType.PROGRAM
        assert len(program.subtasks) == 1
        
        assert project.level == 1
        assert project.type == TaskType.PROJECT
        assert project.parent_id == "program_1"
        assert len(project.subtasks) == 1
        
        assert task_phase.level == 2
        assert task_phase.type == TaskType.TASK
        assert task_phase.parent_id == "project_1"
        assert len(task_phase.subtasks) == 0
    
    def test_mixed_hierarchy_with_dependencies(self):
        """Test hierarchy with task dependencies across levels."""
        setup_task = HierarchicalTask(
            id="setup_1",
            name="Environment Setup",
            type=TaskType.TASK,
            start_date=date(2024, 1, 1),
            end_date=date(2024, 1, 5),
            parent_id="project_1",
            level=2
        )
        
        dev_task = HierarchicalTask(
            id="dev_1", 
            name="Feature Development",
            type=TaskType.TASK,
            start_date=date(2024, 1, 8),
            end_date=date(2024, 1, 20),
            parent_id="project_1",
            level=2,
            dependencies=["setup_1"]  # Depends on setup task
        )
        
        project = HierarchicalTask(
            id="project_1",
            name="Development Project",
            type=TaskType.PROJECT,
            start_date=date(2024, 1, 1),
            end_date=date(2024, 1, 25),
            level=1,
            subtasks=[setup_task, dev_task]
        )
        
        # Validate dependency structure
        assert len(project.subtasks) == 2
        assert dev_task.dependencies == ["setup_1"]
        assert setup_task.dependencies == []
        
        # Find dependent task
        dependent_task = next(
            task for task in project.subtasks 
            if "setup_1" in task.dependencies
        )
        assert dependent_task.id == "dev_1"
