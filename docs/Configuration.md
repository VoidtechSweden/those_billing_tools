# Configuration Fields Description

This document describes all configuration fields used in the application.

## `[identification]`
- **name**: Your personal or sender's name.
- **company**: The company name associated with the billing.
- **email**: Email address used for identification and sending invoices.
> **Note:** Email will also be used as Username for SMTP authentication, to ensure that email spoofing is not accidentally performed.

## `[billing]`
- **invoices_path**: Directory path where invoice files are stored. All subdirectories are recursively searched.
- **invoice_pattern**: Pattern for invoice filenames to find, and to use when creating an invoice. Supports placeholders, see [Invoice pattern placeholders](#invoice-pattern-placeholders) section below.
- **template_path**: Directory path for invoice templates. No recursive search is used here.
- **template_prefix**: Prefix used to identify invoice template files.
- **create_pdf**: Boolean (`True`/`False`) to enable PDF creation for invoices.
- **pdf_converter**: Path to the PDF conversion executable (`soffice` from LibreOffice), for example `C:\\Program Files\\LibreOffice\\program\\soffice.exe` on Windows or `/usr/bin/soffice` on Linux. Only `soffice` is enough if it is in the `PATH`.

## `[mailing]`
- **invoice_recipient**: Primary email address to send Excel invoices to.
- **invoice_cc**: Email address to receive a copy (CC) of the Excel invoice. Can be empty.
- **invoice_subject**: Subject line for the email when sending Excel invoices.
- **invoice_body**: Body text for the email when sending Excel invoices. Supports multiline text if the newlines are indented. See template.config
- **send_pdf**: Boolean (`True`/`False`) to enable sending PDF invoices in addition to Excel invoices. The PDF file must exist, otherwise no email is sent at all.
- **pdf_recipient**: Email address to send the PDF version of the invoice to.
- **pdf_subject**: Subject line for the email when sending PDF invoices.
- **pdf_body**: Body text for the email when sending PDF invoices. Supports multiline text if the newlines are indented, like `invoice_body`.
> **Note:** Your own email address (from the `[identification]` section) will always be added as a BCC recipient when invoices are sent.

## `[mailing.smtp]`
- **port**: SMTP server port for sending emails.
- **server**: SMTP server address.
> **Note:** The SMTP password is not configured here. It is prompted for when sending, and is not saved.

## `[DEBUG]`
- **mail_to_self_only**: Boolean (`True`/`False`) to restrict email sending to the sender only, useful for testing.

## Placeholders

Placeholders are special tokens used in configuration fields to dynamically insert values in the configuration.

| Static placeholders| Substitutes for value| 
|----------------|----------------------------------------------------|
| `{company}`    | Company name from `[identification]` section       |
| `{email}`      | Email address from `[identification]` section      |
| `{name}`       | Name from `[identification]` section               |

| Dynamic placeholders| Substitutes for value| 
|----------------|----------------------------------------------------|
| `{currentdir}` | The current working directory path                 |
| `{date}`       | Current date in `YYYY-MM-DD` format  (e.g., `2025-11-23`)|
| `{year}`       | Current year (e.g., `2025`)                        |
| `{month}`      | Current month in human-readable format (e.g., "November"). Swedish by default, see [Placeholder parameters](#placeholder-parameters) |

### Placeholder parameters
Some placeholders can accept parameters by adding a colon (`:`) and the parameter after the placeholder name. 

- `{month}`
    - **swe**: The month name in Swedish (default). `{month:swe}` → "Mars" 
    - **eng**: The month name in English. `{month:eng}` → "March" 


### Invoice pattern placeholders

Placeholders used in `invoice_pattern` are used to generically match file name patterns with a created regexp. For example, you can use placeholders to represent any year, date, number, or other variable parts of a file name. Think of it like a simplified regexp. This allows flexible matching, for example by specifying the pattern like `{year} {company}-invoice_{number}`.
This pattern will match any filename like these:
- `2025 MyCompany-invoice_23.xlsx`
- `2024 MyCompany-invoice_11.xlsx`
- `2023 MyCompany-invoice_1.xlsx`

| Static placeholder| Matches statically against                |
|----------------|-----------------------------------------------------|
| `{company}`    | Company name from `[identification]` section |
| `{email}`      | Email address from `[identification]` section |
| `{name}`       | Name from `[identification]` section |

| Dynamic Placeholder| Matches dynamically against                |
|----------------|-----------------------------------------------------|
| `{number}`     | Any number of any length. Can only be used in `invoice_pattern` |
| `{date}`       | Any date in `YYYY-MM-DD` format (e.g., `2025-11-23`) |
| `{year}`       | Any four number year (e.g., `2025`)|
| `{month}`      | Any month in human-readable format (e.g., "November") |

When the invoice is saved, `invoice_pattern` will be used to generate a new filename using the substitutions listed in [Placeholders](#placeholders), using the new invoice number for `{number}`.

> **Note:** `{currentdir}` can not be used in `invoice_pattern`.

### Custom Static Placeholders

You can define your own custom static placeholders by adding a `[placeholders]` section to your configuration file. Each entry in this section should specify a placeholder name and its corresponding value. Custom placeholders can then be used in any field that supports placeholders, just like the built-in ones. Always use lowercase names, since `{MyProject}` will not be found.

**Example:**
```ini
[placeholders]
project=MyProject
client_code=12345
```

In your configuration fields, you can then use `{project}` or `{client_code}` to insert these values.


