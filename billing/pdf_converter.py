import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from config.config import Configuration

CHECK_CONFIG = "Check pdf_converter in the configuration file."

# Decimal comma and Swedish dates, regardless of the language of the computer
SWEDISH_SETTINGS = """<?xml version="1.0" encoding="UTF-8"?>
<oor:items xmlns:oor="http://openoffice.org/2001/registry">
<item oor:path="/org.openoffice.Setup/L10N">
<prop oor:name="ooSetupSystemLocale" oor:op="fuse"><value>sv-SE</value></prop>
</item>
</oor:items>
"""


class PdfConversionError(Exception):
    """The PDF could not be created. The message tells the user why"""


class InvoicePdfConverter:

    @staticmethod
    def __get_expected_executable_name() -> str:
        if sys.platform == "win32":
            return "soffice.exe"
        elif sys.platform.startswith("linux"):
            return "soffice"
        else:
            assert False, f"Unsupported OS: {sys.platform}"

    @staticmethod
    def convert_invoice(invoice_path: str) -> str:
        """
        Convert the given excel invoice file to PDF using LibreOffice if installed
        Returns the path to the PDF file, or raises PdfConversionError if conversion failed
        """
        if not os.path.exists(invoice_path):
            raise PdfConversionError(
                f"The invoice file '{invoice_path}' does not exist."
            )

        pdf_converter = Configuration.instance().billing.pdf_converter
        # Check if the pdf_converter is a valid command with shutil.which , and use that path if found
        which_result = shutil.which(pdf_converter)
        if which_result is not None:
            pdf_converter = which_result

        # Checked after which, since it adds a missing .exe on Windows
        if not pdf_converter.lower().endswith(
            InvoicePdfConverter.__get_expected_executable_name()
        ):
            raise PdfConversionError(
                f"'{pdf_converter}' is not {InvoicePdfConverter.__get_expected_executable_name()}.\n{CHECK_CONFIG}"
            )

        if not os.path.exists(pdf_converter):
            raise PdfConversionError(
                f"LibreOffice was not found at '{pdf_converter}'.\n{CHECK_CONFIG}"
            )

        proposed_pdf_path = invoice_path.replace(".xlsx", ".pdf")
        print("\nCreating PDF ...")
        # A separate profile, since the user's own LibreOffice settings may use another locale
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
            settings_path = Path(profile, "user", "registrymodifications.xcu")
            settings_path.parent.mkdir()
            settings_path.write_text(SWEDISH_SETTINGS, encoding="utf-8")
            result = subprocess.run(
                [
                    pdf_converter,
                    f"-env:UserInstallation={Path(profile).as_uri()}",
                    "--headless",
                    "--convert-to",
                    'pdf:calc_pdf_Export:{"PageRange":{"type":"string","value":"1"},"ExportNotes":{"type":"boolean","value":false}}',
                    invoice_path,
                    "--outdir",
                    os.path.dirname(invoice_path),
                ],
                capture_output=True,
                text=True,
            )
        libreoffice_output = f"{result.stdout}\n{result.stderr}".strip()

        if result.returncode != 0:
            raise PdfConversionError(
                f"LibreOffice returned an error.\n{libreoffice_output}"
            )

        # Wait until file is created or timeout after 20 seconds
        import time

        start_time = time.time()
        while time.time() - start_time < 20:
            if os.path.exists(proposed_pdf_path):
                return proposed_pdf_path

            time.sleep(1)

        raise PdfConversionError(
            f"Timed out waiting for LibreOffice to create the file.\n{libreoffice_output}"
        )
