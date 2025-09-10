"""
CLI interface for Gantt Chart generation.

This module provides the command-line interface for generating
Excel Gantt charts from JSON input files.
"""

from pathlib import Path
from typing import Optional

import click
from loguru import logger

from ..chart_generation.domain.visual_elements import ColorScheme
from ..data_processing.adapters.hierarchical_json_parser import HierarchicalJsonParser
from ..data_processing.domain.services import GanttDataProcessor
from ..file_export.excel_gantt_writer import ExcelGanttWriter
from ..file_export.hierarchical_excel_writer import HierarchicalExcelGanttWriter

# Configure loguru to show INFO level and above
logger.remove()  # Remove default handler
logger.add(
    lambda msg: click.echo(msg, err=True),
    format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | <level>{message}</level>",
    level="INFO",
)


@click.command()
@click.argument(
    "input_file", type=click.Path(exists=True, dir_okay=False, path_type=Path)
)
@click.option(
    "-o",
    "--output",
    type=click.Path(dir_okay=False, path_type=Path),
    help="Output Excel file path (default: input_file_name.xlsx)",
)
@click.option(
    "-s",
    "--scheme",
    type=click.Choice(
        ["default", "professional", "high_contrast", "colorblind_friendly", "dark_mode"]
    ),
    default="default",
    help="Color scheme for the chart",
)
@click.option(
    "--hierarchy/--no-hierarchy",
    default=True,
    help="Enable hierarchical grouping (default: enabled)",
)
@click.option(
    "--sort/--no-sort",
    default=True,
    help="Enable task sorting by hierarchy (default: enabled)",
)
@click.option(
    "--merge-cells/--no-merge-cells",
    default=False,
    help="Enable merged cells for Project/Phase columns (default: disabled)",
)
@click.option(
    "--timeline-unit",
    type=click.Choice(["day", "week", "half-sprint"]),
    default="half-sprint",
    help="Timeline unit for chart display",
)
@click.option(
    "--sprint-length", type=int, default=2, help="Sprint length in weeks (default: 2)"
)
@click.option("-v", "--verbose", is_flag=True, help="Enable verbose logging")
@click.version_option(version="1.1.0", prog_name="Gantt Chart CLI")
def generate_gantt(
    input_file: Path,
    output: Optional[Path],
    scheme: str,
    hierarchy: bool,
    sort: bool,
    merge_cells: bool,
    timeline_unit: str,
    sprint_length: int,
    verbose: bool,
) -> None:
    """
    Generate hierarchical Excel Gantt chart from JSON input file.

    This tool reads a .gantt JSON file containing hierarchical project tasks, resources,
    and timeline information, then generates a formatted Excel Gantt chart with
    collapsible groups and half-sprint timeline support.

    Example usage:

        gantt-cli project.gantt -o project_chart.xlsx -s professional
        gantt-cli project.gantt --timeline-unit half-sprint --sprint-length 3
        gantt-cli project.gantt --no-hierarchy  # Disable hierarchy for flat view
    """
    try:
        # Configure logging level
        if verbose:
            logger.remove()
            logger.add(
                lambda msg: click.echo(msg, err=True),
                format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{line}</cyan> | <level>{message}</level>",
                level="DEBUG",
            )

        # Determine output path
        if output is None:
            output = input_file.with_suffix(".xlsx")

        click.echo(f"🔄 Processing {input_file}")
        click.echo(
            f"📈 Generating {'hierarchical' if hierarchy else 'flat'} Gantt chart"
        )
        click.echo(
            f"🧭 Sorting: {'enabled' if sort else 'disabled'} | Merged cells: {'enabled' if merge_cells else 'disabled'}"
        )
        click.echo(
            f"🎨 Using {scheme} color scheme with {timeline_unit} timeline units"
        )
        if timeline_unit == "half-sprint":
            click.echo(f"⏰ Sprint configuration: {sprint_length} weeks per sprint")

        # Parse input file
        parser = HierarchicalJsonParser()
        gantt_data = parser.parse_file(input_file)

        # Process the data
        processor = GanttDataProcessor()
        processed_tasks, processed_resources, project_timeline = (
            processor.process_gantt_data(gantt_data)
        )

        # Generate Excel file
        color_scheme = ColorScheme(scheme)

        # Choose writer based on hierarchy option
        if hierarchy:
            writer = HierarchicalExcelGanttWriter(
                color_scheme=color_scheme,
                enable_excel_groups=True,
                indentation_character="  ",
                disable_sorting=not sort,
                enable_merged_cells=merge_cells,
                timeline_unit=timeline_unit,
                sprint_length_weeks=sprint_length,
            )
        else:
            writer = ExcelGanttWriter(
                color_scheme=color_scheme,
                timeline_unit=timeline_unit
            )

        writer.write_gantt_chart(
            tasks=processed_tasks,
            resources=processed_resources,
            project_timeline=project_timeline,
            output_path=output,
            project_name=gantt_data.metadata.name,
        )

        # Success message
        click.echo(
            f"✅ Successfully generated {'hierarchical' if hierarchy else 'flat'} Gantt chart: {output}"
        )

        # Count hierarchical structure
        def count_hierarchical_tasks(tasks):
            total = len(tasks)
            programs = sum(
                1 for t in tasks if hasattr(t, "level") and getattr(t, "level", 0) == 0
            )
            projects = sum(
                1 for t in tasks if hasattr(t, "level") and getattr(t, "level", 0) == 1
            )
            for task in tasks:
                if hasattr(task, "subtasks") and task.subtasks:
                    subtotal, subprograms, subprojects = count_hierarchical_tasks(
                        task.subtasks
                    )
                    total += subtotal
                    programs += subprograms
                    projects += subprojects
            return total, programs, projects

        if hierarchy and hasattr(gantt_data.tasks[0], "subtasks"):
            total_tasks, programs, projects = count_hierarchical_tasks(gantt_data.tasks)
            click.echo(
                f"📈 Hierarchical structure: {programs} programs, {projects} projects, {total_tasks} total tasks"
            )
        else:
            click.echo(
                f"📈 Chart contains {len(processed_tasks)} tasks and {len(processed_resources)} resources"
            )

        if gantt_data.timeline_config and timeline_unit == "half-sprint":
            click.echo(
                f"⏰ Timeline: {gantt_data.timeline_config.unit} units ({gantt_data.timeline_config.sprint_length_weeks}-week sprints)"
            )

        # Show critical path info if any
        critical_tasks = [t for t in processed_tasks if t.is_critical_path]
        if critical_tasks:
            click.echo(f"⚠️  Critical path contains {len(critical_tasks)} tasks")

        # Show overdue tasks warning
        overdue_tasks = [t for t in processed_tasks if t.is_overdue]
        if overdue_tasks:
            click.echo(f"🔴 {len(overdue_tasks)} tasks are overdue", err=True)

    except FileNotFoundError:
        click.echo(f"❌ Error: Input file not found: {input_file}", err=True)
        raise click.Abort()

    except ValueError as e:
        click.echo(f"❌ Data validation error: {e}", err=True)
        raise click.Abort()

    except Exception as e:
        click.echo(f"❌ Unexpected error: {e}", err=True)
        if verbose:
            logger.exception("Full error details:")
        raise click.Abort()


@click.command()
@click.argument(
    "input_file", type=click.Path(exists=True, dir_okay=False, path_type=Path)
)
def validate(input_file: Path) -> None:
    """
    Validate a .gantt JSON file without generating output.

    This command checks if the input file is valid and reports
    any errors or warnings about the project data.
    """
    try:
        click.echo(f"🔍 Validating {input_file}")

        # Parse and validate file
        parser = HierarchicalJsonParser()
        gantt_data = parser.parse_file(input_file)

        # Process data to check for logical issues
        processor = GanttDataProcessor()
        processed_tasks, processed_resources, project_timeline = (
            processor.process_gantt_data(gantt_data)
        )

        # Report validation results
        click.echo("✅ File is valid!")
        click.echo(f"📋 Project: {gantt_data.metadata.name}")
        click.echo(
            f"📅 Timeline: {project_timeline.start_date} to {project_timeline.end_date}"
        )
        click.echo(f"📝 Tasks: {len(processed_tasks)}")
        click.echo(f"👥 Resources: {len(processed_resources)}")

        # Check for potential issues
        issues = []

        # Check for overallocated resources
        overallocated = [r for r in processed_resources if r.is_overallocated]
        if overallocated:
            issues.append(f"{len(overallocated)} resources are over-allocated")

        # Check for tasks with dependencies
        tasks_with_deps = [t for t in processed_tasks if t.dependencies]
        if tasks_with_deps:
            click.echo(f"🔗 {len(tasks_with_deps)} tasks have dependencies")

        # Report issues
        if issues:
            click.echo("⚠️  Potential issues found:")
            for issue in issues:
                click.echo(f"   • {issue}")
        else:
            click.echo("✨ No issues detected!")

    except Exception as e:
        click.echo(f"❌ Validation failed: {e}", err=True)
        raise click.Abort()


# Create CLI group
@click.group()
def cli():
    """Gantt Chart CLI Tool - Generate Excel Gantt charts from JSON data."""
    pass


# Add commands to group
cli.add_command(generate_gantt, name="generate")
cli.add_command(validate)


if __name__ == "__main__":
    cli()
