from datetime import datetime

from utils import exit_tools
import locale


def input_password(prompt: str) -> str:
    """
    Prompt the user for a password (input hidden)
    """
    import getpass

    while True:
        password = getpass.getpass(f"{prompt}: ")
        if password:
            return password
        else:
            print("[ERROR] Password can not be empty.")


def __input_number(
    prompt: str, default: float | int | None, force_integer: bool
) -> float | int:
    """
    Prompt the user for a number, with a default value
    """
    value: float | int = -1
    while True:
        if default is None:
            user_input = input(f"{prompt}: ")
        else:
            user_input = input(f"{prompt} [{default}]: ")
        if default is not None and user_input == "":
            return default
        try:
            if force_integer:
                value = int(user_input)
            else:
                value = locale.atof(user_input)
            if value > 0:
                return value
            else:
                print(
                    "[ERROR] Please enter a positive "
                    + ("integer." if force_integer else "number.")
                )
        except ValueError:
            print(
                "[ERROR] Invalid input. Please enter a positive "
                + ("integer." if force_integer else "number.")
            )


def input_number(prompt: str, default: float | None = None) -> float:
    """
    Wrapper for __input_number to handle float inputs
    """
    return float(__input_number(prompt, default, False))


def input_integer(prompt: str, default: int | None = None) -> int:
    """
    Wrapper for __input_number to handle integer inputs
    """
    return int(__input_number(prompt, default, True))


def input_date(prompt: str, default: datetime) -> datetime:
    """
    Prompt the user for a date in YYYY-MM-DD format, with a default value
    """

    while True:
        user_input = input(f"{prompt} [{default.strftime('%Y-%m-%d')}]: ")
        if user_input == "":
            return default
        try:
            date = datetime.strptime(user_input, "%Y-%m-%d")
            return date
        except ValueError:
            print(
                "[ERROR] Invalid date format. Please enter a date in the format YYYY-MM-DD."
            )


def select_indexed_item(
    prompt: str, items: list[str], optional_selection: bool = False
) -> tuple[str, int] | tuple[None, None]:
    """
    Prompt the user to select an item from a list by index
    returns the selected item and its index
    """
    if not items:
        print("No items to choose from.")
        return None, None
    print("")
    print(prompt)
    for idx, item in enumerate(items):
        print(f"{idx + 1:>3}  {item}")
    while True:
        user_input = input(
            f"Number (1-{len(items)}{', or Enter to skip' if optional_selection else ''}): "
        )
        if optional_selection:
            if user_input == "":
                return None, None
        try:
            index = int(user_input)
            if 1 <= index <= len(items):
                return items[index - 1], index
        except ValueError:
            pass
        print(
            f"[ERROR] {user_input or 'Empty answer'} is not in the list. Enter 1 to {len(items)}."
        )


if __name__ == "__main__":
    exit_tools.paused_exit("This is a support module and should not be run directly")
