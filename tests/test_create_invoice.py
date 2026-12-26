import sys

import openpyxl
import pytest

import create_invoice
from tests.conftest import temporary_config


@pytest.fixture
def run_create_invoice(tmp_path):
    """Run create_invoice.py with a template that has two optional items and one expenditure"""

    template = openpyxl.Workbook()
    sheet = template.worksheets[0]
    for row, description, unit, price in [
        (28, "Normal hours", "h", 100),
        (29, "Overtime", "h", 150),
        (30, "Travel", "km", 25),
        (31, "Expenditure", "st", 0),
    ]:
        sheet[f"B{row}"] = description
        sheet[f"D{row}"] = unit
        sheet[f"E{row}"] = price
    template.save(tmp_path / "Fakturamall.xlsx")

    def run(config_fields=[]):
        with temporary_config(
            [
                ("billing", "invoices_path", str(tmp_path)),
                ("billing", "template_path", str(tmp_path)),
                ("billing", "create_pdf", "False"),
                *config_fields,
            ]
        ):
            create_invoice.main()

    return run


def test_values_are_written_to_the_correct_cells(
    run_create_invoice, answer_prompts, tmp_path
):
    """
    TEST: Creating an invoice with normal hours and one optional item

    EXPECTED: The values end up in the correct cells, and items not selected are left empty
    """

    # Date, invoice number, hours, item 2 (Travel), its amount, no more items, exit
    answer_prompts("2025-03-31", "12", "160.5", "2", "30", "", "")
    with pytest.raises(SystemExit):
        run_create_invoice()

    sheet = openpyxl.load_workbook(tmp_path / "MyCompany Faktura 12.xlsx").worksheets[0]
    assert sheet["G18"].value == 12
    assert sheet["G19"].value == "MARS"
    assert sheet["G20"].value == "2025-03-31"
    assert sheet["C28"].value == 160.5
    assert sheet["C29"].value is None
    assert sheet["C30"].value == 30


def test_all_items_can_be_selected(run_create_invoice, answer_prompts, tmp_path):
    """
    TEST: Selecting every optional item, so that the list shrinks between the selections

    EXPECTED: Each amount ends up at its own item, and the expenditure is never offered
    """

    # Last item first, so that only Overtime is left as item 1. Then nothing is left to offer
    answer_prompts("2025-03-31", "1", "8", "2", "30", "1", "5", "")
    with pytest.raises(SystemExit):
        run_create_invoice()

    sheet = openpyxl.load_workbook(tmp_path / "MyCompany Faktura 1.xlsx").worksheets[0]
    assert sheet["C29"].value == 5
    assert sheet["C30"].value == 30
    assert sheet["C31"].value is None


def test_existing_invoice_is_not_overwritten(
    run_create_invoice, answer_prompts, tmp_path
):
    """
    TEST: Creating an invoice with a number that is already used

    EXPECTED: The script exits and the existing file is unchanged
    """

    existing = tmp_path / "MyCompany Faktura 1.xlsx"
    existing.write_bytes(b"existing invoice")

    answer_prompts("2025-03-31", "1", "")
    with pytest.raises(SystemExit) as exit_info:
        run_create_invoice()

    assert existing.read_bytes() == b"existing invoice"
    assert exit_info.value.code == 1


def test_missing_pdf_is_reported(run_create_invoice, answer_prompts, tmp_path, capsys):
    """
    TEST: Creating an invoice when LibreOffice is not installed

    EXPECTED: The Excel file is saved, and the ending warns that there is no PDF and why
    """

    converter = "soffice.exe" if sys.platform == "win32" else "soffice"
    answer_prompts("2025-03-31", "1", "8", "", "")
    with pytest.raises(SystemExit):
        run_create_invoice(
            [
                ("billing", "create_pdf", "True"),
                ("billing", "pdf_converter", str(tmp_path / converter)),
            ]
        )

    assert (tmp_path / "MyCompany Faktura 1.xlsx").exists()
    ending = capsys.readouterr().out.split("[WARNING]")[1]
    assert "without a PDF" in ending
    assert "LibreOffice was not found" in ending
