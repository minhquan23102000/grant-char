"""
CLI interface for Gantt Chart generation.

This module provides the command-line interface for generating
Excel Gantt charts from JSON input files.
"""

from pathlib import Path
from typing import Optional

import click
from loguru import logger

from ..data_processing.adapters.json_parser import JsonGanttParser
from ..data_processing.domain.services import GanttDataProcessor
from ..file_export.excel_gantt_writer import ExcelGanttWriter
from ..chart_generation.domain.visual_elements import ColorScheme


# Configure loguru to show INFO level and above
logger.remove()  # Remove default handler
logger.add(
    lambda msg: click.echo(msg, err=True),
    format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | <level>{message}</level>",
    level="INFO"
)


@click.command()
@click.argument(
    'input_file',
    type=click.Path(exists=True, dir_okay=False, path_type=Path)
)
@click.option(
    '-o', '--output',
    type=click.Path(dir_okay=False, path_type=Path),
    help='Output Excel file path (default: input_file_name.xlsx)'
)
@click.option(
    '-s', '--scheme',
    type=click.Choice(['default', 'professional', 'high_contrast', 'colorblind_friendly', 'dark_mode']),
    default='default',
    help='Color scheme for the chart'
)
@click.option(
    '-v', '--verbose',
    is_flag=True,
    help='Enable verbose logging'
)
@click.version_option(version='1.0.0', prog_name='Gantt Chart CLI')
def generate_gantt(
    input_file: Path,
    output: Optional[Path],
    scheme: str,
    verbose: bool
) -> None:
    """
    Generate Excel Gantt chart from JSON input file.
    
    This tool reads a .gantt JSON file containing project tasks, resources,
    and timeline information, then generates a formatted Excel Gantt chart.
    
    Example usage:
    
        gantt-cli project.gantt -o project_chart.xlsx -s professional
    """
    try:
        # Configure logging level
        if verbose:
            logger.remove()
            logger.add(
                lambda msg: click.echo(msg, err=True),
                format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{line}</cyan> | <level>{message}</level>",
                level="DEBUG"
            )
        
        # Determine output path
        if output is None:
            output = input_file.with_suffix('.xlsx')
        
        click.echo(f"🔄 Processing {input_file}")
        click.echo(f"📊 Generating Gantt chart with {scheme} color scheme")
        
        # Parse input file
        parser = JsonGanttParser()
        gantt_data = parser.parse_file(input_file)
        
        # Process the data
        processor = GanttDataProcessor()
        processed_tasks, processed_resources, project_timeline = processor.process_gantt_data(gantt_data)
        
        # Generate Excel file
        color_scheme = ColorScheme(scheme)
        writer = ExcelGanttWriter(color_scheme=color_scheme)
        
        writer.write_gantt_chart(
            tasks=processed_tasks,
            resources=processed_resources,
            project_timeline=project_timeline,
            output_path=output,
            project_name=gantt_data.metadata.name
        )
        
        # Success message
        click.echo(f"✅ Successfully generated Gantt chart: {output}")
        click.echo(f"📈 Chart contains {len(processed_tasks)} tasks and {len(processed_resources)} resources")
        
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
    'input_file',
    type=click.Path(exists=True, dir_okay=False, path_type=Path)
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
        parser = JsonGanttParser()
        gantt_data = parser.parse_file(input_file)
        
        # Process data to check for logical issues
        processor = GanttDataProcessor()
        processed_tasks, processed_resources, project_timeline = processor.process_gantt_data(gantt_data)
        
        # Report validation results
        click.echo("✅ File is valid!")
        click.echo(f"📋 Project: {gantt_data.metadata.name}")
        click.echo(f"📅 Timeline: {project_timeline.start_date} to {project_timeline.end_date}")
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
cli.add_command(generate_gantt, name='generate')
cli.add_command(validate)


if __name__ == '__main__':
    cli()
