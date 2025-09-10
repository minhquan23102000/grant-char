"""
Unit tests for DataProcessing domain entities.

Tests core business entities including Timeline, ProcessedTask, and ProcessedResource
with comprehensive edge case coverage.
"""

import pytest
from datetime import date, timedelta

from src.data_processing.domain.entities import Timeline, ProcessedTask, ProcessedResource


class TestTimeline:
    """Test cases for Timeline value object."""
    
    def test_timeline_creation_success(self):
        """Test successful timeline creation with valid dates."""
        start = date(2024, 1, 1)
        end = date(2024, 1, 31)
        
        timeline = Timeline(start_date=start, end_date=end)
        
        assert timeline.start_date == start
        assert timeline.end_date == end
        assert timeline.duration_days == 31
    
    def test_timeline_creation_same_date(self):
        """Test timeline creation with same start and end date."""
        same_date = date(2024, 1, 15)
        
        timeline = Timeline(start_date=same_date, end_date=same_date)
        
        assert timeline.duration_days == 1
    
    def test_timeline_creation_invalid_dates(self):
        """Test timeline creation fails with end date before start date."""
        start = date(2024, 1, 31)
        end = date(2024, 1, 1)
        
        with pytest.raises(ValueError, match="End date cannot be before start date"):
            Timeline(start_date=start, end_date=end)
    
    def test_timeline_overlaps_with_success(self):
        """Test timeline overlap detection."""
        timeline1 = Timeline(start_date=date(2024, 1, 1), end_date=date(2024, 1, 15))
        timeline2 = Timeline(start_date=date(2024, 1, 10), end_date=date(2024, 1, 25))
        timeline3 = Timeline(start_date=date(2024, 1, 20), end_date=date(2024, 1, 31))
        
        assert timeline1.overlaps_with(timeline2)
        assert timeline2.overlaps_with(timeline1)
        assert timeline2.overlaps_with(timeline3)
        assert not timeline1.overlaps_with(timeline3)
    
    def test_timeline_contains_date(self):
        """Test date containment checking."""
        timeline = Timeline(start_date=date(2024, 1, 1), end_date=date(2024, 1, 31))
        
        assert timeline.contains_date(date(2024, 1, 1))   # Start date
        assert timeline.contains_date(date(2024, 1, 15))  # Middle date
        assert timeline.contains_date(date(2024, 1, 31))  # End date
        assert not timeline.contains_date(date(2023, 12, 31))  # Before start
        assert not timeline.contains_date(date(2024, 2, 1))    # After end
    
    def test_timeline_extend_to_include(self):
        """Test timeline extension to include target date."""
        original = Timeline(start_date=date(2024, 1, 10), end_date=date(2024, 1, 20))
        
        # Extend before start
        extended_before = original.extend_to_include(date(2024, 1, 5))
        assert extended_before.start_date == date(2024, 1, 5)
        assert extended_before.end_date == date(2024, 1, 20)
        
        # Extend after end
        extended_after = original.extend_to_include(date(2024, 1, 25))
        assert extended_after.start_date == date(2024, 1, 10)
        assert extended_after.end_date == date(2024, 1, 25)
        
        # Date already included
        same_timeline = original.extend_to_include(date(2024, 1, 15))
        assert same_timeline.start_date == original.start_date
        assert same_timeline.end_date == original.end_date


class TestProcessedTask:
    """Test cases for ProcessedTask domain entity."""
    
    @pytest.fixture
    def sample_timeline(self):
        """Create a sample timeline for testing."""
        return Timeline(start_date=date(2024, 1, 1), end_date=date(2024, 1, 10))
    
    @pytest.fixture
    def sample_task(self, sample_timeline):
        """Create a sample processed task for testing."""
        return ProcessedTask(
            id="task_1",
            name="Test Task",
            description="A test task",
            timeline=sample_timeline,
            status="not_started",
            priority="medium",
            progress_percent=0,
            assigned_resources=["resource_1"],
            dependencies=["task_0"]
        )
    
    def test_processed_task_creation(self, sample_task, sample_timeline):
        """Test successful processed task creation."""
        assert sample_task.id == "task_1"
        assert sample_task.name == "Test Task"
        assert sample_task.timeline == sample_timeline
        assert sample_task.duration_days == 10
        assert sample_task.effective_start_date == sample_timeline.start_date
        assert sample_task.effective_end_date == sample_timeline.end_date
    
    def test_task_completion_status(self, sample_task):
        """Test task completion status detection."""
        # Not completed initially
        assert not sample_task.is_completed
        
        # Completed by progress
        sample_task.progress_percent = 100
        assert sample_task.is_completed
        
        # Completed by status
        sample_task.progress_percent = 50
        sample_task.status = "completed"
        assert sample_task.is_completed
    
    def test_task_blocked_status(self, sample_task):
        """Test task blocked status detection."""
        assert not sample_task.is_blocked
        
        sample_task.status = "blocked"
        assert sample_task.is_blocked
    
    def test_task_overdue_status(self, sample_task):
        """Test task overdue status calculation."""
        # Task in future - not overdue
        future_timeline = Timeline(
            start_date=date.today() + timedelta(days=10),
            end_date=date.today() + timedelta(days=20)
        )
        sample_task.timeline = future_timeline
        sample_task.effective_end_date = future_timeline.end_date
        assert not sample_task.is_overdue
        
        # Task in past and not completed - overdue
        past_timeline = Timeline(
            start_date=date.today() - timedelta(days=20),
            end_date=date.today() - timedelta(days=10)
        )
        sample_task.timeline = past_timeline
        sample_task.effective_end_date = past_timeline.end_date
        sample_task.progress_percent = 50
        assert sample_task.is_overdue
        
        # Task in past but completed - not overdue
        sample_task.progress_percent = 100
        assert not sample_task.is_overdue
    
    def test_calculate_slack(self, sample_task):
        """Test slack calculation for task."""
        project_end = date(2024, 1, 20)
        
        slack = sample_task.calculate_slack(project_end)
        
        assert slack == 10  # 20 - 10 = 10 days slack
        assert sample_task.slack_days == 10
    
    def test_calculate_slack_negative(self, sample_task):
        """Test slack calculation when task extends beyond project end."""
        project_end = date(2024, 1, 5)  # Before task end date
        
        slack = sample_task.calculate_slack(project_end)
        
        assert slack == 0  # Negative slack is clamped to 0
        assert sample_task.slack_days == 0
    
    def test_update_effective_dates_success(self, sample_task):
        """Test successful effective date updates."""
        new_start = date(2024, 1, 5)
        new_end = date(2024, 1, 15)
        
        sample_task.update_effective_dates(new_start, new_end)
        
        assert sample_task.effective_start_date == new_start
        assert sample_task.effective_end_date == new_end
    
    def test_update_effective_dates_invalid(self, sample_task):
        """Test effective date update fails with invalid dates."""
        new_start = date(2024, 1, 15)
        new_end = date(2024, 1, 10)  # End before start
        
        with pytest.raises(ValueError, match="Effective end date cannot be before start date"):
            sample_task.update_effective_dates(new_start, new_end)
    
    def test_can_start_on_success(self, sample_task):
        """Test successful task start date validation."""
        target_date = date(2024, 1, 5)
        completed_deps = {"task_0"}
        
        result = sample_task.can_start_on(target_date, completed_deps)
        
        assert result is True
    
    def test_can_start_on_missing_dependencies(self, sample_task):
        """Test task cannot start with missing dependencies."""
        target_date = date(2024, 1, 5)
        completed_deps = set()  # No completed dependencies
        
        result = sample_task.can_start_on(target_date, completed_deps)
        
        assert result is False
    
    def test_can_start_on_too_early(self, sample_task):
        """Test task cannot start before planned start date."""
        target_date = date(2023, 12, 15)  # Before planned start
        completed_deps = {"task_0"}
        
        result = sample_task.can_start_on(target_date, completed_deps)
        
        assert result is False
    
    def test_can_start_on_blocked(self, sample_task):
        """Test blocked task cannot start."""
        target_date = date(2024, 1, 5)
        completed_deps = {"task_0"}
        sample_task.status = "blocked"
        
        result = sample_task.can_start_on(target_date, completed_deps)
        
        assert result is False


class TestProcessedResource:
    """Test cases for ProcessedResource domain entity."""
    
    @pytest.fixture
    def sample_resource(self):
        """Create a sample processed resource for testing."""
        return ProcessedResource(
            id="resource_1",
            name="John Doe",
            role="Developer",
            email="john@example.com"
        )
    
    def test_processed_resource_creation(self, sample_resource):
        """Test successful processed resource creation."""
        assert sample_resource.id == "resource_1"
        assert sample_resource.name == "John Doe"
        assert sample_resource.role == "Developer"
        assert sample_resource.email == "john@example.com"
        assert sample_resource.assigned_tasks == []
        assert sample_resource.workload_days == 0
        assert sample_resource.utilization_percent == 0.0
    
    def test_resource_overallocation_detection(self, sample_resource):
        """Test resource over-allocation detection."""
        assert not sample_resource.is_overallocated
        
        sample_resource.utilization_percent = 120.0
        assert sample_resource.is_overallocated
        
        sample_resource.utilization_percent = 100.0
        assert not sample_resource.is_overallocated
    
    def test_available_capacity_calculation(self, sample_resource):
        """Test available capacity calculation."""
        assert sample_resource.available_capacity_percent == 100.0
        
        sample_resource.utilization_percent = 75.0
        assert sample_resource.available_capacity_percent == 25.0
        
        sample_resource.utilization_percent = 120.0
        assert sample_resource.available_capacity_percent == 0.0
    
    def test_calculate_workload(self, sample_resource):
        """Test workload calculation from task durations."""
        sample_resource.assigned_tasks = ["task_1", "task_2", "task_3"]
        task_durations = {"task_1": 5, "task_2": 10, "task_3": 3}
        
        sample_resource.calculate_workload(task_durations)
        
        assert sample_resource.workload_days == 18
    
    def test_calculate_workload_missing_tasks(self, sample_resource):
        """Test workload calculation with missing task duration data."""
        sample_resource.assigned_tasks = ["task_1", "task_2"]
        task_durations = {"task_1": 5}  # task_2 missing
        
        sample_resource.calculate_workload(task_durations)
        
        assert sample_resource.workload_days == 5
    
    def test_calculate_utilization(self, sample_resource):
        """Test utilization calculation."""
        sample_resource.workload_days = 20
        project_duration = 40
        
        sample_resource.calculate_utilization(project_duration)
        
        assert sample_resource.utilization_percent == 50.0
    
    def test_calculate_utilization_zero_project_duration(self, sample_resource):
        """Test utilization calculation with zero project duration."""
        sample_resource.workload_days = 20
        project_duration = 0
        
        sample_resource.calculate_utilization(project_duration)
        
        assert sample_resource.utilization_percent == 0.0
    
    def test_assign_task(self, sample_resource):
        """Test task assignment to resource."""
        sample_resource.assign_task("task_1")
        
        assert "task_1" in sample_resource.assigned_tasks
        assert len(sample_resource.assigned_tasks) == 1
        
        # Assigning same task again should not duplicate
        sample_resource.assign_task("task_1")
        assert len(sample_resource.assigned_tasks) == 1
    
    def test_unassign_task(self, sample_resource):
        """Test task unassignment from resource."""
        sample_resource.assigned_tasks = ["task_1", "task_2"]
        
        sample_resource.unassign_task("task_1")
        
        assert "task_1" not in sample_resource.assigned_tasks
        assert "task_2" in sample_resource.assigned_tasks
        
        # Unassigning non-existent task should not error
        sample_resource.unassign_task("task_3")
        assert len(sample_resource.assigned_tasks) == 1
