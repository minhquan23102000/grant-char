"""Main entry point for the Gantt Chart CLI tool."""

from src.cli.gantt_cli import cli

def main():
    """Main entry point that delegates to the CLI interface."""
    cli()

if __name__ == "__main__":
    main()
