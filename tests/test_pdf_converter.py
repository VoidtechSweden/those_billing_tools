import subprocess
import sys

import pytest
from billing.pdf_converter import InvoicePdfConverter
from tests.conftest import temporary_config


@pytest.fixture
def convert(tmp_path, monkeypatch):
    """Convert an invoice with a fake LibreOffice that exits with the given code"""

    def run(returncode=0, converter_exists=True):
        invoice_path = tmp_path / "invoice.xlsx"
        invoice_path.touch()
        converter = tmp_path / ("soffice.exe" if sys.platform == "win32" else "soffice")
        if converter_exists:
            converter.touch()

        def fake_run(command, **kwargs):
            assert command[0] == str(converter)
            assert str(invoice_path) in command
            # Also on failure, since an incomplete PDF may be left behind
            (tmp_path / "invoice.pdf").touch()
            return subprocess.CompletedProcess(command, returncode, "", "")

        monkeypatch.setattr(subprocess, "run", fake_run)
        with temporary_config([("billing", "pdf_converter", str(converter))]):
            return InvoicePdfConverter.convert_invoice(str(invoice_path))

    return run


def test_pdf_path_is_returned(convert, tmp_path):
    """
    TEST: Converting an invoice to PDF

    EXPECTED: The path to the PDF next to the invoice is returned
    """

    assert convert() == str(tmp_path / "invoice.pdf")


@pytest.mark.parametrize(
    "failure", [{"returncode": 1}, {"converter_exists": False}], ids=str
)
def test_failed_conversion(convert, failure):
    """
    TEST: Converting an invoice when LibreOffice fails or is not installed

    EXPECTED: No path is returned, so that the summary does not claim that a PDF exists
    """

    assert convert(**failure) is None


def test_other_program_is_not_run(tmp_path, monkeypatch):
    """
    TEST: Converting an invoice when pdf_converter is another program than LibreOffice

    EXPECTED: The program is not run and no path is returned
    """

    invoice_path = tmp_path / "invoice.xlsx"
    invoice_path.touch()
    commands = []
    monkeypatch.setattr(
        subprocess, "run", lambda command, **kwargs: commands.append(command)
    )

    with temporary_config([("billing", "pdf_converter", sys.executable)]):
        assert InvoicePdfConverter.convert_invoice(str(invoice_path)) is None

    assert commands == []
