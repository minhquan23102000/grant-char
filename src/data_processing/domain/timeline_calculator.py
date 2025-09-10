"""
Timeline calculator for half-sprint based Gantt chart timeline generation.

This module provides the TimelineCalculator class for converting dates to 
half-sprint units and generating timeline headers for hierarchical Gantt charts.
"""

from datetime import date, timedelta
from dataclasses import dataclass
from typing import NamedTuple

from loguru import logger


@dataclass
class TimelineHeader:
    """Data class representing a timeline header for display."""
    
    label: str
    start_date: date
    end_date: date
    position: int
    unit_type: str


class HalfSprintPosition(NamedTuple):
    """Named tuple for half-sprint position calculations."""
    
    start_position: int
    end_position: int
    duration_half_sprints: int


class TimelineCalculator:
    """
    Calculate half-sprint based timeline groupings for Gantt charts.
    
    This calculator converts dates to half-sprint units and provides utilities
    for generating timeline headers and positioning tasks within the timeline.
    """
    
    def __init__(self, sprint_length_weeks: int = 2):
        """
        Initialize timeline calculator with sprint configuration.
        
        Args:
            sprint_length_weeks: Length of a sprint in weeks (default: 2)
            
        Raises:
            ValueError: If sprint_length_weeks is not positive
            
        Example:
            >>> calc = TimelineCalculator(sprint_length_weeks=2)
            >>> half_sprint_num, label = calc.date_to_half_sprint(
            ...     date(2024, 1, 8), date(2024, 1, 1)
            ... )
            >>> print(f"{half_sprint_num}: {label}")  # 1: HS 2
        """
        if sprint_length_weeks <= 0:
            raise ValueError("Sprint length must be positive")
        
        self.sprint_length_weeks = sprint_length_weeks
        self.half_sprint_days = (sprint_length_weeks * 7) // 2
        
        logger.debug(
            f"Created TimelineCalculator: {sprint_length_weeks} week sprints, "
            f"{self.half_sprint_days} days per half-sprint"
        )
    
    def date_to_half_sprint(self, target_date: date, project_start: date) -> tuple[int, str]:
        """
        Convert a date to half-sprint number and display label.
        
        Args:
            target_date: Date to convert to half-sprint
            project_start: Project start date for reference
            
        Returns:
            Tuple of (half_sprint_number, display_label)
            Half-sprint numbers are 0-indexed, labels are 1-indexed for display
            
        Example:
            >>> calc = TimelineCalculator()
            >>> half_sprint, label = calc.date_to_half_sprint(
            ...     date(2024, 1, 8), date(2024, 1, 1)
            ... )
            >>> print(half_sprint, label)  # 1, "HS 2"
        """
        days_from_start = (target_date - project_start).days
        
        if days_from_start < 0:
            # Date before project start
            half_sprint_num = -1
            label = "HS 0"
        else:
            half_sprint_num = days_from_start // self.half_sprint_days
            label = f"HS {half_sprint_num + 1}"  # 1-indexed for display
        
        logger.debug(
            f"Date {target_date} is in half-sprint {half_sprint_num} ({label})"
        )
        
        return half_sprint_num, label
    
    def generate_timeline_headers(self, start_date: date, end_date: date) -> list[TimelineHeader]:
        """
        Generate half-sprint timeline headers for the given date range.
        
        Args:
            start_date: Timeline start date
            end_date: Timeline end date
            
        Returns:
            List of TimelineHeader objects covering the date range
            
        Raises:
            ValueError: If end_date is before start_date
            
        Example:
            >>> calc = TimelineCalculator()
            >>> headers = calc.generate_timeline_headers(
            ...     date(2024, 1, 1), date(2024, 1, 21)
            ... )
            >>> len(headers)  # 3 half-sprints
            3
        """
        if end_date < start_date:
            raise ValueError("End date cannot be before start date")
        
        headers: list[TimelineHeader] = []
        current_date = start_date
        position = 0
        
        while current_date <= end_date:
            # Calculate half-sprint end date
            half_sprint_end = current_date + timedelta(days=self.half_sprint_days - 1)
            
            # Don't exceed the project end date
            if half_sprint_end > end_date:
                half_sprint_end = end_date
            
            # Generate label
            _, label = self.date_to_half_sprint(current_date, start_date)
            
            # Create header
            header = TimelineHeader(
                label=label,
                start_date=current_date,
                end_date=half_sprint_end,
                position=position,
                unit_type="half_sprint"
            )
            headers.append(header)
            
            logger.debug(
                f"Generated timeline header: {label} "
                f"({current_date} to {half_sprint_end})"
            )
            
            # Move to next half-sprint
            current_date = half_sprint_end + timedelta(days=1)
            position += 1
            
            # Prevent infinite loop in edge cases
            if len(headers) > 100:  # Reasonable upper limit
                logger.warning(
                    f"Timeline generation exceeded 100 headers for range "
                    f"{start_date} to {end_date}"
                )
                break
        
        logger.info(f"Generated {len(headers)} timeline headers")
        return headers
    
    def calculate_task_position(
        self, 
        task_start: date, 
        task_end: date, 
        timeline_start: date
    ) -> tuple[int, int]:
        """
        Calculate task bar position in half-sprint units.
        
        Args:
            task_start: Task start date
            task_end: Task end date  
            timeline_start: Timeline reference start date
            
        Returns:
            Tuple of (start_position, end_position) in half-sprint units
            
        Raises:
            ValueError: If task_end is before task_start
            
        Example:
            >>> calc = TimelineCalculator()
            >>> start_pos, end_pos = calc.calculate_task_position(
            ...     date(2024, 1, 5), date(2024, 1, 20), date(2024, 1, 1)
            ... )
            >>> print(f"Task spans from HS {start_pos+1} to HS {end_pos+1}")
        """
        if task_end < task_start:
            raise ValueError("Task end date cannot be before start date")
        
        start_half_sprint, _ = self.date_to_half_sprint(task_start, timeline_start)
        end_half_sprint, _ = self.date_to_half_sprint(task_end, timeline_start)
        
        # Ensure non-negative positions
        start_position = max(0, start_half_sprint)
        end_position = max(0, end_half_sprint)
        
        logger.debug(
            f"Task position: {task_start} to {task_end} = "
            f"HS {start_position} to HS {end_position}"
        )
        
        return start_position, end_position
    
    def calculate_half_sprint_duration(self, task_start: date, task_end: date) -> int:
        """
        Calculate task duration in half-sprint units.
        
        Args:
            task_start: Task start date
            task_end: Task end date
            
        Returns:
            Duration in half-sprint units (minimum 1)
            
        Example:
            >>> calc = TimelineCalculator()
            >>> duration = calc.calculate_half_sprint_duration(
            ...     date(2024, 1, 1), date(2024, 1, 14)
            ... )
            >>> print(f"Task duration: {duration} half-sprints")  # 2
        """
        if task_end < task_start:
            return 0
        
        duration_days = (task_end - task_start).days + 1  # Inclusive
        duration_half_sprints = max(1, (duration_days + self.half_sprint_days - 1) // self.half_sprint_days)
        
        logger.debug(
            f"Task duration: {duration_days} days = {duration_half_sprints} half-sprints"
        )
        
        return duration_half_sprints
    
    def get_half_sprint_boundaries(self, half_sprint_num: int, timeline_start: date) -> tuple[date, date]:
        """
        Get the start and end dates for a given half-sprint number.
        
        Args:
            half_sprint_num: Half-sprint number (0-indexed)
            timeline_start: Timeline reference start date
            
        Returns:
            Tuple of (start_date, end_date) for the half-sprint
            
        Example:
            >>> calc = TimelineCalculator()
            >>> start, end = calc.get_half_sprint_boundaries(1, date(2024, 1, 1))
            >>> print(f"HS 2: {start} to {end}")
        """
        start_offset = half_sprint_num * self.half_sprint_days
        end_offset = start_offset + self.half_sprint_days - 1
        
        hs_start = timeline_start + timedelta(days=start_offset)
        hs_end = timeline_start + timedelta(days=end_offset)
        
        return hs_start, hs_end


# Export the main class and data structures
__all__ = [
    "TimelineCalculator",
    "TimelineHeader", 
    "HalfSprintPosition"
]
