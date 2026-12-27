# THoSE Billing Tools
Billing tools for THoSE consultants

## Features

- Generate Excel and PDF invoices for THoSE consultants based on invoice templates
- Send the Excel invoices to THoSE
- Send PDF invoices to your billing system
- Supports Windows and Linux

## Not yet supported features

* macOS support
* TLS settings for mail (Now forced STARTTLS)
* "Utlägg" field to enter price per expenditure. Items without a price in the template are not offered when creating an invoice

## Usage

### Requirements

1. Windows or Linux
2. Python 3.12 or later
3. openpyxl for excel file manipulation, and pillow to keep images such as logos from the template (install with `pip install openpyxl pillow`, or [run the scripts within pipenv](#running-with-pipenv))
4. For PDF conversion: LibreOffice installed
5. For E-Mailing: Access to an SMTP server (THoSE outlook will not work)

### Configuration

1. Copy `template.config` to `my.config`.
2. Open `my.config` and fill in your company details, billing information, invoice patterns, template paths, any required SMTP server settings, etc.

For detailed description about each field in the config file, see [Configuration](./docs/Configuration.md).

### Invoice template

The template is an `.xlsx` file. The tool writes to fixed cells in the sheet that is active when the template is saved, so the template must use this layout:

| Cell | Content |
|------|---------|
| `G18` | Invoice number |
| `G19` | Billing period |
| `G20` | Invoice date |
| `C28` | Normal hours |

The 19 rows below the normal hours (29-47) can contain optional billing items, with the description in column `B`, the amount in `C`, the unit in `D` and the price in `E`. Rows without a description, unit or price are not offered.

### Running with pipenv

Run the scripts from the root folder of this repository, since `my.config` and `template.config` are read from the current directory.

```sh
pipenv sync
pipenv run python create_invoice.py
pipenv run python send_invoice.py
```

### Creating an Invoice

1. Run `create_invoice.py` (Either by running from explorer, or from terminal)
2. Enter the prompted information, such as date, hours worked, invoice number etc.
3. The tool will generate the invoice as XLSX, and also as PDF if `create_pdf` is `True`. It is saved in the same directory as the last found invoice, or in `invoices_path` if no previous invoices are found.

### Sending an Invoice

1. Make sure you have configured SMTP correctly in the config 
2. Run `send_invoice.py` (Either by running from explorer, or from terminal)
3. Select the invoice number you want to send.
4. The script will email the invoice to THoSE and optionally to your billing system, depending on your configuration. Each mail can be skipped, for example if only the PDF mail failed the last time.
5. Enter the password for the SMTP server when prompted, after confirming the first mail. It is not saved.

> **Note**: Your own email will always get a bcc of the sent emails

### Tips

- Make sure your configuration file is up to date with the template config file before generating invoices.
- If many invoice template files are in the template directory, a choice will be offered of what template file to use

## Contribute
Pull requests are welcome. For major changes, please open an issue first to discuss what you would like to change.

### Setup for development

1. Ensure `pip` is installed. 
2. Install `pipenv` using `pip install pipenv`.
3. Copy the pre-commit hook `scripts/pre-commit` to `.git/hooks/pre-commit`

> **Note for Windows developers:**  
You may need to run pip commands using `python -m pip install pipenv` instead of just `pip install pipenv`.

## License

[MIT License](./LICENSE)
