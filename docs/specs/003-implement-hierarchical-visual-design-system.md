# Task Specification 003: Implement Hierarchical Visual Design System for Excel Gantt Charts

## Goal

Enhance the Excel Gantt chart generator to provide clear visual hierarchy through improved color coding systems that differentiate between projects and phases, and implement hierarchical row grouping with proper indentation to make the project structure immediately comprehensible.

## Affected Contexts

- **ChartGeneration** (`src/chart_generation`) - Primary: Visual rendering and color schemes
- **FileExport** (`src/file_export`) - Primary: Excel formatting and hierarchical layout  
- **DataProcessing** (`src/data_processing`) - Secondary: Hierarchy processing enhancements

## Linked ADR

This work implements the decision recorded in `../adr/003-hierarchical-visual-design-system.md`.

## Implementation Plan

### Phase 1: Enhance Color Palette System

#### 1.1 Extend Color Palette for Hierarchy
**File:** `src/chart_generation/domain/visual_elements.py`

- Add `HierarchicalColorPalette` class extending `ChartColorPalette`
- Implement level-based color families (Program, Project, Phase, Task)
- Add color generation algorithms for automatic project/phase color assignment
- Support saturation gradients within color families
- Maintain WCAG accessibility compliance

#### 1.2 Create Hierarchical Color Generator
**New File:** `src/chart_generation/domain/hierarchy_colors.py`

- Implement `HierarchyColorGenerator` class
- Automatic color family assignment for projects
- Saturation/lightness variations for child elements
- Collision detection to avoid similar colors
- Integration with existing `ColorScheme` variants

### Phase 2: Hierarchical Layout System

#### 2.1 Create Hierarchical Layout Calculator
**New File:** `src/chart_generation/domain/hierarchical_layout.py`

- `HierarchicalLayoutCalculator` class
- Calculate indentation levels based on task hierarchy
- Determine visual grouping and spacing
- Calculate row background colors for alternating levels
- Support for collapsible group regions

#### 2.2 Enhance Visual Elements for Hierarchy
**File:** `src/chart_generation/domain/visual_elements.py`

- Add `HierarchicalTaskBarElement` extending `TaskBarElement`
- New properties: `hierarchy_level`, `indent_pixels`, `group_color`
- `HierarchicalLabelElement` with font scaling and weight
- Support for group header styling

### Phase 3: Excel Export Enhancement

#### 3.1 Create Hierarchical Excel Writer
**New File:** `src/file_export/hierarchical_excel_writer.py`

- `HierarchicalExcelGanttWriter` class extending `ExcelGanttWriter`
- Implement progressive indentation in task name column
- Apply level-based row background colors
- Create Excel outline groups for collapsible sections
- Enhanced typography (font size, weight) based on hierarchy

#### 3.2 Enhance Existing Excel Writer  
**File:** `src/file_export/excel_gantt_writer.py`

- Add optional `use_hierarchy: bool` parameter to `write_gantt_chart()`
- Delegate to hierarchical writer when enabled
- Maintain backward compatibility with flat format

### Phase 4: Data Processing Enhancement

#### 4.1 Enhance Hierarchical Task Processing
**File:** `src/data_processing/adapters/hierarchical_flattener.py`

- Add hierarchy metadata preservation during flattening
- Include level, parent-child relationships in `ProcessedTask`
- Calculate visual grouping information

#### 4.2 Update Entities for Hierarchy
**File:** `src/data_processing/domain/entities.py`

- Add `hierarchy_level: int` to `ProcessedTask`
- Add `parent_task_id: Optional[str]` to `ProcessedTask`
- Add `child_task_ids: list[str]` to `ProcessedTask`
- Update validation logic for hierarchical consistency

### Phase 5: CLI Integration

#### 5.1 Update CLI Interface
**File:** `src/cli/gantt_cli.py`

- Add `--hierarchy` flag to enable hierarchical visualization
- Add `--color-mode` option for hierarchy color schemes
- Update help text with hierarchy examples
- Add validation for hierarchical data requirements

### Phase 6: Chart Generation Integration

#### 6.1 Update Chart Layout Calculator
**File:** `src/chart_generation/domain/chart_layout.py`

- Integrate `HierarchicalLayoutCalculator` 
- Add hierarchy-aware layout methods
- Update `calculate_layout()` to support hierarchical mode
- Maintain compatibility with existing flat layout

#### 6.2 Enhance Visual Elements Factory
**File:** `src/chart_generation/domain/visual_elements.py`

- Update `ChartElementFactory.create_task_bar_element()`
- Support hierarchical color selection
- Apply level-appropriate styling
- Create group header elements

## Testing Strategy

### Unit Tests

#### 6.1 Color System Tests
**New File:** `tests/chart_generation/test_hierarchy_colors.py`
- Test automatic color family assignment
- Verify saturation gradient calculations
- Test accessibility compliance (contrast ratios)
- Validate color collision detection

#### 6.2 Hierarchical Layout Tests
**New File:** `tests/chart_generation/test_hierarchical_layout.py`
- Test indentation calculations
- Verify group region calculations
- Test background color assignment
- Validate layout for different hierarchy depths

#### 6.3 Excel Writer Tests
**New File:** `tests/file_export/test_hierarchical_excel_writer.py`
- Test Excel outline group creation
- Verify progressive indentation formatting
- Test font scaling and weight application
- Validate row background color application

### Integration Tests

#### 6.4 End-to-End Hierarchy Tests
**New File:** `tests/integration/test_hierarchical_gantt_generation.py`
- Test complete hierarchical chart generation
- Verify color consistency across hierarchy levels
- Test collapsible group functionality
- Validate output Excel file structure

### Sample Data Enhancement

#### 6.5 Create Hierarchical Test Data
**New File:** `tests/fixtures/complex_hierarchy_project.gantt`
- Multi-level hierarchy (Program → Project → Phase → Task)
- Multiple projects with overlapping timelines
- Various task types and statuses at different levels
- Resource assignments across hierarchy levels

## Rule Compliance Check

✅ **Hexagonal Architecture**: New functionality properly isolated in domain layer with ports/adapters pattern
✅ **Type Annotations**: All new functions include complete type hints with modern Python syntax
✅ **Pydantic Validation**: Hierarchical color and layout data validated through schemas
✅ **Structured Logging**: All significant operations logged with contextual information
✅ **Comprehensive Testing**: Unit, integration, and end-to-end tests for all new functionality
✅ **Domain-Driven Design**: New entities clearly represent business concepts (hierarchy, visual grouping)

## File Creation Summary

### New Files to Create
1. `src/chart_generation/domain/hierarchy_colors.py`
2. `src/chart_generation/domain/hierarchical_layout.py`
3. `src/file_export/hierarchical_excel_writer.py`
4. `tests/chart_generation/test_hierarchy_colors.py`
5. `tests/chart_generation/test_hierarchical_layout.py`
6. `tests/file_export/test_hierarchical_excel_writer.py`
7. `tests/integration/test_hierarchical_gantt_generation.py`
8. `tests/fixtures/complex_hierarchy_project.gantt`

### Files to Modify
1. `src/chart_generation/domain/visual_elements.py`
2. `src/file_export/excel_gantt_writer.py`
3. `src/data_processing/adapters/hierarchical_flattener.py`
4. `src/data_processing/domain/entities.py`
5. `src/cli/gantt_cli.py`
6. `src/chart_generation/domain/chart_layout.py`

## Success Criteria

1. **Visual Hierarchy**: Excel output clearly shows program/project/phase/task levels through indentation and colors
2. **Color Differentiation**: Each project has distinct color family, with logical variations for child elements
3. **User Comprehension**: Complex project structures immediately understandable from Excel output
4. **Excel Functionality**: Collapsible groups work properly, allowing users to expand/collapse sections
5. **Backward Compatibility**: Existing flat chart generation continues to work unchanged
6. **Performance**: Hierarchical chart generation completes within 150% of current flat chart time
7. **Accessibility**: All color combinations meet WCAG AA contrast requirements

## Estimated Complexity

- **High Complexity**: Color generation algorithms and Excel advanced formatting
- **Medium Complexity**: Hierarchical layout calculations and visual element enhancement
- **Low Complexity**: CLI integration and entity updates

**Total Effort Estimate**: 5-7 development days including comprehensive testing
