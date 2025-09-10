"""
Unit tests for DataProcessing domain services.

Tests business services including GanttDataProcessor, TaskDependencyResolver,
and ResourceAllocationService with comprehensive scenario coverage.
"""

import pytest
from datetime import date, timedelta
from unittest.mock import Mock

from src.contracts import GanttData, ProjectMetadata, Resource, TaskStatus, TaskPriority
from src.contracts.gantt_schema import HierarchicalTask, TaskType
from src.data_processing.domain.entities import ProcessedTask, ProcessedResource, Timeline
from src.data_processing.domain.services import (
    TaskDependencyResolver,
    ResourceAllocationService, 
    GanttDataProcessor
)


class TestTaskDependencyResolver:
    """Test cases for TaskDependencyResolver service."""
    
    @pytest.fixture
    def dependency_resolver(self):
        """Create a dependency resolver for testing."""
        return TaskDependencyResolver()
    
    @pytest.fixture
    def sample_tasks_no_deps(self):
        """Create sample tasks without dependencies."""
        return [
            ProcessedTask(
                id="task_1",
                name="Task 1",
                description=None,
                timeline=Timeline(date(2024, 1, 1), date(2024, 1, 5)),
                status="not_started",
                priority="medium",
                progress_percent=0,
                dependencies=[]
            ),
            ProcessedTask(
                id="task_2", 
                name="Task 2",
                description=None,
                timeline=Timeline(date(2024, 1, 6), date(2024, 1, 10)),
                status="not_started",
                priority="medium",
                progress_percent=0,
                dependencies=[]
            )
        ]
    
    @pytest.fixture
    def sample_tasks_with_deps(self):
        """Create sample tasks with dependencies."""
        return [
            ProcessedTask(
                id="task_1",
                name="Task 1",
                description=None,
                timeline=Timeline(date(2024, 1, 1), date(2024, 1, 5)),
                status="not_started",
                priority="medium",
                progress_percent=0,
                dependencies=[]
            ),
            ProcessedTask(
                id="task_2",
                name="Task 2", 
                description=None,
                timeline=Timeline(date(2024, 1, 6), date(2024, 1, 10)),
                status="not_started",
                priority="medium",
                progress_percent=0,
                dependencies=["task_1"]
            ),
            ProcessedTask(
                id="task_3",
                name="Task 3",
                description=None,
                timeline=Timeline(date(2024, 1, 11), date(2024, 1, 15)),
                status="not_started", 
                priority="medium",
                progress_percent=0,
                dependencies=["task_1", "task_2"]
            )
        ]
    
    def test_resolve_dependencies_no_deps(self, dependency_resolver, sample_tasks_no_deps):
        """Test dependency resolution with tasks that have no dependencies."""
        result_tasks = dependency_resolver.resolve_dependencies(sample_tasks_no_deps)
        
        assert len(result_tasks) == 2
        assert all(task.effective_start_date == task.timeline.start_date for task in result_tasks)
        assert all(task.effective_end_date == task.timeline.end_date for task in result_tasks)
    
    def test_resolve_dependencies_with_deps(self, dependency_resolver, sample_tasks_with_deps):
        """Test dependency resolution with dependent tasks."""
        result_tasks = dependency_resolver.resolve_dependencies(sample_tasks_with_deps)
        
        # Find tasks by ID
        task_dict = {task.id: task for task in result_tasks}
        
        # Task 1 should start on original date
        assert task_dict["task_1"].effective_start_date == date(2024, 1, 1)
        assert task_dict["task_1"].effective_end_date == date(2024, 1, 5)
        
        # Task 2 should start day after task 1 ends
        assert task_dict["task_2"].effective_start_date == date(2024, 1, 6)
        
        # Task 3 should start day after task 2 ends
        assert task_dict["task_3"].effective_start_date == date(2024, 1, 11)
    
    def test_resolve_dependencies_circular_deps(self, dependency_resolver):
        """Test circular dependency detection."""
        circular_tasks = [
            ProcessedTask(
                id="task_1",
                name="Task 1",
                description=None,
                timeline=Timeline(date(2024, 1, 1), date(2024, 1, 5)),
                status="not_started",
                priority="medium",
                progress_percent=0,
                dependencies=["task_2"]
            ),
            ProcessedTask(
                id="task_2",
                name="Task 2",
                description=None,
                timeline=Timeline(date(2024, 1, 6), date(2024, 1, 10)),
                status="not_started",
                priority="medium",
                progress_percent=0,
                dependencies=["task_1"]
            )
        ]
        
        with pytest.raises(ValueError, match="Circular dependencies detected"):
            dependency_resolver.resolve_dependencies(circular_tasks)
    
    def test_find_critical_path(self, dependency_resolver, sample_tasks_with_deps):
        """Test critical path identification."""
        # First resolve dependencies
        resolved_tasks = dependency_resolver.resolve_dependencies(sample_tasks_with_deps)
        project_end = date(2024, 1, 20)
        
        critical_path = dependency_resolver.find_critical_path(resolved_tasks, project_end)
        
        # All tasks should have some slack, so critical path might be empty or minimal
        assert isinstance(critical_path, list)
        
        # Verify tasks with zero slack are marked as critical
        for task in resolved_tasks:
            if task.slack_days == 0:
                assert task.is_critical_path
                assert task.id in critical_path


class TestResourceAllocationService:
    """Test cases for ResourceAllocationService."""
    
    @pytest.fixture
    def allocation_service(self):
        """Create a resource allocation service for testing."""
        return ResourceAllocationService()
    
    @pytest.fixture
    def sample_resources(self):
        """Create sample resources for testing."""
        return [
            Resource(id="dev_1", name="Alice Developer", role="Developer"),
            Resource(id="pm_1", name="Bob Manager", role="Project Manager"),
            Resource(id="qa_1", name="Carol Tester", role="QA Engineer")
        ]
    
    @pytest.fixture 
    def sample_processed_tasks(self):
        """Create sample processed tasks with resource assignments."""
        return [
            ProcessedTask(
                id="task_1",
                name="Development",
                description=None,
                timeline=Timeline(date(2024, 1, 1), date(2024, 1, 10)),
                status="not_started",
                priority="high",
                progress_percent=0,
                assigned_resources=["dev_1", "qa_1"],
                dependencies=[]
            ),
            ProcessedTask(
                id="task_2",
                name="Testing",
                description=None,
                timeline=Timeline(date(2024, 1, 11), date(2024, 1, 15)),
                status="not_started",
                priority="medium", 
                progress_percent=0,
                assigned_resources=["qa_1"],
                dependencies=["task_1"]
            ),
            ProcessedTask(
                id="task_3",
                name="Management",
                description=None,
                timeline=Timeline(date(2024, 1, 1), date(2024, 1, 20)),
                status="not_started",
                priority="low",
                progress_percent=0,
                assigned_resources=["pm_1"],
                dependencies=[]
            )
        ]
    
    def test_calculate_resource_allocations(self, allocation_service, sample_resources, sample_processed_tasks):
        """Test resource allocation calculation."""
        project_timeline = Timeline(date(2024, 1, 1), date(2024, 1, 31))
        
        processed_resources = allocation_service.calculate_resource_allocations(
            sample_resources, sample_processed_tasks, project_timeline
        )
        
        assert len(processed_resources) == 3
        
        # Find resources by ID
        resource_dict = {r.id: r for r in processed_resources}
        
        # Developer assigned to 1 task (10 days)
        dev_resource = resource_dict["dev_1"]
        assert len(dev_resource.assigned_tasks) == 1
        assert dev_resource.workload_days == 10
        
        # QA assigned to 2 tasks (10 + 5 = 15 days)
        qa_resource = resource_dict["qa_1"] 
        assert len(qa_resource.assigned_tasks) == 2
        assert qa_resource.workload_days == 15
        
        # PM assigned to 1 task (20 days)
        pm_resource = resource_dict["pm_1"]
        assert len(pm_resource.assigned_tasks) == 1
        assert pm_resource.workload_days == 20
    
    def test_validate_resource_assignments_valid(self, allocation_service, sample_processed_tasks):
        """Test validation of valid resource assignments."""
        available_resources = {"dev_1", "qa_1", "pm_1"}
        
        errors = allocation_service.validate_resource_assignments(
            sample_processed_tasks, available_resources
        )
        
        assert errors == []
    
    def test_validate_resource_assignments_invalid(self, allocation_service, sample_processed_tasks):
        """Test validation catches invalid resource assignments."""
        available_resources = {"dev_1", "qa_1"}  # Missing pm_1
        
        errors = allocation_service.validate_resource_assignments(
            sample_processed_tasks, available_resources
        )
        
        assert len(errors) == 1
        assert "pm_1" in errors[0]
        assert "task_3" in errors[0]
    
    def test_find_overallocated_resources(self, allocation_service):
        """Test identification of over-allocated resources."""
        resources = [
            ProcessedResource(
                id="resource_1", 
                name="Normal Resource",
                utilization_percent=80.0
            ),
            ProcessedResource(
                id="resource_2",
                name="Overallocated Resource", 
                utilization_percent=120.0
            ),
            ProcessedResource(
                id="resource_3",
                name="Fully Allocated Resource",
                utilization_percent=100.0
            )
        ]
        
        overallocated = allocation_service.find_overallocated_resources(resources)
        
        assert len(overallocated) == 1
        assert overallocated[0].id == "resource_2"
        assert overallocated[0].utilization_percent == 120.0


class TestGanttDataProcessor:
    """Test cases for GanttDataProcessor main service."""
    
    @pytest.fixture
    def data_processor(self):
        """Create a Gantt data processor for testing."""
        return GanttDataProcessor()
    
    @pytest.fixture
    def sample_gantt_data(self):
        """Create sample Gantt data for testing."""
        metadata = ProjectMetadata(
            name="Test Project",
            description="A test project",
            start_date=date(2024, 1, 1),
            end_date=date(2024, 1, 31)
        )
        
        resources = [
            Resource(id="dev_1", name="Developer One", role="Developer"),
            Resource(id="qa_1", name="QA One", role="QA Engineer")
        ]
        
        tasks = [
            HierarchicalTask(
                id="task_1",
                name="Development Task",
                type=TaskType.TASK,
                start_date=date(2024, 1, 1),
                end_date=date(2024, 1, 10),
                status=TaskStatus.NOT_STARTED,
                priority=TaskPriority.HIGH,
                assigned_resources=["dev_1"],
                dependencies=[]
            ),
            HierarchicalTask(
                id="task_2",
                name="Testing Task",
                type=TaskType.TASK,
                start_date=date(2024, 1, 11),
                end_date=date(2024, 1, 15),
                status=TaskStatus.NOT_STARTED,
                priority=TaskPriority.MEDIUM,
                assigned_resources=["qa_1"],
                dependencies=["task_1"]
            )
        ]
        
        return GanttData(metadata=metadata, resources=resources, tasks=tasks)
    
    def test_process_gantt_data_success(self, data_processor, sample_gantt_data):
        """Test successful Gantt data processing."""
        processed_tasks, processed_resources, project_timeline = data_processor.process_gantt_data(
            sample_gantt_data
        )
        
        # Verify processed tasks
        assert len(processed_tasks) == 2
        assert all(isinstance(task, ProcessedTask) for task in processed_tasks)
        
        # Verify processed resources
        assert len(processed_resources) == 2
        assert all(isinstance(resource, ProcessedResource) for resource in processed_resources)
        
        # Verify project timeline
        assert isinstance(project_timeline, Timeline)
        assert project_timeline.start_date == date(2024, 1, 1)
        assert project_timeline.end_date == date(2024, 1, 31)
    
    def test_process_gantt_data_no_end_date(self, data_processor, sample_gantt_data):
        """Test processing when project has no explicit end date."""
        # Remove project end date
        sample_gantt_data.metadata.end_date = None
        
        processed_tasks, processed_resources, project_timeline = data_processor.process_gantt_data(
            sample_gantt_data
        )
        
        # End date should be calculated from latest task end date
        expected_end = max(task.end_date for task in sample_gantt_data.tasks)
        assert project_timeline.end_date == expected_end
    
    def test_process_gantt_data_invalid_resources(self, data_processor, sample_gantt_data):
        """Test processing fails with invalid resource references."""
        # Assign a non-existent resource to a task
        sample_gantt_data.tasks[0].assigned_resources = ["invalid_resource"]
        
        with pytest.raises(ValueError, match="Resource validation failed"):
            data_processor.process_gantt_data(sample_gantt_data)
    
    def test_process_gantt_data_circular_dependencies(self, data_processor, sample_gantt_data):
        """Test processing fails with circular task dependencies."""
        # Create circular dependency
        sample_gantt_data.tasks[0].dependencies = ["task_2"]
        
        with pytest.raises(ValueError, match="Circular dependencies detected"):
            data_processor.process_gantt_data(sample_gantt_data)
    
    def test_calculate_project_end_date_no_tasks(self, data_processor):
        """Test project end date calculation with no tasks."""
        result = data_processor._calculate_project_end_date([])
        
        assert result == date.today()
    
    def test_calculate_project_end_date_with_tasks(self, data_processor, sample_gantt_data):
        """Test project end date calculation from task dates."""
        result = data_processor._calculate_project_end_date(sample_gantt_data.tasks)
        
        expected = max(task.end_date for task in sample_gantt_data.tasks)
        assert result == expected
    
    def test_convert_tasks_to_processed(self, data_processor, sample_gantt_data):
        """Test conversion from contract Task to ProcessedTask."""
        processed_tasks = data_processor._convert_tasks_to_processed(sample_gantt_data.tasks)
        
        assert len(processed_tasks) == 2
        
        for i, processed_task in enumerate(processed_tasks):
            original_task = sample_gantt_data.tasks[i]
            
            assert processed_task.id == original_task.id
            assert processed_task.name == original_task.name
            assert processed_task.status == original_task.status.value
            assert processed_task.priority == original_task.priority.value
            assert processed_task.timeline.start_date == original_task.start_date
            assert processed_task.timeline.end_date == original_task.end_date
