# Gantt Chart CLI Tool - User Guide

## Overview

The Gantt Chart CLI Tool is a command-line application that generates Excel-formatted Gantt charts from JSON data files following a specific `.gantt` schema format.

## Features

- 📊 **Excel Output**: Generates professionally formatted Excel Gantt charts
- 🎨 **Multiple Color Schemes**: Choose from 5 different color schemes including colorblind-friendly options
- 🔗 **Dependency Management**: Automatically resolves task dependencies and calculates critical paths
- 👥 **Resource Tracking**: Manages resource assignments and utilization
- ✅ **Validation**: Built-in validation with detailed error reporting
- 📈 **Progress Tracking**: Visual progress indicators for tasks

## Installation

1. Ensure Python 3.11+ is installed
2. Clone the repository
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

### Generate Gantt Chart

```bash
python main.py generate input_file.gantt [options]
```

**Options:**
- `-o, --output PATH`: Output Excel file path (default: input_file_name.xlsx)
- `-s, --scheme SCHEME`: Color scheme (default, professional, high_contrast, colorblind_friendly, dark_mode)
- `-v, --verbose`: Enable verbose logging
- `--version`: Show version information

**Example:**
```bash
python main.py generate project.gantt -o project_chart.xlsx -s professional -v
```

### Validate Input File

```bash
python main.py validate input_file.gantt
```

Validates the input file without generating output, reporting any errors or warnings.

## File Format

The tool expects JSON files with a `.gantt` extension containing:

### Schema Structure

```json
{
  "metadata": {
    "name": "Project Name",
    "description": "Project description",
    "start_date": "2024-01-01",
    "end_date": "2024-01-31",
    "created_by": "Project Manager"
  },
  "resources": [
    {
      "id": "dev_1",
      "name": "Alice Developer",
      "role": "Senior Developer",
      "email": "alice@company.com"
    }
  ],
  "tasks": [
    {
      "id": "task_1",
      "name": "Development Phase",
      "description": "Main development work",
      "start_date": "2024-01-01",
      "end_date": "2024-01-15",
      "status": "in_progress",
      "priority": "high",
      "progress_percent": 60,
      "assigned_resources": ["dev_1"],
      "dependencies": []
    }
  ]
}
```

### Field Descriptions

#### Metadata
- `name` (required): Project name
- `description` (optional): Project description
- `start_date` (required): Project start date (YYYY-MM-DD)
- `end_date` (optional): Project end date (YYYY-MM-DD)
- `created_by` (optional): Name of project creator

#### Resources
- `id` (required): Unique identifier
- `name` (required): Display name
- `role` (optional): Job title or role
- `email` (optional): Contact email

#### Tasks
- `id` (required): Unique identifier
- `name` (required): Task name
- `description` (optional): Task description
- `start_date` (required): Planned start date (YYYY-MM-DD)
- `end_date` (required): Planned end date (YYYY-MM-DD)
- `status` (optional): not_started, in_progress, completed, blocked, cancelled
- `priority` (optional): low, medium, high, critical
- `progress_percent` (optional): Completion percentage (0-100)
- `assigned_resources` (optional): Array of resource IDs
- `dependencies` (optional): Array of task IDs that must complete first

## Color Schemes

- **default**: Blue-based professional colors
- **professional**: Muted, business-appropriate colors
- **high_contrast**: High contrast colors for better visibility
- **colorblind_friendly**: Colors designed for colorblind users
- **dark_mode**: Dark background with bright accents

## Output Format

The generated Excel file includes:

- **Project title** and timeline information
- **Task list** with start dates, durations, progress, and status
- **Visual Gantt bars** color-coded by status and priority
- **Timeline header** with date labels
- **Progress indicators** showing completion percentage
- **Critical path highlighting** for important tasks

## Examples

### Basic Usage
```bash
python main.py generate sample_project.gantt
```

### With Custom Output and Color Scheme
```bash
python main.py generate project.gantt -o charts/project.xlsx -s colorblind_friendly
```

### Validation Only
```bash
python main.py validate project.gantt
```

## Troubleshooting

### Common Errors

**"File not found"**
- Ensure the input file path is correct
- Check that the file has a `.gantt` or `.json` extension

**"Data validation failed"**
- Review the file format against the schema
- Check for missing required fields
- Verify date formats (YYYY-MM-DD)

**"Circular dependencies detected"**
- Review task dependencies for circular references
- Use the validate command to identify problematic dependencies

**"Resource validation failed"**
- Ensure all `assigned_resources` reference valid resource IDs
- Check that resource IDs are unique

### Getting Help

Use the `--help` flag with any command for detailed usage information:

```bash
python main.py --help
python main.py generate --help
python main.py validate --help
```

## Architecture

The tool follows hexagonal architecture principles with four bounded contexts:

1. **DataProcessing**: JSON parsing and validation
2. **ChartGeneration**: Layout calculation and visual design
3. **FileExport**: Excel file generation
4. **CLI**: Command-line interface

This design ensures clean separation of concerns and makes the system easily testable and maintainable.
