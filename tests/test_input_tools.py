from datetime import datetime

import pytest
from utils import input_tools


@pytest.mark.parametrize("invalid", ["", "abc", "0", "-5"])
def test_number_is_asked_again_when_invalid(answer_prompts, invalid):
    """
    TEST: Entering an invalid number followed by a valid one

    EXPECTED: The invalid number is rejected and the valid one is returned
    """

    answer_prompts(invalid, "7.5")
    assert input_tools.input_number("Hours") == 7.5

    answer_prompts(invalid, "7.5", "7")
    assert input_tools.input_integer("Invoice number") == 7


def test_default_is_used_for_empty_input(answer_prompts):
    """
    TEST: Pressing enter at prompts that have a default value

    EXPECTED: The default values are returned
    """

    today = datetime(2025, 3, 31)

    answer_prompts("", "")
    assert input_tools.input_integer("Invoice number", 12) == 12
    assert input_tools.input_date("Date", today) == today


def test_date_is_asked_again_when_invalid(answer_prompts):
    """
    TEST: Entering dates that do not exist or have the wrong format, followed by a valid date

    EXPECTED: The valid date is returned
    """

    answer_prompts("2025-02-30", "31/3 2025", "2025-03-31")
    assert input_tools.input_date("Date", datetime.now()) == datetime(2025, 3, 31)


def test_select_item(answer_prompts):
    """
    TEST: Selecting from a list, with input outside of the list first

    EXPECTED: Only a listed item can be selected, and only an optional selection can be skipped
    """

    items = ["first", "last"]

    answer_prompts("0", "3", "abc", "", "2")
    assert input_tools.select_indexed_item("Select", items) == ("last", 2)

    answer_prompts("")
    assert input_tools.select_indexed_item(
        "Select", items, optional_selection=True
    ) == (None, None)
