import shutil
import subprocess
import sys
import xml.etree.ElementTree as ElementTree
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import url2pathname

import pytest
from billing.pdf_converter import InvoicePdfConverter, PdfConversionError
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
            profile = next(a for a in command if a.startswith("-env:")).split("=")[1]
            settings = Path(url2pathname(urlparse(profile).path), "user")
            # Kept for the tests, since the profile is removed after the conversion
            shutil.copy(settings / "registrymodifications.xcu", tmp_path)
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


def test_swedish_style_is_used(convert, tmp_path):
    """
    TEST: Converting an invoice to PDF

    EXPECTED: LibreOffice is set to Swedish, so that numbers are written as 826,5 and not 826.5
    """

    convert()

    settings = ElementTree.parse(tmp_path / "registrymodifications.xcu")
    name = "{http://openoffice.org/2001/registry}name"
    values = {prop.get(name): prop.findtext("value") for prop in settings.iter("prop")}
    assert values == {"ooSetupSystemLocale": "sv-SE"}


@pytest.mark.parametrize(
    "failure, message",
    [
        ({"returncode": 1}, "returned an error"),
        ({"converter_exists": False}, "Check pdf_converter"),
    ],
    ids=str,
)
def test_failed_conversion(convert, failure, message):
    """
    TEST: Converting an invoice when LibreOffice fails or is not installed

    EXPECTED: The reason is raised, so that the summary does not claim that a PDF exists
    """

    with pytest.raises(PdfConversionError, match=message):
        convert(**failure)


def test_other_program_is_not_run(tmp_path, monkeypatch):
    """
    TEST: Converting an invoice when pdf_converter is another program than LibreOffice

    EXPECTED: The program is not run and the reason is raised
    """

    invoice_path = tmp_path / "invoice.xlsx"
    invoice_path.touch()
    commands = []
    monkeypatch.setattr(
        subprocess, "run", lambda command, **kwargs: commands.append(command)
    )

    with temporary_config([("billing", "pdf_converter", sys.executable)]):
        with pytest.raises(PdfConversionError, match="Check pdf_converter"):
            InvoicePdfConverter.convert_invoice(str(invoice_path))

    assert commands == []
