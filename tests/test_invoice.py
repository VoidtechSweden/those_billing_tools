import openpyxl
from openpyxl.drawing.image import Image
from openpyxl.styles import Font
from PIL import Image as PILImage

from billing.invoice import Invoice
from tests.conftest import temporary_config


def test_template_image_is_kept(tmp_path):
    """
    TEST: Writing an invoice from a template with a logo

    EXPECTED: The logo is still in the invoice
    """

    logo_path = tmp_path / "logo.png"
    PILImage.new("RGB", (10, 10)).save(logo_path)
    template = openpyxl.Workbook()
    template.worksheets[0].add_image(Image(str(logo_path)), "A1")
    template.save(tmp_path / "template.xlsx")

    config_fields = [
        ("billing", "invoices_path", str(tmp_path)),
        ("billing", "create_pdf", "False"),
    ]
    with temporary_config(updated_fields=config_fields):
        invoice = Invoice(str(tmp_path / "template.xlsx"))
        invoice.set_invoice_number(1)
        invoice.write_invoice()

    written = openpyxl.load_workbook(tmp_path / "MyCompany Faktura 1.xlsx")
    assert len(written.worksheets[0]._images) == 1  # type: ignore[attr-defined]


def test_all_columns_fit_on_the_page(tmp_path):
    """
    TEST: Writing an invoice from a template that is not scaled to the page

    EXPECTED: The invoice is scaled to the page width, so that no columns are missing in the PDF
    """

    openpyxl.Workbook().save(tmp_path / "template.xlsx")

    config_fields = [
        ("billing", "invoices_path", str(tmp_path)),
        ("billing", "create_pdf", "False"),
    ]
    with temporary_config(updated_fields=config_fields):
        invoice = Invoice(str(tmp_path / "template.xlsx"))
        invoice.set_invoice_number(1)
        invoice.write_invoice()

    sheet = openpyxl.load_workbook(tmp_path / "MyCompany Faktura 1.xlsx").worksheets[0]
    assert sheet.sheet_properties.pageSetUpPr.fitToPage  # type: ignore[union-attr]
    assert sheet.page_setup.fitToWidth == 1
    assert sheet.page_setup.fitToHeight == 0


def test_bold_font_names_use_the_bold_flag(tmp_path):
    """
    TEST: Writing an invoice from a template with a "-Bold" font and a normal font

    EXPECTED: The "-Bold" font is replaced by its normal font with the bold flag, the other is unchanged
    """

    template = openpyxl.Workbook()
    template.worksheets[0]["A1"].font = Font(name="Akkurat-Bold", size=12)
    template.worksheets[0]["A2"].font = Font(name="Akkurat-Light", size=12)
    template.save(tmp_path / "template.xlsx")

    config_fields = [
        ("billing", "invoices_path", str(tmp_path)),
        ("billing", "create_pdf", "False"),
    ]
    with temporary_config(updated_fields=config_fields):
        invoice = Invoice(str(tmp_path / "template.xlsx"))
        invoice.set_invoice_number(1)
        invoice.write_invoice()

    sheet = openpyxl.load_workbook(tmp_path / "MyCompany Faktura 1.xlsx").worksheets[0]
    bold, light = sheet["A1"].font, sheet["A2"].font
    assert (bold.name, bold.bold, bold.size) == ("Akkurat", True, 12)
    assert (light.name, light.bold, light.size) == ("Akkurat-Light", False, 12)
