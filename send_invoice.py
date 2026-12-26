#!/usr/bin/env python3
# flake8: noqa: E402

from utils.platform_tools import ensure_python3

ensure_python3()

import os
import sys

from config.config import Configuration
from utils import exit_tools, input_tools, output_tools

from billing import billing_tools
from mail import email


def main() -> None:
    config = Configuration.instance()
    output_tools.heading(f"SEND INVOICE - {config.identification.company}")
    output_tools.rows([("Config", config.config_file)])
    print("")

    # Get invoice number
    invoice_number = input_tools.input_integer(
        "Invoice number", billing_tools.get_latest_invoice_nr()
    )

    # Check that the invoice files exists
    invoices_path = billing_tools.get_invoice_path_from_nr(invoice_number)
    if invoices_path is None:
        exit_tools.error_exit(f"Could not find invoice {invoice_number}")
    elif Configuration.instance().mailing.send_pdf:
        pdf_path = invoices_path.replace(".xlsx", ".pdf")
        if not os.path.exists(pdf_path):
            exit_tools.error_exit(
                f"Could not find PDF file '{pdf_path}'\nNo email was sent."
            )

    # Send the invoice email
    invoice_email = email.Email(
        recipient=Configuration.instance().mailing.invoice_recipient,
        subject_text=Configuration.instance().mailing.invoice_subject,
        body_text=Configuration.instance().mailing.invoice_body,
        cc_recipient=Configuration.instance().mailing.invoice_cc,
        attachment_path=invoices_path,
    )

    email_count = 2 if config.mailing.send_pdf else 1
    output_tools.heading(f"EMAIL 1 OF {email_count} - Excel invoice")
    if not invoice_email.send():
        exit_tools.error_exit("Could not send Excel invoice email")
    results: list[tuple[str, object]] = [
        ("Excel invoice", "Skipped" if invoice_email.skipped else "Sent")
    ]

    # Optionally send the PDF as well
    if Configuration.instance().mailing.send_pdf:
        pdf_email = email.Email(
            recipient=Configuration.instance().mailing.pdf_recipient,
            subject_text=Configuration.instance().mailing.pdf_subject,
            body_text=Configuration.instance().mailing.pdf_body,
            cc_recipient=None,
            attachment_path=pdf_path,
        )
        output_tools.heading(f"EMAIL 2 OF {email_count} - PDF invoice")
        pdf_sent = pdf_email.send()
        results.append(
            (
                "PDF invoice",
                "Skipped" if pdf_email.skipped else "Sent" if pdf_sent else "Failed",
            )
        )

    output_tools.heading("RESULT")
    output_tools.rows(results)
    if config.mailing.send_pdf and not pdf_sent:
        exit_tools.error_exit(
            "Could not send PDF invoice email\nRun again, and skip the Excel email if it is already sent."
        )
    exit_tools.paused_exit("")


if __name__ == "__main__":
    sys.excepthook = exit_tools.ows_abort_handler
    main()
