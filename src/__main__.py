"""Main entry point for the Call Me Maybe CLI."""

from src.cli import parse_cli_args, write_output_file
from src.loaders import load_function_catalog, load_test_prompts


def main() -> None:
    """Coordinate ingestion and pipeline execution."""
    args = parse_cli_args()

    catalog = load_function_catalog(args.functions_definition)
    prompts = load_test_prompts(args.input)

    fn_count = len(catalog.functions)
    print(
        f"Successfully loaded {fn_count} functions "
        f"and {len(prompts)} prompts."
    )

    results: list[dict[str, object]] = []
    write_output_file(args.output, results)


if __name__ == "__main__":
    main()
