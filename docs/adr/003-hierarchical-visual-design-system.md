# ADR 003: Hierarchical Visual Design System for Excel Gantt Charts

## Status

Implemented

## Context

The current Excel Gantt chart output presents project data in a flat, visually uniform format that makes it difficult for users to understand the hierarchical structure of complex projects. This creates several usability issues:

1. **Lack of Visual Hierarchy**: All tasks appear at the same visual level regardless of whether they are programs, projects, phases, or individual tasks.

2. **Insufficient Color Differentiation**: The current color scheme only differentiates based on task status (normal, critical, overdue, completed) but doesn't provide visual cues for hierarchical relationships.

3. **Poor Comprehension**: Users struggle to understand project structure and relationships, especially in complex multi-project programs with multiple phases.

4. **Accessibility Concerns**: The flat visual structure doesn't support different levels of detail scanning that users expect from hierarchical data.

Our system already supports hierarchical data through the `HierarchicalTask` model, but the visual output doesn't leverage this structure effectively.

## Decision

We will implement a **Hierarchical Visual Design System** for Excel Gantt charts that provides clear visual hierarchy through:

### 1. Hierarchical Color Coding
- **Level-based color families**: Each hierarchy level (Program, Project, Phase, Task) gets a distinct color family
- **Saturation gradients**: Within each family, child elements use lighter/darker variations
- **Status overlays**: Existing status colors (critical, overdue, completed) overlay the hierarchy colors using patterns or borders

### 2. Table Row Hierarchy
- **Progressive indentation**: Child tasks indented based on hierarchy level
- **Collapsible groups**: Excel outline/grouping for expanding/collapsing hierarchy levels
- **Visual separators**: Subtle borders and spacing to group related items
- **Row formatting**: Different background colors for different hierarchy levels

### 3. Enhanced Typography
- **Font weight hierarchy**: Bold for higher levels, normal for lower levels  
- **Font size scaling**: Larger fonts for program/project levels
- **Text styling**: Italics or other formatting to distinguish hierarchy levels

### 4. Smart Color Palette Management
- **Automatic color assignment**: Algorithm to assign harmonious colors to different projects/phases
- **Accessibility compliance**: All color combinations meet WCAG contrast requirements
- **Color scheme variants**: Support for colorblind-friendly and high-contrast modes

## Consequences

### Positive
- **Dramatically improved readability**: Users can immediately understand project structure
- **Better navigation**: Collapsible groups allow users to focus on relevant sections
- **Professional appearance**: Enhanced visual hierarchy creates more polished output
- **Scalable complexity**: System handles simple tasks to complex multi-project programs
- **Accessibility support**: Multiple visual cues reduce dependency on color alone

### Negative
- **Increased complexity**: More sophisticated rendering logic required
- **Performance impact**: Additional formatting operations may slow Excel generation
- **Larger file sizes**: More formatting information stored in Excel files
- **Compatibility considerations**: Advanced Excel features may not work in all spreadsheet applications

### Risks
- **Color management complexity**: Automatic color assignment algorithm could produce poor combinations
- **Excel limitations**: Some versions of Excel may not support all planned features
- **User expectations**: Some users may prefer the current simple format

## Implementation Notes

This decision establishes the foundation for a new visual design system that will:
- Extend existing color palette management in `ChartColorPalette`
- Add new hierarchical formatting logic to `ExcelGanttWriter`
- Create new domain entities for hierarchical visual elements
- Maintain backward compatibility with current simple charts where hierarchy isn't needed

The system will be designed as an enhancement to existing functionality, not a replacement, allowing users to choose between flat and hierarchical visualization modes.
