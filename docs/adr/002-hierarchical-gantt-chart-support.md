# ADR-002: Hierarchical Gantt Chart Support with Project Grouping and Half-Sprint Timeline

## Status
Proposed

## Context

The current Gantt chart generation flattens all tasks into a single list, making it difficult to understand project structure and relationships. Based on analysis of `data/example.json`, we have identified that:

1. **Current Pain Points:**
   - Tasks are displayed as a flat list without hierarchy
   - Project/subproject relationships are not visible
   - Resource assignments are not prominently displayed
   - Timeline uses daily granularity making charts very wide
   - Dependencies are calculated but not visually represented

2. **Data Structure Analysis:**
   The existing data shows a clear 3-level hierarchy:
   - **Level 1**: Major Program (e.g., "Match V4 Platform Enhancement")
   - **Level 2**: Projects (e.g., "Project 1.1: Vector DB Migration")  
   - **Level 3**: Phases/Tasks (e.g., "Phase 1: Research & Benchmarking")

3. **Timeline Scale Issues:**
   - Current daily timeline creates extremely wide charts (127 days = very long horizontal scroll)
   - Sprint-based development would benefit from half-sprint (weekly) grouping
   - Charts would be more readable with condensed timeline units

## Decision

We will implement **Hierarchical Gantt Chart Support** with the following features:

### 1. Hierarchical Data Model
- Support 3-level task hierarchy: Program → Project → Phase/Task
- Enable collapsible/expandable groups in Excel
- Maintain parent-child relationships and roll-up progress

### 2. Enhanced Schema Support
```json
{
  "tasks": [
    {
      "id": "program_1",
      "name": "Program Name", 
      "type": "program",
      "subtasks": [
        {
          "id": "project_1_1",
          "name": "Project 1.1: Name",
          "type": "project", 
          "subtasks": [
            {
              "id": "phase_1",
              "name": "Phase 1: Details",
              "type": "task",
              "subtasks": []
            }
          ]
        }
      ]
    }
  ]
}
```

### 3. Half-Sprint Timeline Grouping
- Timeline header shows weeks/half-sprints instead of individual dates
- Configurable sprint length (default: 2 weeks = 1 sprint, 1 week = half-sprint)
- Automatic date-to-half-sprint calculation
- Compact horizontal layout (weeks instead of days)

### 4. Enhanced Visual Features
- **Resource Assignment Column**: Dedicated column showing assigned resources per task
- **Dependency Arrows**: Visual lines showing task dependencies
- **Progress Roll-up**: Parent tasks show aggregated progress from children
- **Color Coding**: Consistent colors by project/hierarchy level

### 5. Excel Output Enhancements
- Grouped rows with expand/collapse functionality
- Indentation showing hierarchy levels
- Resource assignments clearly visible
- Half-sprint timeline headers
- Professional formatting with hierarchy indicators

## Consequences

### Positive
- **Better Project Understanding**: Clear hierarchy makes complex projects easier to understand
- **Compact Layout**: Half-sprint timeline reduces horizontal scrolling significantly  
- **Resource Visibility**: Clear assignment information helps with resource planning
- **Professional Output**: Excel grouping provides interactive project exploration
- **Backward Compatibility**: Existing flat task lists will still work (treated as single project)

### Negative
- **Implementation Complexity**: Requires significant changes to data processing, layout, and export
- **Schema Changes**: New hierarchical schema may require data migration
- **Excel Complexity**: Grouped rows and advanced formatting increase file complexity
- **Performance Impact**: Processing hierarchical data and dependencies may be slower

### Risk Mitigation
- Implement backward compatibility for existing flat schemas
- Provide configuration option to disable hierarchy (fallback to current behavior)
- Extensive testing with both hierarchical and flat data structures
- Clear documentation for schema migration
