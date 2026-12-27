from billing import billing_tools
from billing.fields.invoice_field import InvoiceField
from billing.pdf_converter import InvoicePdfConverter, PdfConversionError
from config.config import Configuration
from utils import output_tools, platform_tools

import os
from copy import copy

openpyxl = platform_tools.try_import("openpyxl")
PageSetupProperties = openpyxl.worksheet.properties.PageSetupProperties

BILL_FILE_TYPE = ".xlsx"


class Invoice:
    """
    Invoice to change invoice fields in a template file and write to a new file
    """

    def __init__(self, template_file: str) -> None:
        self._invoice_fields: list[InvoiceField] = []
        self._template_file: str = template_file
        self._invoice_number: int = 0
        self._invoice_path: str = ""
        self._pdf_path: str = ""
        self.pdf_error: str = ""

    def add_field(self, field: InvoiceField) -> None:
        """
        Add an invoice field to be written
        """
        self._invoice_fields.append(field)

    def add_fields(self, fields: list[InvoiceField]) -> None:
        """
        Add multiple invoice fields to be written
        """
        self._invoice_fields.extend(fields)

    def set_invoice_number(self, invoice_number: int) -> None:
        """
        Set the invoice number
        """
        self._invoice_number = invoice_number
        self._invoice_path = billing_tools.create_invoice_path(invoice_number)

    def write_invoice(self) -> None:
        """
        Write the invoice to the specified path
        """
        assert self._invoice_number != 0, "Invoice number not set"
        assert self._invoice_path != "", "Invoice path not set"

        wb = openpyxl.load_workbook(self._template_file)
        ws = wb.active

        # Write all fields
        for field in self._invoice_fields:
            ws[field.get_field()] = field.get_value()

        # If a "-Bold" font is missing, its replacement is only bold if the bold flag is set
        for sheet in wb.worksheets:
            for row in sheet.iter_rows():
                for cell in row:
                    if (cell.font.name or "").lower().endswith("-bold"):
                        font = copy(cell.font)
                        font.name = font.name[: -len("-bold")]
                        font.bold = True
                        cell.font = font

        # A missing template font can widen the columns past the only page in the PDF
        ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
        ws.page_setup.fitToWidth = 1
        ws.page_setup.fitToHeight = 0  # Any number of pages

        wb.save(self._invoice_path)

        if Configuration.instance().billing.create_pdf:
            try:
                self._pdf_path = InvoicePdfConverter.convert_invoice(self._invoice_path)
            except PdfConversionError as e:
                self.pdf_error = str(e)

    def print_summary(self) -> None:
        output_tools.heading("SUMMARY")
        output_tools.rows(
            [
                *(
                    (field.get_description(), field.get_value())
                    for field in self._invoice_fields
                ),
                ("Excel", os.path.normpath(self._invoice_path)),
                (
                    "PDF",
                    (
                        os.path.normpath(self._pdf_path)
                        if self._pdf_path
                        else "Not created"
                    ),
                ),
            ]
        )
