"""
Test suite for TimelineCalculator with half-sprint functionality.

Tests the conversion of dates to half-sprint units and timeline header generation
for hierarchical Gantt chart display.
"""

import pytest
from datetime import date, timedelta
from dataclasses import dataclass

from src.data_processing.domain.timeline_calculator import (
    TimelineCalculator, TimelineHeader, HalfSprintPosition
)


@dataclass
class TimelineHeader:
    """Data class for timeline header information."""
    
    label: str
    start_date: date
    end_date: date
    position: int
    unit_type: str


@dataclass
class HalfSprintPosition:
    """Data class for half-sprint position calculations."""
    
    start_position: int
    end_position: int
    duration_half_sprints: int


class TestTimelineCalculator:
    """Test the TimelineCalculator class."""
    
    def test_create_default_timeline_calculator(self):
        """Test creating calculator with default sprint length."""
        calc = TimelineCalculator()
        
        assert calc.sprint_length_weeks == 2
        assert calc.half_sprint_days == 7  # 2 weeks * 7 days / 2
    
    def test_create_custom_timeline_calculator(self):
        """Test creating calculator with custom sprint length."""
        calc = TimelineCalculator(sprint_length_weeks=3)
        
        assert calc.sprint_length_weeks == 3
        assert calc.half_sprint_days == 10  # 3 weeks * 7 days / 2 (rounded down)
    
    def test_date_to_half_sprint_basic(self):
        """Test basic date to half-sprint conversion."""
        calc = TimelineCalculator(sprint_length_weeks=2)
        project_start = date(2024, 1, 1)  # Monday
        
        # Test project start date (should be half-sprint 0)
        half_sprint_num, label = calc.date_to_half_sprint(project_start, project_start)
        assert half_sprint_num == 0
        assert label == "HS 1"  # Half-Sprint 1 (1-indexed for display)
        
        # Test one week later (should be half-sprint 1)
        one_week_later = project_start + timedelta(days=7)
        half_sprint_num, label = calc.date_to_half_sprint(one_week_later, project_start)
        assert half_sprint_num == 1
        assert label == "HS 2"
        
        # Test two weeks later (should be half-sprint 2)  
        two_weeks_later = project_start + timedelta(days=14)
        half_sprint_num, label = calc.date_to_half_sprint(two_weeks_later, project_start)
        assert half_sprint_num == 2
        assert label == "HS 3"
    
    def test_date_to_half_sprint_custom_length(self):
        """Test date conversion with custom sprint length."""
        calc = TimelineCalculator(sprint_length_weeks=3)  # 3-week sprints
        project_start = date(2024, 1, 1)
        
        # Half-sprint should be ~10 days (3 weeks * 7 / 2)
        ten_days_later = project_start + timedelta(days=10)
        half_sprint_num, label = calc.date_to_half_sprint(ten_days_later, project_start)
        assert half_sprint_num == 1
        assert label == "HS 2"
        
        twenty_days_later = project_start + timedelta(days=20)
        half_sprint_num, label = calc.date_to_half_sprint(twenty_days_later, project_start)
        assert half_sprint_num == 2
        assert label == "HS 3"
    
    def test_date_before_project_start(self):
        """Test handling dates before project start."""
        calc = TimelineCalculator()
        project_start = date(2024, 1, 8)  # Week 2
        before_start = date(2024, 1, 1)   # Week 1
        
        half_sprint_num, label = calc.date_to_half_sprint(before_start, project_start)
        assert half_sprint_num == -1
        assert label == "HS 0"  # Before project start
    
    def test_generate_timeline_headers_short_project(self):
        """Test generating timeline headers for a short project."""
        calc = TimelineCalculator(sprint_length_weeks=2)
        start_date = date(2024, 1, 1)
        end_date = date(2024, 1, 21)  # 3 weeks (1.5 sprints)
        
        headers = calc.generate_timeline_headers(start_date, end_date)
        
        # Should have 3 half-sprints
        assert len(headers) == 3
        
        # Validate first header
        assert headers[0].label == "HS 1"
        assert headers[0].start_date == date(2024, 1, 1)
        assert headers[0].end_date == date(2024, 1, 7)
        assert headers[0].position == 0
        assert headers[0].unit_type == "half_sprint"
        
        # Validate second header
        assert headers[1].label == "HS 2"
        assert headers[1].start_date == date(2024, 1, 8)
        assert headers[1].end_date == date(2024, 1, 14)
        assert headers[1].position == 1
        
        # Validate third header
        assert headers[2].label == "HS 3"
        assert headers[2].start_date == date(2024, 1, 15)
        assert headers[2].end_date == date(2024, 1, 21)
        assert headers[2].position == 2
    
    def test_generate_timeline_headers_long_project(self):
        """Test generating timeline headers for a longer project."""
        calc = TimelineCalculator(sprint_length_weeks=2)
        start_date = date(2024, 1, 1)
        end_date = date(2024, 3, 31)  # ~13 weeks (6.5 sprints)
        
        headers = calc.generate_timeline_headers(start_date, end_date)
        
        # Should have 13 half-sprints (6.5 * 2)
        assert len(headers) == 13
        
        # Validate first and last headers
        assert headers[0].label == "HS 1"
        assert headers[0].start_date == date(2024, 1, 1)
        
        assert headers[-1].label == "HS 13"
        assert headers[-1].end_date == date(2024, 3, 31)
    
    def test_calculate_task_position_single_half_sprint(self):
        """Test calculating task position for task within single half-sprint."""
        calc = TimelineCalculator(sprint_length_weeks=2)
        timeline_start = date(2024, 1, 1)
        
        # Task that starts and ends in first half-sprint
        task_start = date(2024, 1, 2)
        task_end = date(2024, 1, 5)
        
        start_pos, end_pos = calc.calculate_task_position(
            task_start, task_end, timeline_start
        )
        
        assert start_pos == 0  # First half-sprint
        assert end_pos == 0    # Same half-sprint
    
    def test_calculate_task_position_multiple_half_sprints(self):
        """Test calculating task position spanning multiple half-sprints."""
        calc = TimelineCalculator(sprint_length_weeks=2)
        timeline_start = date(2024, 1, 1)
        
        # Task spanning from HS 1 to HS 3
        task_start = date(2024, 1, 3)   # HS 1
        task_end = date(2024, 1, 17)    # HS 3
        
        start_pos, end_pos = calc.calculate_task_position(
            task_start, task_end, timeline_start
        )
        
        assert start_pos == 0  # First half-sprint
        assert end_pos == 2    # Third half-sprint
    
    def test_calculate_task_position_exact_boundaries(self):
        """Test task positions that align exactly with half-sprint boundaries."""
        calc = TimelineCalculator(sprint_length_weeks=2)
        timeline_start = date(2024, 1, 1)  # Monday
        
        # Task that starts exactly at HS 2 boundary
        task_start = date(2024, 1, 8)   # Second Monday (HS 2 start)
        task_end = date(2024, 1, 14)    # Second Sunday (HS 2 end)
        
        start_pos, end_pos = calc.calculate_task_position(
            task_start, task_end, timeline_start
        )
        
        assert start_pos == 1  # Second half-sprint
        assert end_pos == 1    # Same half-sprint


class TestTimelineCalculatorEdgeCases:
    """Test edge cases and error conditions."""
    
    def test_zero_duration_task(self):
        """Test task with same start and end date."""
        calc = TimelineCalculator()
        timeline_start = date(2024, 1, 1)
        
        task_date = date(2024, 1, 5)
        start_pos, end_pos = calc.calculate_task_position(
            task_date, task_date, timeline_start
        )
        
        assert start_pos == end_pos
        assert start_pos == 0  # First half-sprint
    
    def test_invalid_sprint_length(self):
        """Test handling of invalid sprint length."""
        with pytest.raises(ValueError, match="Sprint length must be positive"):
            TimelineCalculator(sprint_length_weeks=0)
        
        with pytest.raises(ValueError, match="Sprint length must be positive"):
            TimelineCalculator(sprint_length_weeks=-1)
    
    def test_task_end_before_start(self):
        """Test handling task with end date before start date."""
        calc = TimelineCalculator()
        timeline_start = date(2024, 1, 1)
        
        with pytest.raises(ValueError, match="Task end date cannot be before start date"):
            calc.calculate_task_position(
                date(2024, 1, 10),  # start
                date(2024, 1, 5),   # end (before start)
                timeline_start
            )
    
    def test_empty_date_range_timeline(self):
        """Test timeline generation with invalid date range."""
        calc = TimelineCalculator()
        
        with pytest.raises(ValueError, match="End date cannot be before start date"):
            calc.generate_timeline_headers(
                date(2024, 1, 10),  # start
                date(2024, 1, 5)    # end (before start)
            )


class TestTimelineCalculatorIntegration:
    """Test integration scenarios with realistic project data."""
    
    def test_realistic_project_timeline(self):
        """Test with realistic 6-month project timeline."""
        calc = TimelineCalculator(sprint_length_weeks=2)
        project_start = date(2024, 1, 1)
        project_end = date(2024, 6, 30)  # 6 months
        
        headers = calc.generate_timeline_headers(project_start, project_end)
        
        # 6 months ≈ 26 weeks ≈ 13 sprints ≈ 26 half-sprints
        assert len(headers) >= 25  # Allow some variance for exact date calculations
        assert len(headers) <= 27
        
        # Validate timeline coverage
        assert headers[0].start_date == project_start
        assert headers[-1].end_date >= project_end or abs((headers[-1].end_date - project_end).days) <= 7  # Within a week
    
    def test_multiple_tasks_positioning(self):
        """Test positioning multiple tasks in timeline."""
        calc = TimelineCalculator(sprint_length_weeks=2)
        timeline_start = date(2024, 1, 1)
        
        # Task 1: Short task in first half-sprint
        task1_start_pos, task1_end_pos = calc.calculate_task_position(
            date(2024, 1, 2), date(2024, 1, 4), timeline_start
        )
        
        # Task 2: Long task spanning multiple half-sprints
        task2_start_pos, task2_end_pos = calc.calculate_task_position(
            date(2024, 1, 5), date(2024, 1, 20), timeline_start
        )
        
        # Task 3: Task starting in second half-sprint
        task3_start_pos, task3_end_pos = calc.calculate_task_position(
            date(2024, 1, 10), date(2024, 1, 15), timeline_start
        )
        
        # Validate positioning
        assert task1_start_pos == 0 and task1_end_pos == 0  # HS 1 only
        assert task2_start_pos == 0 and task2_end_pos == 2  # HS 1 to HS 3
        assert task3_start_pos == 1 and task3_end_pos == 2  # HS 2 to HS 3
        
        # Validate ordering
        assert task1_start_pos <= task2_start_pos
        assert task2_start_pos <= task3_start_pos
