import smtplib
import ssl

import pytest
from tests.conftest import temporary_config
from utils import input_tools


class FakeSMTP:
    """Records sent mails instead of connecting to a server"""

    sent: list[str] = []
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
        FakeSMTP.sent.extend(part.get_filename() for part in msg.iter_attachments())
        return {}


@pytest.fixture
def fake_smtp(monkeypatch):
    FakeSMTP.sent = []
    FakeSMTP.tls_context = None
    monkeypatch.setattr(smtplib, "SMTP", FakeSMTP)
    monkeypatch.setattr(input_tools, "input_password", lambda prompt: "password")
    return FakeSMTP


def test_server_certificate_is_verified(fake_smtp, monkeypatch):
    """
    TEST: Sending an email

    EXPECTED: The TLS connection verifies the certificate and hostname of the server
    """

    monkeypatch.setattr("builtins.input", lambda prompt="": "")

    with temporary_config():
        from mail.email import Email  # Reads the configuration on import

        assert Email("to@domain.com", "subject", "body").send()

    assert fake_smtp.tls_context is not None
    assert fake_smtp.tls_context.verify_mode == ssl.CERT_REQUIRED
    assert fake_smtp.tls_context.check_hostname


def test_skip_already_sent_mail(fake_smtp, monkeypatch, tmp_path):
    """
    TEST: Skipping the Excel mail, as when only the PDF mail failed the last time

    EXPECTED: Only the PDF is sent
    """

    (tmp_path / "MyCompany Faktura 1.xlsx").touch()
    (tmp_path / "MyCompany Faktura 1.pdf").touch()

    # Invoice number, Excel mail, PDF mail, exit
    answers = iter(["1", "s", "", ""])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(answers))

    with temporary_config([("billing", "invoices_path", str(tmp_path))]):
        import send_invoice  # Reads the configuration on import

        with pytest.raises(SystemExit):
            send_invoice.main()

    assert fake_smtp.sent == ["MyCompany Faktura 1.pdf"]
