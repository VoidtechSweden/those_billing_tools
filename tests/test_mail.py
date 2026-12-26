import smtplib
import ssl
from email.message import EmailMessage

import pytest
from tests.conftest import temporary_config
from utils import input_tools


class FakeSMTP:
    """Records sent mails instead of connecting to a server"""

    sent: list[EmailMessage] = []
    error: Exception | None = None
    tls_context: ssl.SSLContext | None = None

    def __init__(self, **kwargs):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def ehlo(self):
        pass

    def starttls(self, context=None):
        FakeSMTP.tls_context = context

    def login(self, user, password):
        pass

    def send_message(self, msg):
        if FakeSMTP.error:
            raise FakeSMTP.error
        FakeSMTP.sent.append(msg)
        return {}


def attachment_names(msg: EmailMessage) -> list[str | None]:
    return [part.get_filename() for part in msg.iter_attachments()]


@pytest.fixture
def fake_smtp(monkeypatch):
    FakeSMTP.sent = []
    FakeSMTP.error = None
    FakeSMTP.tls_context = None
    monkeypatch.setattr(smtplib, "SMTP", FakeSMTP)
    monkeypatch.setattr(input_tools, "input_password", lambda prompt: "password")
    return FakeSMTP


@pytest.fixture
def run_send_invoice(tmp_path):
    """Run send_invoice.py with an existing Excel invoice, and by default also a PDF"""

    def run(config_fields=[], with_pdf=True):
        (tmp_path / "MyCompany Faktura 1.xlsx").write_bytes(b"excel")
        if with_pdf:
            (tmp_path / "MyCompany Faktura 1.pdf").write_bytes(b"pdf")

        with temporary_config(
            [("billing", "invoices_path", str(tmp_path)), *config_fields]
        ):
            import send_invoice  # Reads the configuration on import

            send_invoice.main()

    return run


def test_server_certificate_is_verified(fake_smtp, answer_prompts):
    """
    TEST: Sending an email

    EXPECTED: The TLS connection verifies the certificate and hostname of the server
    """

    answer_prompts("")

    with temporary_config():
        from mail.email import Email  # Reads the configuration on import

        assert Email("to@domain.com", "subject", "body").send()

    assert fake_smtp.tls_context is not None
    assert fake_smtp.tls_context.verify_mode == ssl.CERT_REQUIRED
    assert fake_smtp.tls_context.check_hostname


def test_skip_already_sent_mail(fake_smtp, answer_prompts, run_send_invoice, capsys):
    """
    TEST: Skipping the Excel mail, as when only the PDF mail failed the last time

    EXPECTED: Only the PDF is sent, and the result says so
    """

    # Invoice number, Excel mail, PDF mail, exit
    answer_prompts("1", "s", "", "")
    with pytest.raises(SystemExit):
        run_send_invoice()

    assert [attachment_names(msg) for msg in fake_smtp.sent] == [
        ["MyCompany Faktura 1.pdf"]
    ]
    result = capsys.readouterr().out.split("RESULT")[1]
    assert "Excel invoice    Skipped\nPDF invoice      Sent\n" in result


def test_mails_reach_the_right_recipients(fake_smtp, answer_prompts, run_send_invoice):
    """
    TEST: Sending an invoice as both Excel and PDF

    EXPECTED: Each recipient gets the correct file, and both mails are copied to the sender
    """

    answer_prompts("1", "", "", "")
    with pytest.raises(SystemExit):
        run_send_invoice()

    excel_mail, pdf_mail = fake_smtp.sent

    assert excel_mail["To"] == "set_recipient_here@those.se"
    assert excel_mail["Cc"] == "set_cc_here@those.se"
    assert excel_mail["Bcc"] == "user@domain.com"
    assert excel_mail["Subject"] == "MyCompany faktura"
    assert attachment_names(excel_mail) == ["MyCompany Faktura 1.xlsx"]
    assert next(excel_mail.iter_attachments()).get_content() == b"excel"

    assert pdf_mail["To"] == "recipient_pdf@arkivplats.se"
    assert pdf_mail["Cc"] is None
    assert pdf_mail["Bcc"] == "user@domain.com"
    assert attachment_names(pdf_mail) == ["MyCompany Faktura 1.pdf"]
    assert next(pdf_mail.iter_attachments()).get_content() == b"pdf"


def test_debug_mode_only_mails_self(fake_smtp, answer_prompts, run_send_invoice):
    """
    TEST: Sending an invoice with mail_to_self_only enabled

    EXPECTED: No mail is addressed to anyone but the sender
    """

    answer_prompts("1", "", "", "")
    with pytest.raises(SystemExit):
        run_send_invoice([("DEBUG", "mail_to_self_only", "True")])

    assert len(fake_smtp.sent) == 2
    for msg in fake_smtp.sent:
        assert msg["To"] == msg["Bcc"] == "user@domain.com"
        assert msg["Cc"] is None


def test_nothing_is_sent_when_pdf_is_missing(
    fake_smtp, answer_prompts, run_send_invoice
):
    """
    TEST: Sending an invoice whose PDF does not exist

    EXPECTED: The script exits before the Excel mail is sent
    """

    answer_prompts("1", "")
    with pytest.raises(SystemExit):
        run_send_invoice(with_pdf=False)

    assert fake_smtp.sent == []


def test_failed_excel_mail_stops_the_script(
    fake_smtp, answer_prompts, run_send_invoice, capsys
):
    """
    TEST: Sending an invoice when the server rejects the Excel mail

    EXPECTED: The failure is reported and the PDF mail is not attempted
    """

    fake_smtp.error = smtplib.SMTPServerDisconnected("connection lost")
    answer_prompts("1", "", "")
    with pytest.raises(SystemExit) as exit_info:
        run_send_invoice()

    output = capsys.readouterr().out
    assert "Could not send Excel invoice email" in output
    assert "RESULT" not in output
    assert exit_info.value.code == 1


def test_failed_pdf_mail_is_reported(
    fake_smtp, answer_prompts, run_send_invoice, capsys
):
    """
    TEST: Sending an invoice when the server rejects the PDF mail

    EXPECTED: The result tells which mail failed, and the script exits with an error
    """

    fake_smtp.error = smtplib.SMTPServerDisconnected("connection lost")
    answer_prompts("1", "s", "", "")
    with pytest.raises(SystemExit) as exit_info:
        run_send_invoice()

    result = capsys.readouterr().out.split("RESULT")[1]
    assert "Excel invoice    Skipped\nPDF invoice      Failed\n" in result
    assert exit_info.value.code == 1
