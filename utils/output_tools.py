from utils import exit_tools


def heading(title: str) -> None:
    """Print a section heading"""
    print(f"\n{title}")
    print("-" * 48)


def rows(values: list[tuple[str, object]]) -> None:
    """Print labels and values in two aligned columns"""
    width = max(16, *(len(label) for label, _ in values))
    for label, value in values:
        print(f"{label:<{width}} {value}")


if __name__ == "__main__":
    exit_tools.paused_exit("This is a support module and should not be run directly")
