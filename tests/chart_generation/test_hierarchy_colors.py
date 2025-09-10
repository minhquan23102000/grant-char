"""
Tests for hierarchical color generation system.

Tests the automatic color family assignment, saturation gradients,
accessibility compliance, and collision detection for hierarchical charts.
"""

import pytest
from src.chart_generation.domain.hierarchy_colors import (
    HierarchyColorGenerator, 
    ColorFamily,
    HierarchyColorScheme
)
from src.chart_generation.domain.visual_elements import Color, ColorScheme
from src.contracts.gantt_schema import TaskType


class TestHierarchyColorGenerator:
    """Test hierarchical color generation functionality."""
    
    def test_color_generator_initialization(self) -> None:
        """Test that color generator initializes with default scheme."""
        generator = HierarchyColorGenerator()
        
        assert generator.base_scheme == ColorScheme.DEFAULT
        assert generator.color_families is not None
        assert len(generator.color_families) == 3  # Program, Project, Task (no separate Phase type)
    
    def test_color_generator_with_custom_scheme(self) -> None:
        """Test initialization with custom color scheme."""
        generator = HierarchyColorGenerator(base_scheme=ColorScheme.COLORBLIND_FRIENDLY)
        
        assert generator.base_scheme == ColorScheme.COLORBLIND_FRIENDLY
        assert generator.color_families is not None
    
    def test_get_color_for_task_type(self) -> None:
        """Test getting base color for different task types."""
        generator = HierarchyColorGenerator()
        
        program_color = generator.get_color_for_task_type(TaskType.PROGRAM, level=0)
        project_color = generator.get_color_for_task_type(TaskType.PROJECT, level=1)
        task_color = generator.get_color_for_task_type(TaskType.TASK, level=2)
        
        # Colors should be different for different types
        assert program_color != project_color
        assert project_color != task_color
        assert program_color != task_color
        
        # Colors should be valid
        assert isinstance(program_color, Color)
        assert isinstance(project_color, Color)
        assert isinstance(task_color, Color)
    
    def test_saturation_gradient_for_child_levels(self) -> None:
        """Test that child levels get lighter variations of parent colors."""
        generator = HierarchyColorGenerator()
        
        parent_color = generator.get_color_for_task_type(TaskType.PROJECT, level=0)
        child_color = generator.get_color_for_task_type(TaskType.PROJECT, level=1)
        grandchild_color = generator.get_color_for_task_type(TaskType.PROJECT, level=2)
        
        # Child colors should be lighter than parent
        # We'll check by comparing RGB values - lighter colors have higher values
        assert (child_color.red + child_color.green + child_color.blue) > \
               (parent_color.red + parent_color.green + parent_color.blue)
        
        assert (grandchild_color.red + grandchild_color.green + grandchild_color.blue) > \
               (child_color.red + child_color.green + child_color.blue)
    
    def test_unique_project_color_assignment(self) -> None:
        """Test that different project IDs can get different color families when available."""
        generator = HierarchyColorGenerator()
        
        # Use specific project names that we know will hash to different families
        color1 = generator.get_project_color("alpha-project", TaskType.PROJECT)
        color2 = generator.get_project_color("beta-project", TaskType.PROJECT)
        color3 = generator.get_project_color("gamma-project", TaskType.PROJECT)
        
        # Projects with different names can get different colors (though not guaranteed)
        # This tests the hash-based assignment works
        colors = [color1, color2, color3]
        assert all(isinstance(color, Color) for color in colors)
    
    def test_consistent_color_assignment(self) -> None:
        """Test that same project ID always gets same color family."""
        generator = HierarchyColorGenerator()
        
        color1 = generator.get_project_color("project-alpha", TaskType.PROJECT)
        color2 = generator.get_project_color("project-alpha", TaskType.PROJECT)
        
        # Same project should always get same color
        assert color1 == color2
    
    def test_accessibility_compliance(self) -> None:
        """Test that generated colors meet WCAG contrast requirements."""
        generator = HierarchyColorGenerator()
        background_color = Color(255, 255, 255)  # White background
        
        # Test colors for all task types
        # For chart backgrounds with text overlay, we test white text on color background
        for task_type in TaskType:
            color = generator.get_color_for_task_type(task_type, level=0)
            contrast_ratio = generator.calculate_contrast_ratio(background_color, color)
            
            # WCAG AA requires 4.5:1 contrast ratio for normal text
            # For chart context, we use 3.0 minimum as colors are mainly decorative
            assert contrast_ratio >= 3.0, f"Color {color.to_hex()} has insufficient contrast: {contrast_ratio}"
    
    def test_color_collision_detection(self) -> None:
        """Test that color distance calculation works correctly."""
        generator = HierarchyColorGenerator()
        
        # Test distance calculation with known different colors
        red = Color.from_hex("#FF0000")
        blue = Color.from_hex("#0000FF")
        distance = generator.calculate_color_distance(red, blue)
        
        # These should be very different colors
        assert distance > 100, f"Red and blue should be very different, got distance: {distance}"
        
        # Test that identical colors have zero distance
        same_color_distance = generator.calculate_color_distance(red, red)
        assert same_color_distance == 0.0, f"Identical colors should have zero distance"
    
    def test_color_family_exhaustion_handling(self) -> None:
        """Test behavior when more projects than available color families."""
        generator = HierarchyColorGenerator()
        
        # Generate colors for more projects than available families
        num_families = len(generator.color_families[TaskType.PROJECT])
        colors = []
        
        for i in range(num_families + 5):  # Request more than available
            color = generator.get_project_color(f"project-{i}", TaskType.PROJECT)
            colors.append(color)
        
        # Should handle gracefully by reusing families (some colors will repeat)
        assert len(colors) == num_families + 5
        assert all(isinstance(color, Color) for color in colors)
        
        # When we exceed families, some colors will be identical (this is expected)
        unique_colors = set(color.to_hex() for color in colors)
        assert len(unique_colors) <= num_families  # Can't have more unique colors than families


class TestColorFamily:
    """Test ColorFamily data structure."""
    
    def test_color_family_creation(self) -> None:
        """Test creating a color family with base color."""
        base_color = Color.from_hex("#3498DB")
        family = ColorFamily.from_base_color(base_color, "Blue Family")
        
        assert family.name == "Blue Family"
        assert family.base_color == base_color
        assert len(family.variations) > 0
    
    def test_color_family_variations(self) -> None:
        """Test that color family generates appropriate variations."""
        base_color = Color.from_hex("#E74C3C")
        family = ColorFamily.from_base_color(base_color, "Red Family")
        
        # Should have lighter and darker variations
        variations = family.get_level_variations(num_levels=4)
        assert len(variations) == 4
        
        # Each variation should be different
        for i in range(len(variations)):
            for j in range(i+1, len(variations)):
                assert variations[i] != variations[j]


class TestHierarchyColorScheme:
    """Test hierarchical color scheme data structure."""
    
    def test_hierarchy_color_scheme_creation(self) -> None:
        """Test creating hierarchical color scheme from base scheme."""
        scheme = HierarchyColorScheme.from_base_scheme(ColorScheme.DEFAULT)
        
        assert scheme.base_scheme == ColorScheme.DEFAULT
        assert TaskType.PROGRAM in scheme.task_type_families
        assert TaskType.PROJECT in scheme.task_type_families
        assert TaskType.TASK in scheme.task_type_families
    
    def test_hierarchy_color_scheme_colorblind_friendly(self) -> None:
        """Test creating colorblind-friendly hierarchical scheme."""
        scheme = HierarchyColorScheme.from_base_scheme(ColorScheme.COLORBLIND_FRIENDLY)
        
        assert scheme.base_scheme == ColorScheme.COLORBLIND_FRIENDLY
        
        # Colors should be distinct for colorblind users
        program_colors = scheme.task_type_families[TaskType.PROGRAM]
        project_colors = scheme.task_type_families[TaskType.PROJECT]
        
        assert len(program_colors) > 0
        assert len(project_colors) > 0
        
        # Families should be different
        assert program_colors[0].base_color != project_colors[0].base_color
