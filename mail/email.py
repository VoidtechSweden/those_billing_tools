from email.utils import formatdate
from email.message import EmailMessage
import mimetypes
import os
import smtplib
import ssl
from config.config import Configuration
from utils import input_tools, output_tools


class server_settings:
    SMTP_SERVER = Configuration.instance().mailing.smtp.server
    SMTP_PORT = Configuration.instance().mailing.smtp.port
    SMTP_USER = Configuration.instance().identification.email
    SMTP_PASSWORD = ""


class Email:
    """
    Class to create and send an email with optional attachment
    """

    def __init__(
        self,
        recipient: str,
        subject_text: str,
        body_text: str,
        cc_recipient: str | None = None,
        attachment_path: str | None = None,
    ) -> None:
        self.recipient: str = recipient
        self.subject_text: str = subject_text
        self.body_text: str = body_text
        self.cc_recipient: str | None = cc_recipient
        self.attachment_path: str | None = attachment_path
        self.skipped: bool = False

    def add_attachment(self, attachment_path: str) -> None:
        self.attachment_path = attachment_path

    def send(self) -> bool:
        """
        Send an email with an optional attachment
        return True if sent OK or skipped by the user, False if failed
        """
        sent = False

        sender = Configuration.instance().identification.email
        recipients: list[tuple[str, object]] = [("To", self.recipient)]
        if Configuration.instance().debug.mail_to_self_only:
            recipients = [("To", f"{sender} [TEST MODE: only to you]")]
        elif self.cc_recipient:
            recipients.append(("Cc", self.cc_recipient))
        output_tools.rows(
            [
                ("From", sender),
                *recipients,
                ("Subject", self.subject_text),
                (
                    "Attachment",
                    (
                        os.path.normpath(self.attachment_path)
                        if self.attachment_path
                        else "None"
                    ),
                ),
            ]
        )
        print(f"\n{self.body_text}\n")
        if input("Press Enter to send, s to skip, Ctrl+C to cancel: "):
            print("Skipped, email not sent")
            self.skipped = True
            return True

        # Create the container email message.
        msg = EmailMessage()
        msg["Date"] = formatdate(localtime=True)
        msg["Subject"] = self.subject_text
        msg["From"] = Configuration.instance().identification.email
        if Configuration.instance().debug.mail_to_self_only:
            msg["To"] = Configuration.instance().identification.email
        else:
            msg["To"] = self.recipient
            if self.cc_recipient:
                msg["Cc"] = self.cc_recipient

        msg.set_content(self.body_text)
        msg["Bcc"] = Configuration.instance().identification.email  # Bcc to self

        if self.attachment_path is not None:
            # Deduct mime type of the file
            mime_type, _ = mimetypes.guess_type(self.attachment_path)
            if mime_type is None:
                if self.attachment_path.endswith(".xlsx"):
                    mime_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                elif self.attachment_path.endswith(".pdf"):
                    mime_type = "application/pdf"

            assert mime_type is not None, "Could not deduce mime type of attachment"
            mimetype_split = mime_type.split("/")

            with open(self.attachment_path, "rb") as fp:
                msg.add_attachment(
                    fp.read(),
                    maintype=mimetype_split[0],
                    subtype=mimetype_split[1],
                    filename=os.path.basename(self.attachment_path),
                )

        if not server_settings.SMTP_PASSWORD:
            server_settings.SMTP_PASSWORD = input_tools.input_password("SMTP password")

        # Send the email via the specified SMTP server using STARTTLS.
        try:
            print(
                f"Sending via {server_settings.SMTP_SERVER}:{server_settings.SMTP_PORT} ..."
            )

            with smtplib.SMTP(
                host=server_settings.SMTP_SERVER,
                port=server_settings.SMTP_PORT,
                timeout=20,
            ) as smtp_connection:
                smtp_connection.ehlo()
                smtp_connection.starttls(context=ssl.create_default_context())
                smtp_connection.login(
                    server_settings.SMTP_USER, server_settings.SMTP_PASSWORD
                )
                response = smtp_connection.send_message(msg)
                if response:  # send_message returns a dictionary of failed recipients
                    print(f"Not delivered to all recipients: {response}")
                else:
                    print("[OK] Email sent")
                    sent = True
        except Exception as e:
            print(f"Sending failed: {e}")

        return sent
