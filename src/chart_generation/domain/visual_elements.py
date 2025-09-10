"""
Visual chart element definitions and color scheme management.

This module contains the domain logic for visual chart elements including
bars, labels, grid lines, and color schemes within the ChartGeneration context.
"""

from datetime import date
from typing import Optional, Dict, Tuple
from dataclasses import dataclass, field
from enum import Enum

from loguru import logger

from .chart_layout import Rectangle, Position, TaskBarLayout


class ColorScheme(str, Enum):
    """Enumeration of supported color schemes."""
    
    DEFAULT = "default"
    PROFESSIONAL = "professional" 
    HIGH_CONTRAST = "high_contrast"
    COLORBLIND_FRIENDLY = "colorblind_friendly"
    DARK_MODE = "dark_mode"


class ElementType(str, Enum):
    """Enumeration of visual element types."""
    
    TASK_BAR = "task_bar"
    PROGRESS_BAR = "progress_bar"
    MILESTONE = "milestone"
    GRID_LINE = "grid_line"
    HEADER = "header"
    LABEL = "label"
    DEPENDENCY_ARROW = "dependency_arrow"


@dataclass
class Color:
    """
    Represents a color with RGBA components.
    
    Provides utility methods for color manipulation and conversion
    to different formats (hex, rgb, rgba).
    """
    
    red: int
    green: int
    blue: int
    alpha: float = 1.0
    
    def __post_init__(self) -> None:
        """Validate color components after initialization."""
        self._validate_component(self.red, "red")
        self._validate_component(self.green, "green")
        self._validate_component(self.blue, "blue")
        
        if not 0.0 <= self.alpha <= 1.0:
            raise ValueError("Alpha must be between 0.0 and 1.0")
    
    def _validate_component(self, value: int, name: str) -> None:
        """Validate RGB color component."""
        if not 0 <= value <= 255:
            raise ValueError(f"{name} component must be between 0 and 255")
    
    @classmethod
    def from_hex(cls, hex_color: str) -> 'Color':
        """
        Create Color from hex string.
        
        Args:
            hex_color: Hex color string (e.g., "#FF5733" or "FF5733")
            
        Returns:
            Color object
        """
        hex_color = hex_color.lstrip('#')
        
        if len(hex_color) != 6:
            raise ValueError("Hex color must be 6 characters long")
        
        try:
            r = int(hex_color[0:2], 16)
            g = int(hex_color[2:4], 16)
            b = int(hex_color[4:6], 16)
            return cls(red=r, green=g, blue=b)
        except ValueError as e:
            raise ValueError(f"Invalid hex color format: {hex_color}") from e
    
    def to_hex(self) -> str:
        """
        Convert color to hex string.
        
        Returns:
            Hex color string (e.g., "#FF5733")
        """
        return f"#{self.red:02X}{self.green:02X}{self.blue:02X}"
    
    def to_rgb(self) -> str:
        """
        Convert color to RGB string.
        
        Returns:
            RGB color string (e.g., "rgb(255, 87, 51)")
        """
        return f"rgb({self.red}, {self.green}, {self.blue})"
    
    def to_rgba(self) -> str:
        """
        Convert color to RGBA string.
        
        Returns:
            RGBA color string (e.g., "rgba(255, 87, 51, 1.0)")
        """
        return f"rgba({self.red}, {self.green}, {self.blue}, {self.alpha})"
    
    def with_alpha(self, alpha: float) -> 'Color':
        """
        Create new color with different alpha value.
        
        Args:
            alpha: New alpha value (0.0 to 1.0)
            
        Returns:
            New Color object with updated alpha
        """
        return Color(self.red, self.green, self.blue, alpha)
    
    def lighten(self, factor: float) -> 'Color':
        """
        Create lighter version of the color.
        
        Args:
            factor: Lightening factor (0.0 to 1.0)
            
        Returns:
            New lighter Color object
        """
        if not 0.0 <= factor <= 1.0:
            raise ValueError("Factor must be between 0.0 and 1.0")
        
        r = min(255, int(self.red + (255 - self.red) * factor))
        g = min(255, int(self.green + (255 - self.green) * factor))
        b = min(255, int(self.blue + (255 - self.blue) * factor))
        
        return Color(r, g, b, self.alpha)
    
    def darken(self, factor: float) -> 'Color':
        """
        Create darker version of the color.
        
        Args:
            factor: Darkening factor (0.0 to 1.0)
            
        Returns:
            New darker Color object
        """
        if not 0.0 <= factor <= 1.0:
            raise ValueError("Factor must be between 0.0 and 1.0")
        
        r = max(0, int(self.red * (1.0 - factor)))
        g = max(0, int(self.green * (1.0 - factor)))
        b = max(0, int(self.blue * (1.0 - factor)))
        
        return Color(r, g, b, self.alpha)


@dataclass
class ChartColorPalette:
    """
    Color palette for chart elements.
    
    Defines colors for different chart elements and states,
    supporting multiple color schemes for accessibility.
    """
    
    # Task colors by state
    task_normal: Color = field(default_factory=lambda: Color.from_hex("#4A90E2"))
    task_critical: Color = field(default_factory=lambda: Color.from_hex("#E74C3C"))
    task_overdue: Color = field(default_factory=lambda: Color.from_hex("#F39C12"))
    task_completed: Color = field(default_factory=lambda: Color.from_hex("#27AE60"))
    
    # Progress and milestone colors
    progress_fill: Color = field(default_factory=lambda: Color.from_hex("#7BB547"))
    milestone_marker: Color = field(default_factory=lambda: Color.from_hex("#9B59B6"))
    
    # Grid and structure colors
    grid_major: Color = field(default_factory=lambda: Color.from_hex("#BDC3C7"))
    grid_minor: Color = field(default_factory=lambda: Color.from_hex("#ECF0F1"))
    background: Color = field(default_factory=lambda: Color.from_hex("#FFFFFF"))
    
    # Text colors
    text_primary: Color = field(default_factory=lambda: Color.from_hex("#2C3E50"))
    text_secondary: Color = field(default_factory=lambda: Color.from_hex("#7F8C8D"))
    text_on_task: Color = field(default_factory=lambda: Color.from_hex("#FFFFFF"))
    
    # Border colors
    border_normal: Color = field(default_factory=lambda: Color.from_hex("#34495E"))
    border_highlight: Color = field(default_factory=lambda: Color.from_hex("#3498DB"))
    
    def __post_init__(self) -> None:
        """Initialize derived colors."""
        logger.debug("Created chart color palette")
    
    @classmethod
    def create_scheme(cls, scheme: ColorScheme) -> 'ChartColorPalette':
        """
        Create color palette for specific scheme.
        
        Args:
            scheme: Color scheme to create
            
        Returns:
            Color palette for the scheme
        """
        if scheme == ColorScheme.PROFESSIONAL:
            return cls._create_professional_palette()
        elif scheme == ColorScheme.HIGH_CONTRAST:
            return cls._create_high_contrast_palette()
        elif scheme == ColorScheme.COLORBLIND_FRIENDLY:
            return cls._create_colorblind_friendly_palette()
        elif scheme == ColorScheme.DARK_MODE:
            return cls._create_dark_mode_palette()
        else:  # DEFAULT
            return cls()  # Use defaults
    
    @classmethod
    def _create_professional_palette(cls) -> 'ChartColorPalette':
        """Create professional color palette."""
        return cls(
            task_normal=Color.from_hex("#2E86AB"),
            task_critical=Color.from_hex("#A23B72"),
            task_overdue=Color.from_hex("#F18F01"),
            task_completed=Color.from_hex("#C73E1D"),
            progress_fill=Color.from_hex("#5D737E"),
            grid_major=Color.from_hex("#8D9AAF"),
            grid_minor=Color.from_hex("#D6DBE5"),
            background=Color.from_hex("#F5F5F5"),
            text_primary=Color.from_hex("#1C1C1C"),
            text_secondary=Color.from_hex("#666666")
        )
    
    @classmethod
    def _create_high_contrast_palette(cls) -> 'ChartColorPalette':
        """Create high contrast color palette."""
        return cls(
            task_normal=Color.from_hex("#000080"),
            task_critical=Color.from_hex("#800000"),
            task_overdue=Color.from_hex("#FF4500"),
            task_completed=Color.from_hex("#008000"),
            progress_fill=Color.from_hex("#4B0082"),
            grid_major=Color.from_hex("#000000"),
            grid_minor=Color.from_hex("#808080"),
            background=Color.from_hex("#FFFFFF"),
            text_primary=Color.from_hex("#000000"),
            text_secondary=Color.from_hex("#444444")
        )
    
    @classmethod
    def _create_colorblind_friendly_palette(cls) -> 'ChartColorPalette':
        """Create colorblind-friendly color palette."""
        return cls(
            task_normal=Color.from_hex("#0173B2"),
            task_critical=Color.from_hex("#DE8F05"),
            task_overdue=Color.from_hex("#CC78BC"),
            task_completed=Color.from_hex("#029E73"),
            progress_fill=Color.from_hex("#56B4E9"),
            grid_major=Color.from_hex("#949494"),
            grid_minor=Color.from_hex("#D0D0D0"),
            background=Color.from_hex("#FFFFFF"),
            text_primary=Color.from_hex("#000000"),
            text_secondary=Color.from_hex("#666666")
        )
    
    @classmethod
    def _create_dark_mode_palette(cls) -> 'ChartColorPalette':
        """Create dark mode color palette."""
        return cls(
            task_normal=Color.from_hex("#5DADE2"),
            task_critical=Color.from_hex("#EC7063"),
            task_overdue=Color.from_hex("#F7DC6F"),
            task_completed=Color.from_hex("#58D68D"),
            progress_fill=Color.from_hex("#82E0AA"),
            grid_major=Color.from_hex("#566573"),
            grid_minor=Color.from_hex("#2C3E50"),
            background=Color.from_hex("#1C2833"),
            text_primary=Color.from_hex("#FFFFFF"),
            text_secondary=Color.from_hex("#BDC3C7")
        )


@dataclass
class VisualStyle:
    """
    Visual styling properties for chart elements.
    
    Defines fonts, line weights, and other visual properties
    that affect the appearance of chart elements.
    """
    
    # Font properties
    font_family: str = "Arial, sans-serif"
    font_size_normal: int = 12
    font_size_small: int = 10
    font_size_large: int = 14
    font_weight_normal: str = "normal"
    font_weight_bold: str = "bold"
    
    # Line properties
    line_width_thin: int = 1
    line_width_normal: int = 2
    line_width_thick: int = 3
    
    # Border and shadow properties
    border_radius: int = 3
    shadow_offset_x: int = 2
    shadow_offset_y: int = 2
    shadow_blur: int = 4
    shadow_color: Color = field(default_factory=lambda: Color(0, 0, 0, 0.3))
    
    # Spacing
    padding_small: int = 4
    padding_normal: int = 8
    padding_large: int = 16
    
    def __post_init__(self) -> None:
        """Validate style properties."""
        if self.font_size_normal <= 0:
            raise ValueError("Font sizes must be positive")
        
        if self.border_radius < 0:
            raise ValueError("Border radius must be non-negative")
        
        logger.debug("Created visual style configuration")


@dataclass
class GridLineElement:
    """
    Represents a grid line visual element.
    
    Contains all information needed to render a grid line
    including position, style, and associated date/label.
    """
    
    start_position: Position
    end_position: Position
    color: Color
    line_width: int
    is_major: bool = False
    date_label: Optional[date] = None
    label_text: Optional[str] = None
    
    def __post_init__(self) -> None:
        """Calculate derived properties."""
        self.length = int(
            ((self.end_position.x - self.start_position.x) ** 2 + 
             (self.end_position.y - self.start_position.y) ** 2) ** 0.5
        )


@dataclass
class LabelElement:
    """
    Represents a text label visual element.
    
    Contains positioning, styling, and content information
    for text labels in the chart.
    """
    
    text: str
    position: Position
    color: Color
    font_size: int
    font_weight: str = "normal"
    font_family: str = "Arial, sans-serif"
    alignment: str = "center"  # left, center, right
    vertical_alignment: str = "middle"  # top, middle, bottom
    
    # Text formatting
    max_width: Optional[int] = None
    truncate: bool = True
    ellipsis: str = "..."
    
    def __post_init__(self) -> None:
        """Process text content."""
        if self.max_width and len(self.text) > self.max_width and self.truncate:
            if len(self.text) > self.max_width - len(self.ellipsis):
                self.text = self.text[:self.max_width - len(self.ellipsis)] + self.ellipsis


@dataclass  
class TaskBarElement:
    """
    Represents a task bar visual element.
    
    Contains all visual information needed to render a task bar
    including rectangle, colors, labels, and progress indicators.
    """
    
    task_id: str
    main_rectangle: Rectangle
    fill_color: Color
    border_color: Color
    border_width: int = 2
    
    # Progress indicator
    progress_rectangle: Optional[Rectangle] = None
    progress_color: Optional[Color] = None
    
    # Labels
    task_label: Optional[LabelElement] = None
    duration_label: Optional[LabelElement] = None
    
    # Visual effects
    has_shadow: bool = True
    shadow_color: Color = field(default_factory=lambda: Color(0, 0, 0, 0.2))
    border_radius: int = 3
    
    # Status indicators
    is_critical: bool = False
    is_overdue: bool = False
    is_milestone: bool = False
    
    def __post_init__(self) -> None:
        """Apply status-based styling."""
        if self.is_critical:
            self.border_width = 3
        
        if self.is_milestone:
            # Milestones are rendered as diamonds
            self.border_radius = 0


class ChartElementFactory:
    """
    Factory for creating visual chart elements.
    
    Provides methods to create consistent visual elements
    using the configured color palette and style settings.
    """
    
    def __init__(self, color_palette: ChartColorPalette, visual_style: VisualStyle):
        """
        Initialize element factory.
        
        Args:
            color_palette: Color palette to use
            visual_style: Visual style configuration
        """
        self.color_palette = color_palette
        self.visual_style = visual_style
        logger.debug("Created chart element factory")
    
    def create_task_bar_element(
        self,
        layout: TaskBarLayout,
        show_labels: bool = True
    ) -> TaskBarElement:
        """
        Create task bar element from layout information.
        
        Args:
            layout: Task bar layout information
            show_labels: Whether to include text labels
            
        Returns:
            Complete task bar visual element
        """
        # Determine colors based on task status
        if layout.is_critical_path:
            fill_color = self.color_palette.task_critical
            border_color = fill_color.darken(0.2)
        elif layout.is_overdue:
            fill_color = self.color_palette.task_overdue
            border_color = fill_color.darken(0.2)
        else:
            fill_color = self.color_palette.task_normal
            border_color = fill_color.darken(0.2)
        
        # Create task label if requested
        task_label = None
        if show_labels and layout.show_label:
            task_label = LabelElement(
                text=layout.task_name,
                position=layout.label_position or Position(
                    layout.rectangle.center_x,
                    layout.rectangle.center_y
                ),
                color=self.color_palette.text_on_task,
                font_size=self.visual_style.font_size_small,
                font_weight=self.visual_style.font_weight_normal,
                max_width=layout.rectangle.width - 10  # Leave some padding
            )
        
        # Create progress rectangle if applicable
        progress_color = None
        if layout.progress_rectangle:
            progress_color = self.color_palette.progress_fill
        
        return TaskBarElement(
            task_id=layout.task_id,
            main_rectangle=layout.rectangle,
            fill_color=fill_color,
            border_color=border_color,
            border_width=2,
            progress_rectangle=layout.progress_rectangle,
            progress_color=progress_color,
            task_label=task_label,
            has_shadow=True,
            shadow_color=self.color_palette.border_normal.with_alpha(0.2),
            border_radius=self.visual_style.border_radius,
            is_critical=layout.is_critical_path,
            is_overdue=layout.is_overdue,
            is_milestone=layout.is_milestone
        )
    
    def create_grid_line_element(
        self,
        start_pos: Position,
        end_pos: Position,
        is_major: bool = False,
        date_label: Optional[date] = None
    ) -> GridLineElement:
        """
        Create grid line element.
        
        Args:
            start_pos: Starting position
            end_pos: Ending position
            is_major: Whether this is a major grid line
            date_label: Associated date for labeling
            
        Returns:
            Grid line visual element
        """
        if is_major:
            color = self.color_palette.grid_major
            line_width = self.visual_style.line_width_normal
        else:
            color = self.color_palette.grid_minor
            line_width = self.visual_style.line_width_thin
        
        # Format date label if provided
        label_text = None
        if date_label:
            label_text = date_label.strftime("%m/%d")
        
        return GridLineElement(
            start_position=start_pos,
            end_position=end_pos,
            color=color,
            line_width=line_width,
            is_major=is_major,
            date_label=date_label,
            label_text=label_text
        )
    
    def create_header_label(
        self,
        text: str,
        position: Position,
        is_primary: bool = True
    ) -> LabelElement:
        """
        Create header label element.
        
        Args:
            text: Label text
            position: Label position
            is_primary: Whether this is a primary header
            
        Returns:
            Header label element
        """
        if is_primary:
            font_size = self.visual_style.font_size_large
            font_weight = self.visual_style.font_weight_bold
            color = self.color_palette.text_primary
        else:
            font_size = self.visual_style.font_size_normal
            font_weight = self.visual_style.font_weight_normal
            color = self.color_palette.text_secondary
        
        return LabelElement(
            text=text,
            position=position,
            color=color,
            font_size=font_size,
            font_weight=font_weight,
            font_family=self.visual_style.font_family
        )


# Export all visual element classes and services
__all__ = [
    "ColorScheme",
    "ElementType", 
    "Color",
    "ChartColorPalette",
    "VisualStyle",
    "GridLineElement",
    "LabelElement",
    "TaskBarElement",
    "ChartElementFactory",
]
