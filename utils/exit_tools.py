from types import TracebackType
from typing import NoReturn


def paused_exit(message: str, exit_code: int = 0) -> NoReturn:
    """Pause the exit to allow user to read the message."""
    print(message)
    input("Press Enter to quit...")
    exit(exit_code)


def error_exit(message: str) -> NoReturn:
    """Pause the exit to allow user to read the error, and exit with an error code."""
    paused_exit(f"\n[ERROR] {message}", exit_code=1)


def ows_abort_handler(
    exc_type: type[BaseException],
    exc_value: BaseException,
    exc_traceback: TracebackType | None,
) -> None:
    """Handle unhandled exceptions and pause the exit to allow user to read the error."""
    # identify if used pressed ctrl+c
    if issubclass(exc_type, KeyboardInterrupt):
        paused_exit(message="\nAborted by user", exit_code=1)
    else:
        error_exit(f"Aborted due to error: {exc_value}")


if __name__ == "__main__":
    paused_exit("This is a support module and should not be run directly")
