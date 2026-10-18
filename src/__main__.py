from src.cli import parse_cli_args , load_output_file
from src.loaders import load_function_catalog, load_test_prompts

def main() -> None:
    """Coordinate ingestion and pipeline execution."""
    args = parse_cli_args()

    # Step 1: Ingestion & Validation
    catalog = load_function_catalog(args.functions_definition)
    prompts = load_test_prompts(args.input)
    output_file = load_output_file(args.output)

    # For verification, log success:
    print(
        f"Successfully loaded {len(catalog.functions)} functions and {len(prompts)} prompts."
    )
    output_file.close()

if __name__ == "__main__":
    main()