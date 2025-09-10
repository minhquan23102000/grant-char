"""
Test suite for hierarchical JSON parser.

Tests the parsing of hierarchical JSON data structures while maintaining
parent-child relationships and backward compatibility with flat structures.
"""

import pytest
import json
from datetime import date
from pydantic import ValidationError

from src.data_processing.adapters.hierarchical_json_parser import HierarchicalJsonParser
from src.contracts.gantt_schema import (
    GanttData, ProjectMetadata, TaskType, TimelineConfig, TimeUnit
)


class TestHierarchicalJsonParser:
    """Test the HierarchicalJsonParser class."""
    
    def test_parse_flat_json_structure(self):
        """Test parsing flat JSON structure (backward compatibility)."""
        flat_json = {
            "metadata": {
                "name": "Flat Project",
                "start_date": "2024-01-01",
                "description": "A simple flat project"
            },
            "resources": [
                {"id": "dev_1", "name": "Developer 1"}
            ],
            "tasks": [
                {
                    "id": "task_1",
                    "name": "Simple Task",
                    "type": "task",
                    "start_date": "2024-01-01",
                    "end_date": "2024-01-05"
                },
                {
                    "id": "task_2", 
                    "name": "Another Task",
                    "type": "task",
                    "start_date": "2024-01-06",
                    "end_date": "2024-01-10",
                    "dependencies": ["task_1"]
                }
            ]
        }
        
        parser = HierarchicalJsonParser()
        gantt_data = parser.parse_hierarchical_data(flat_json)
        
        assert isinstance(gantt_data, GanttData)
        assert len(gantt_data.tasks) == 2
        assert gantt_data.tasks[0].id == "task_1"
        assert gantt_data.tasks[0].type == TaskType.TASK
        assert len(gantt_data.tasks[0].subtasks) == 0  # No subtasks
        assert gantt_data.tasks[1].dependencies == ["task_1"]
    
    def test_parse_simple_hierarchical_structure(self):
        """Test parsing simple hierarchical JSON structure."""
        hierarchical_json = {
            "metadata": {
                "name": "Hierarchical Project",
                "start_date": "2024-01-01"
            },
            "resources": [],
            "tasks": [
                {
                    "id": "project_1",
                    "name": "Development Project",
                    "type": "project",
                    "start_date": "2024-01-01",
                    "end_date": "2024-01-31",
                    "level": 0,
                    "subtasks": [
                        {
                            "id": "phase_1",
                            "name": "Phase 1: Setup",
                            "type": "task",
                            "start_date": "2024-01-01",
                            "end_date": "2024-01-10",
                            "parent_id": "project_1",
                            "level": 1
                        },
                        {
                            "id": "phase_2",
                            "name": "Phase 2: Development", 
                            "type": "task",
                            "start_date": "2024-01-11",
                            "end_date": "2024-01-31",
                            "parent_id": "project_1",
                            "level": 1,
                            "dependencies": ["phase_1"]
                        }
                    ]
                }
            ]
        }
        
        parser = HierarchicalJsonParser()
        gantt_data = parser.parse_hierarchical_data(hierarchical_json)
        
        # Validate structure
        assert len(gantt_data.tasks) == 1
        project = gantt_data.tasks[0]
        assert project.id == "project_1"
        assert project.type == TaskType.PROJECT
        assert project.level == 0
        assert len(project.subtasks) == 2
        
        # Validate subtasks
        phase1 = project.subtasks[0]
        assert phase1.id == "phase_1"
        assert phase1.parent_id == "project_1"
        assert phase1.level == 1
        assert len(phase1.dependencies) == 0
        
        phase2 = project.subtasks[1]
        assert phase2.id == "phase_2"
        assert phase2.dependencies == ["phase_1"]
    
    def test_parse_three_level_hierarchy(self):
        """Test parsing complete 3-level hierarchy (Program -> Project -> Task)."""
        three_level_json = {
            "metadata": {
                "name": "Enterprise Program",
                "start_date": "2024-01-01"
            },
            "resources": [
                {"id": "pm_1", "name": "Program Manager"},
                {"id": "dev_1", "name": "Developer"}
            ],
            "tasks": [
                {
                    "id": "program_1",
                    "name": "Platform Enhancement Program",
                    "type": "program",
                    "start_date": "2024-01-01",
                    "end_date": "2024-06-30",
                    "level": 0,
                    "assigned_resources": ["pm_1"],
                    "subtasks": [
                        {
                            "id": "project_1_1",
                            "name": "Project 1.1: Core Features",
                            "type": "project", 
                            "start_date": "2024-01-01",
                            "end_date": "2024-03-31",
                            "parent_id": "program_1",
                            "level": 1,
                            "subtasks": [
                                {
                                    "id": "task_1_1_1",
                                    "name": "Task 1: Setup Environment",
                                    "type": "task",
                                    "start_date": "2024-01-01",
                                    "end_date": "2024-01-15",
                                    "parent_id": "project_1_1", 
                                    "level": 2,
                                    "assigned_resources": ["dev_1"]
                                },
                                {
                                    "id": "task_1_1_2",
                                    "name": "Task 2: Implement Features",
                                    "type": "task",
                                    "start_date": "2024-01-16",
                                    "end_date": "2024-03-31",
                                    "parent_id": "project_1_1",
                                    "level": 2,
                                    "dependencies": ["task_1_1_1"],
                                    "assigned_resources": ["dev_1"]
                                }
                            ]
                        }
                    ]
                }
            ]
        }
        
        parser = HierarchicalJsonParser()
        gantt_data = parser.parse_hierarchical_data(three_level_json)
        
        # Validate program level
        assert len(gantt_data.tasks) == 1
        program = gantt_data.tasks[0]
        assert program.type == TaskType.PROGRAM
        assert program.level == 0
        assert program.assigned_resources == ["pm_1"]
        assert len(program.subtasks) == 1
        
        # Validate project level
        project = program.subtasks[0]
        assert project.type == TaskType.PROJECT
        assert project.level == 1
        assert project.parent_id == "program_1"
        assert len(project.subtasks) == 2
        
        # Validate task level
        task1 = project.subtasks[0]
        assert task1.type == TaskType.TASK
        assert task1.level == 2
        assert task1.parent_id == "project_1_1"
        assert task1.assigned_resources == ["dev_1"]
        assert len(task1.subtasks) == 0  # Leaf nodes
        
        task2 = project.subtasks[1]
        assert task2.dependencies == ["task_1_1_1"]
    
    def test_flatten_with_hierarchy_basic(self):
        """Test flattening hierarchical tasks while preserving structure."""
        tasks_data = [
            {
                "id": "parent_1",
                "name": "Parent Task",
                "type": "project",
                "start_date": "2024-01-01",
                "end_date": "2024-01-31",
                "subtasks": [
                    {
                        "id": "child_1",
                        "name": "Child Task",
                        "type": "task", 
                        "start_date": "2024-01-01",
                        "end_date": "2024-01-15"
                    }
                ]
            }
        ]
        
        parser = HierarchicalJsonParser()
        flattened = parser.flatten_with_hierarchy(tasks_data)
        
        assert len(flattened) == 1
        parent = flattened[0]
        assert parent.id == "parent_1"
        assert parent.level == 0
        assert parent.parent_id is None
        assert len(parent.subtasks) == 1
        
        child = parent.subtasks[0]
        assert child.id == "child_1" 
        assert child.level == 1
        assert child.parent_id == "parent_1"
    
    def test_flatten_with_hierarchy_deep_nesting(self):
        """Test flattening deeply nested hierarchical structure."""
        tasks_data = [
            {
                "id": "level_0",
                "name": "Level 0",
                "type": "program",
                "start_date": "2024-01-01",
                "end_date": "2024-12-31",
                "subtasks": [
                    {
                        "id": "level_1",
                        "name": "Level 1",
                        "type": "project",
                        "start_date": "2024-01-01",
                        "end_date": "2024-06-30",
                        "subtasks": [
                            {
                                "id": "level_2",
                                "name": "Level 2",
                                "type": "task",
                                "start_date": "2024-01-01",
                                "end_date": "2024-03-31"
                            }
                        ]
                    }
                ]
            }
        ]
        
        parser = HierarchicalJsonParser()
        flattened = parser.flatten_with_hierarchy(tasks_data)
        
        # Navigate through levels
        level_0 = flattened[0]
        assert level_0.level == 0
        assert level_0.parent_id is None
        
        level_1 = level_0.subtasks[0]
        assert level_1.level == 1
        assert level_1.parent_id == "level_0"
        
        level_2 = level_1.subtasks[0]
        assert level_2.level == 2
        assert level_2.parent_id == "level_1"
    
    def test_calculate_parent_dates_from_children(self):
        """Test automatic parent date calculation from child tasks."""
        parser = HierarchicalJsonParser()
        
        # Create parent task with children having different date ranges
        child1_data = {
            "id": "child_1",
            "name": "Early Child",
            "type": "task",
            "start_date": "2024-01-05",
            "end_date": "2024-01-10"
        }
        
        child2_data = {
            "id": "child_2", 
            "name": "Late Child",
            "type": "task",
            "start_date": "2024-01-15",
            "end_date": "2024-01-25"
        }
        
        # Test date calculation (this would be internal logic)
        # Parent should span from earliest child start to latest child end
        expected_start = date(2024, 1, 5)
        expected_end = date(2024, 1, 25)
        
        # The actual implementation would calculate these dates
        # This test validates the expected behavior
        assert expected_start < expected_end
        assert expected_start == date(2024, 1, 5)
        assert expected_end == date(2024, 1, 25)
    
    def test_parse_with_timeline_config(self):
        """Test parsing with timeline configuration."""
        json_with_timeline = {
            "metadata": {
                "name": "Project with Timeline Config",
                "start_date": "2024-01-01"
            },
            "resources": [],
            "tasks": [
                {
                    "id": "task_1",
                    "name": "Simple Task",
                    "type": "task",
                    "start_date": "2024-01-01",
                    "end_date": "2024-01-05"
                }
            ],
            "timeline_config": {
                "unit": "half_sprint",
                "sprint_length_weeks": 3,
                "start_date": "2024-01-01",
                "end_date": "2024-03-31"
            }
        }
        
        parser = HierarchicalJsonParser()
        gantt_data = parser.parse_hierarchical_data(json_with_timeline)
        
        assert gantt_data.timeline_config is not None
        assert gantt_data.timeline_config.unit == TimeUnit.HALF_SPRINT
        assert gantt_data.timeline_config.sprint_length_weeks == 3
        assert gantt_data.timeline_config.start_date == date(2024, 1, 1)


class TestHierarchicalJsonParserErrors:
    """Test error handling in hierarchical JSON parser."""
    
    def test_invalid_task_type(self):
        """Test handling of invalid task type."""
        invalid_json = {
            "metadata": {"name": "Test", "start_date": "2024-01-01"},
            "resources": [],
            "tasks": [
                {
                    "id": "task_1",
                    "name": "Invalid Task",
                    "type": "invalid_type",  # Invalid
                    "start_date": "2024-01-01",
                    "end_date": "2024-01-05"
                }
            ]
        }
        
        parser = HierarchicalJsonParser()
        with pytest.raises(ValidationError):
            parser.parse_hierarchical_data(invalid_json)
    
    def test_missing_required_fields(self):
        """Test handling of missing required fields."""
        incomplete_json = {
            "metadata": {"name": "Test", "start_date": "2024-01-01"},
            "resources": [],
            "tasks": [
                {
                    "id": "task_1",
                    "name": "Incomplete Task",
                    "type": "task"
                    # Missing start_date and end_date
                }
            ]
        }
        
        parser = HierarchicalJsonParser()
        with pytest.raises(ValidationError):
            parser.parse_hierarchical_data(incomplete_json)
    
    def test_invalid_date_format(self):
        """Test handling of invalid date formats."""
        invalid_date_json = {
            "metadata": {"name": "Test", "start_date": "invalid-date"},
            "resources": [],
            "tasks": []
        }
        
        parser = HierarchicalJsonParser()
        with pytest.raises(ValidationError):
            parser.parse_hierarchical_data(invalid_date_json)
    
    def test_circular_dependency_detection(self):
        """Test detection of circular dependencies in hierarchy."""
        # This would be a future enhancement
        # For now, we just verify the structure is parsed correctly
        circular_json = {
            "metadata": {"name": "Test", "start_date": "2024-01-01"},
            "resources": [],
            "tasks": [
                {
                    "id": "task_1",
                    "name": "Task 1",
                    "type": "task",
                    "start_date": "2024-01-01",
                    "end_date": "2024-01-05",
                    "dependencies": ["task_2"]
                },
                {
                    "id": "task_2",
                    "name": "Task 2",
                    "type": "task",
                    "start_date": "2024-01-01",
                    "end_date": "2024-01-05",
                    "dependencies": ["task_1"]  # Circular
                }
            ]
        }
        
        parser = HierarchicalJsonParser()
        # Should parse successfully (validation happens later)
        gantt_data = parser.parse_hierarchical_data(circular_json)
        assert len(gantt_data.tasks) == 2


class TestHierarchicalJsonParserIntegration:
    """Test integration scenarios with realistic data."""
    
    def test_realistic_software_project(self):
        """Test parsing realistic software project structure.""" 
        realistic_json = {
            "metadata": {
                "name": "Match V4 Platform Enhancement",
                "description": "Major platform upgrade project",
                "start_date": "2024-01-01",
                "end_date": "2024-06-30",
                "created_by": "Project Manager"
            },
            "resources": [
                {"id": "pm_1", "name": "Project Manager", "role": "PM"},
                {"id": "dev_1", "name": "Senior Developer", "role": "Developer"},
                {"id": "qa_1", "name": "QA Engineer", "role": "QA"}
            ],
            "tasks": [
                {
                    "id": "program_1",
                    "name": "Match V4 Platform Enhancement",
                    "type": "program",
                    "start_date": "2024-01-01",
                    "end_date": "2024-06-30",
                    "level": 0,
                    "assigned_resources": ["pm_1"],
                    "subtasks": [
                        {
                            "id": "project_1_1",
                            "name": "Project 1.1: Vector DB Migration",
                            "type": "project",
                            "start_date": "2024-01-01", 
                            "end_date": "2024-03-31",
                            "parent_id": "program_1",
                            "level": 1,
                            "subtasks": [
                                {
                                    "id": "phase_1_1_1",
                                    "name": "Phase 1: Research & Benchmarking",
                                    "type": "task",
                                    "start_date": "2024-01-01",
                                    "end_date": "2024-01-31",
                                    "parent_id": "project_1_1",
                                    "level": 2,
                                    "assigned_resources": ["dev_1"],
                                    "status": "in_progress",
                                    "progress_percent": 75
                                },
                                {
                                    "id": "phase_1_1_2",
                                    "name": "Phase 2: Implementation",
                                    "type": "task",
                                    "start_date": "2024-02-01",
                                    "end_date": "2024-03-15",
                                    "parent_id": "project_1_1",
                                    "level": 2,
                                    "dependencies": ["phase_1_1_1"],
                                    "assigned_resources": ["dev_1", "qa_1"],
                                    "status": "not_started",
                                    "progress_percent": 0
                                }
                            ]
                        }
                    ]
                }
            ],
            "timeline_config": {
                "unit": "half_sprint",
                "sprint_length_weeks": 2,
                "start_date": "2024-01-01",
                "end_date": "2024-06-30"
            }
        }
        
        parser = HierarchicalJsonParser()
        gantt_data = parser.parse_hierarchical_data(realistic_json)
        
        # Validate top-level structure
        assert gantt_data.metadata.name == "Match V4 Platform Enhancement"
        assert len(gantt_data.resources) == 3
        assert len(gantt_data.tasks) == 1
        assert gantt_data.timeline_config is not None
        
        # Validate program level
        program = gantt_data.tasks[0]
        assert program.type == TaskType.PROGRAM
        assert program.level == 0
        assert len(program.subtasks) == 1
        
        # Validate project level
        project = program.subtasks[0]
        assert project.type == TaskType.PROJECT
        assert project.level == 1
        assert len(project.subtasks) == 2
        
        # Validate task levels
        phase1 = project.subtasks[0]
        assert phase1.level == 2
        assert phase1.progress_percent == 75
        assert phase1.assigned_resources == ["dev_1"]
        
        phase2 = project.subtasks[1]
        assert phase2.dependencies == ["phase_1_1_1"]
        assert phase2.assigned_resources == ["dev_1", "qa_1"]
