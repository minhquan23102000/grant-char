"""
Hierarchical color generation system for Gantt charts.

This module provides automatic color family assignment, saturation gradients,
accessibility compliance, and collision detection for hierarchical task visualization.
"""

import hashlib
import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from loguru import logger

from ...contracts.gantt_schema import TaskType
from .visual_elements import Color, ColorScheme


@dataclass
class ColorFamily:
    """
    Represents a color family with base color and variations.

    Provides methods to generate lighter/darker variations of a base color
    for hierarchical levels within the same project or phase.
    """

    name: str
    base_color: Color
    variations: List[Color] = field(default_factory=list)

    @classmethod
    def from_base_color(cls, base_color: Color, name: str) -> "ColorFamily":
        """
        Create color family from base color with automatic variations.

        Args:
            base_color: The primary color for this family
            name: Human-readable name for the family

        Returns:
            ColorFamily with generated variations
        """
        family = cls(name=name, base_color=base_color)
        family._generate_variations()
        return family

    def _generate_variations(self) -> None:
        """Generate lighter and darker variations of the base color."""
        self.variations = [
            self.base_color,  # Level 0 - base
            self.base_color.lighten(0.2),  # Level 1 - lighter
            self.base_color.lighten(0.4),  # Level 2 - even lighter
            self.base_color.lighten(0.6),  # Level 3 - very light
            self.base_color.darken(0.2),  # Alternative darker variation
        ]

        logger.debug(f"Generated {len(self.variations)} variations for {self.name}")

    def get_level_variations(self, num_levels: int) -> List[Color]:
        """
        Get color variations for specified number of hierarchy levels.

        Args:
            num_levels: Number of hierarchy levels needed

        Returns:
            List of colors for each level
        """
        if num_levels <= len(self.variations):
            return self.variations[:num_levels]

        # Generate additional variations if needed
        additional_needed = num_levels - len(self.variations)
        for i in range(additional_needed):
            # Create increasingly light variations
            factor = 0.1 * (i + 1)
            variation = self.base_color.lighten(min(0.8, 0.6 + factor))
            self.variations.append(variation)

        return self.variations[:num_levels]

    def get_color_for_level(self, level: int) -> Color:
        """
        Get color for specific hierarchy level.

        Args:
            level: Hierarchy level (0 = top level)

        Returns:
            Color for the specified level
        """
        if level < len(self.variations):
            return self.variations[level]

        # Generate color for deep levels
        factor = min(0.8, 0.2 + (level * 0.15))
        return self.base_color.lighten(factor)


@dataclass
class HierarchyColorScheme:
    """
    Color scheme specifically designed for hierarchical task visualization.

    Maps task types to color families and provides consistent color assignment
    across different hierarchy levels.
    """

    base_scheme: ColorScheme
    task_type_families: Dict[TaskType, List[ColorFamily]] = field(default_factory=dict)

    @classmethod
    def from_base_scheme(cls, base_scheme: ColorScheme) -> "HierarchyColorScheme":
        """
        Create hierarchical color scheme from base color scheme.

        Args:
            base_scheme: Base color scheme to derive from

        Returns:
            HierarchyColorScheme with task-type-specific color families
        """
        scheme = cls(base_scheme=base_scheme)
        scheme._generate_task_type_families()
        return scheme

    def _generate_task_type_families(self) -> None:
        """Generate color families for each task type."""
        if self.base_scheme == ColorScheme.COLORBLIND_FRIENDLY:
            self._generate_colorblind_friendly_families()
        elif self.base_scheme == ColorScheme.HIGH_CONTRAST:
            self._generate_high_contrast_families()
        elif self.base_scheme == ColorScheme.PROFESSIONAL:
            self._generate_professional_families()
        else:
            self._generate_default_families()

        logger.info(f"Generated hierarchical color scheme for {self.base_scheme}")

    def _generate_default_families(self) -> None:
        """Generate default color families for task types."""
        self.task_type_families = {
            TaskType.PROGRAM: [
                ColorFamily.from_base_color(
                    Color.from_hex("#1F4E79"), "Deep Blue"
                ),  # Darker for better contrast
                ColorFamily.from_base_color(Color.from_hex("#7B2D26"), "Deep Maroon"),
                ColorFamily.from_base_color(Color.from_hex("#C65911"), "Dark Orange"),
                ColorFamily.from_base_color(Color.from_hex("#4A5C2A"), "Forest Green"),
            ],
            TaskType.PROJECT: [
                ColorFamily.from_base_color(
                    Color.from_hex("#2C5F2D"), "Forest"
                ),  # Project 1
                ColorFamily.from_base_color(
                    Color.from_hex("#B85450"), "Terra Cotta"
                ),  # Project 2
                ColorFamily.from_base_color(
                    Color.from_hex("#AA6C39"), "Rust"
                ),  # Project 3
                ColorFamily.from_base_color(
                    Color.from_hex("#6A4C93"), "Deep Purple"
                ),  # Project 4
                ColorFamily.from_base_color(
                    Color.from_hex("#C9184A"), "Rose"
                ),  # Project 5
                ColorFamily.from_base_color(
                    Color.from_hex("#277DA1"), "Steel Blue"
                ),  # Project 6
                ColorFamily.from_base_color(
                    Color.from_hex("#F8961E"), "Golden"
                ),  # Project 7
                ColorFamily.from_base_color(
                    Color.from_hex("#90323D"), "Burgundy"
                ),  # Project 8
            ],
            TaskType.TASK: [
                ColorFamily.from_base_color(
                    Color.from_hex("#2980B9"), "Medium Blue"
                ),  # Darker for contrast
                ColorFamily.from_base_color(
                    Color.from_hex("#E67E22"), "Medium Orange"
                ),  # Darker for contrast
                ColorFamily.from_base_color(
                    Color.from_hex("#27AE60"), "Medium Green"
                ),  # Darker for contrast
                ColorFamily.from_base_color(
                    Color.from_hex("#8E44AD"), "Medium Purple"
                ),  # Darker for contrast
            ],
        }

    def _generate_colorblind_friendly_families(self) -> None:
        """Generate colorblind-friendly color families."""
        self.task_type_families = {
            TaskType.PROGRAM: [
                ColorFamily.from_base_color(
                    Color.from_hex("#001f3f"), "Navy"
                ),  # Darker blue
                ColorFamily.from_base_color(
                    Color.from_hex("#B10DC9"), "Purple"
                ),  # Different from project colors
                ColorFamily.from_base_color(
                    Color.from_hex("#2D7D32"), "Dark Green"
                ),  # Darker green
                ColorFamily.from_base_color(
                    Color.from_hex("#8B4513"), "Brown"
                ),  # Distinct brown
            ],
            TaskType.PROJECT: [
                ColorFamily.from_base_color(Color.from_hex("#0173B2"), "Blue"),
                ColorFamily.from_base_color(Color.from_hex("#DE8F05"), "Orange"),
                ColorFamily.from_base_color(Color.from_hex("#029E73"), "Green"),
                ColorFamily.from_base_color(Color.from_hex("#CC78BC"), "Pink"),
                ColorFamily.from_base_color(Color.from_hex("#CA9161"), "Tan"),
                ColorFamily.from_base_color(Color.from_hex("#D55E00"), "Vermillion"),
            ],
            TaskType.TASK: [
                ColorFamily.from_base_color(Color.from_hex("#56B4E9"), "Light Blue"),
                ColorFamily.from_base_color(Color.from_hex("#F0E442"), "Yellow"),
                ColorFamily.from_base_color(Color.from_hex("#009E73"), "Teal"),
                ColorFamily.from_base_color(Color.from_hex("#D55E00"), "Vermillion"),
            ],
        }

    def _generate_high_contrast_families(self) -> None:
        """Generate high contrast color families."""
        self.task_type_families = {
            TaskType.PROGRAM: [
                ColorFamily.from_base_color(Color.from_hex("#000080"), "Navy Blue"),
                ColorFamily.from_base_color(Color.from_hex("#800000"), "Maroon"),
                ColorFamily.from_base_color(Color.from_hex("#008000"), "Green"),
            ],
            TaskType.PROJECT: [
                ColorFamily.from_base_color(Color.from_hex("#000080"), "Navy Blue"),
                ColorFamily.from_base_color(Color.from_hex("#800000"), "Maroon"),
                ColorFamily.from_base_color(Color.from_hex("#008000"), "Green"),
                ColorFamily.from_base_color(Color.from_hex("#4B0082"), "Indigo"),
                ColorFamily.from_base_color(Color.from_hex("#FF4500"), "Orange Red"),
                ColorFamily.from_base_color(Color.from_hex("#8B4513"), "Saddle Brown"),
            ],
            TaskType.TASK: [
                ColorFamily.from_base_color(Color.from_hex("#191970"), "Midnight Blue"),
                ColorFamily.from_base_color(Color.from_hex("#8B0000"), "Dark Red"),
                ColorFamily.from_base_color(Color.from_hex("#006400"), "Dark Green"),
                ColorFamily.from_base_color(Color.from_hex("#9400D3"), "Violet"),
            ],
        }

    def _generate_professional_families(self) -> None:
        """Generate professional color families."""
        self.task_type_families = {
            TaskType.PROGRAM: [
                ColorFamily.from_base_color(
                    Color.from_hex("#2E86AB"), "Professional Blue"
                ),
                ColorFamily.from_base_color(
                    Color.from_hex("#A23B72"), "Professional Purple"
                ),
                ColorFamily.from_base_color(
                    Color.from_hex("#C73E1D"), "Professional Red"
                ),
            ],
            TaskType.PROJECT: [
                ColorFamily.from_base_color(
                    Color.from_hex("#2E86AB"), "Professional Blue"
                ),
                ColorFamily.from_base_color(
                    Color.from_hex("#A23B72"), "Professional Purple"
                ),
                ColorFamily.from_base_color(
                    Color.from_hex("#F18F01"), "Professional Orange"
                ),
                ColorFamily.from_base_color(
                    Color.from_hex("#C73E1D"), "Professional Red"
                ),
                ColorFamily.from_base_color(
                    Color.from_hex("#5D737E"), "Professional Gray"
                ),
                ColorFamily.from_base_color(
                    Color.from_hex("#64A6BD"), "Professional Teal"
                ),
            ],
            TaskType.TASK: [
                ColorFamily.from_base_color(
                    Color.from_hex("#7FB069"), "Professional Green"
                ),
                ColorFamily.from_base_color(
                    Color.from_hex("#F7931E"), "Professional Amber"
                ),
                ColorFamily.from_base_color(
                    Color.from_hex("#C5D86D"), "Professional Lime"
                ),
                ColorFamily.from_base_color(
                    Color.from_hex("#F4C2C2"), "Professional Pink"
                ),
            ],
        }


class HierarchyColorGenerator:
    """
    Generator for hierarchical color schemes with automatic assignment and collision detection.

    Provides methods to automatically assign colors to projects and tasks while
    ensuring accessibility compliance and visual distinctiveness.
    """

    def __init__(self, base_scheme: ColorScheme = ColorScheme.DEFAULT) -> None:
        """
        Initialize hierarchical color generator.

        Args:
            base_scheme: Base color scheme to use for generation
        """
        self.base_scheme = base_scheme
        self.hierarchy_scheme = HierarchyColorScheme.from_base_scheme(base_scheme)
        self.color_families = self.hierarchy_scheme.task_type_families
        self._project_color_cache: Dict[str, ColorFamily] = {}

        logger.info(f"Initialized hierarchy color generator with {base_scheme} scheme")

    def get_color_for_task_type(self, task_type: TaskType, level: int = 0) -> Color:
        """
        Get color for specific task type and hierarchy level.

        Args:
            task_type: Type of task (PROGRAM, PROJECT, TASK)
            level: Hierarchy level within the task type

        Returns:
            Appropriate color for the task type and level
        """
        families = self.color_families.get(
            task_type, self.color_families[TaskType.TASK]
        )

        if not families:
            # Fallback to a default color
            return Color.from_hex("#4A90E2")

        # Use first family for type-based color
        family = families[0]
        return family.get_color_for_level(level)

    def get_project_color(
        self, project_id: str, task_type: TaskType, level: int = 0
    ) -> Color:
        """
        Get consistent color for a specific project.

        Args:
            project_id: Unique identifier for the project
            task_type: Type of task
            level: Hierarchy level within the project

        Returns:
            Consistent color for the project and level
        """
        # Check cache for consistent assignment
        if project_id in self._project_color_cache:
            family = self._project_color_cache[project_id]
            return family.get_color_for_level(level)

        # Assign new color family
        families = self.color_families.get(
            task_type, self.color_families[TaskType.PROJECT]
        )

        # Use hash of project ID to consistently assign family
        project_hash = hashlib.md5(project_id.encode()).hexdigest()
        family_index = int(project_hash[:8], 16) % len(families)

        assigned_family = families[family_index]
        self._project_color_cache[project_id] = assigned_family

        logger.debug(f"Assigned {assigned_family.name} family to project {project_id}")
        return assigned_family.get_color_for_level(level)

    def calculate_contrast_ratio(self, color1: Color, color2: Color) -> float:
        """
        Calculate WCAG contrast ratio between two colors.

        Args:
            color1: First color
            color2: Second color

        Returns:
            Contrast ratio (1.0 to 21.0)
        """

        def relative_luminance(color: Color) -> float:
            """Calculate relative luminance of a color."""

            def linearize(c: int) -> float:
                c_norm = c / 255.0
                return (
                    c_norm / 12.92
                    if c_norm <= 0.03928
                    else ((c_norm + 0.055) / 1.055) ** 2.4
                )

            r = linearize(color.red)
            g = linearize(color.green)
            b = linearize(color.blue)

            return 0.2126 * r + 0.7152 * g + 0.0722 * b

        l1 = relative_luminance(color1)
        l2 = relative_luminance(color2)

        # Ensure l1 is the lighter color
        if l1 < l2:
            l1, l2 = l2, l1

        return (l1 + 0.05) / (l2 + 0.05)

    def calculate_color_distance(self, color1: Color, color2: Color) -> float:
        """
        Calculate perceptual distance between two colors.

        Args:
            color1: First color
            color2: Second color

        Returns:
            Color distance (0.0 = identical, higher = more different)
        """
        # Use Euclidean distance in RGB space (simplified)
        dr = color1.red - color2.red
        dg = color1.green - color2.green
        db = color1.blue - color2.blue

        return math.sqrt(dr * dr + dg * dg + db * db)

    def get_accessible_color(
        self, background: Color, minimum_contrast: float = 4.5
    ) -> Color:
        """
        Get an accessible color with sufficient contrast against background.

        Args:
            background: Background color to contrast against
            minimum_contrast: Minimum WCAG contrast ratio required

        Returns:
            Color that meets accessibility requirements
        """
        for task_type in TaskType:
            families = self.color_families.get(task_type, [])
            for family in families:
                for color in family.variations:
                    if (
                        self.calculate_contrast_ratio(color, background)
                        >= minimum_contrast
                    ):
                        return color

        # Fallback: return black or white based on background brightness
        luminance = (
            0.299 * background.red + 0.587 * background.green + 0.114 * background.blue
        )
        return Color(0, 0, 0) if luminance > 128 else Color(255, 255, 255)


# Export all hierarchical color classes
__all__ = [
    "ColorFamily",
    "HierarchyColorScheme",
    "HierarchyColorGenerator",
]
