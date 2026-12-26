import os
import re

import pytest
from config.config import Configuration
from datetime import date

from tests.conftest import temporary_config
from utils import language_tools


def test_template_configuration():
    """
    TEST: Loading the template configuration from file

    EXPECTED: Loaded successfully. A Configuration value matches in the template
    """

    with temporary_config():
        assert Configuration.instance().identification.company == "MyCompany"


def test_invalid_configuration():
    """
    TEST: Loading a configuration file that is missing a field from the template

    EXPECTED: AssertionError is raised
    """

    with pytest.raises(AssertionError):
        with temporary_config(invalid=True):
            pass


def test_name_company_substitution():
    """
    TEST: Loading a configuration file with the {name} and {company} substitution patterns

    EXPECTED: The substitutions are correctly applied
    """

    name = "Alexander"
    company = "testcompany"
    expected_mail = f"{name}@{company}.se"

    config_fields = [
        ("identification", "name", name),
        ("identification", "company", company),
        ("identification", "email", "{name}@{company}.se"),
    ]

    with temporary_config(updated_fields=config_fields):
        assert Configuration.instance().identification.name == name
        assert Configuration.instance().identification.company == company
        assert Configuration.instance().identification.email == expected_mail


def test_currentdir_substitution():
    """
    TEST: Loading a configuration file with the {currentdir} substitution pattern

    EXPECTED: The substitutions are correctly applied
    """

    config_fields = [
        ("billing", "invoices_path", "{currentdir}/../testfolder/"),
    ]

    with temporary_config(updated_fields=config_fields):
        assert Configuration.instance().billing.invoices_path.startswith(os.getcwd())
        assert Configuration.instance().billing.invoices_path.endswith("../testfolder/")


def test_custom_placeholder():
    """
    TEST: Loading a configuration file with a custom placeholder substitution

    EXPECTED: The custom placeholder is correctly applied
    """

    placeholdervalue = "placeholdervalue"
    config_fields = [
        ("placeholders", "placeholder1", placeholdervalue),
        ("identification", "name", "{placeholder1}"),
    ]

    with temporary_config(updated_fields=config_fields):
        assert Configuration.instance().identification.name == placeholdervalue


def test_custom_placeholder_recursive():
    """
    TEST: Loading a configuration file with a custom placeholder substitution that references another custom placeholder

    EXPECTED: The custom placeholders are correctly applied recursively
    """

    placeholdervalue = "placeholdervalue"

    # One level of recursion
    config_fields = [
        ("identification", "name", "{placeholder1}"),
        ("placeholders", "placeholder1", "{placeholder2}"),
        ("placeholders", "placeholder2", placeholdervalue),
    ]

    with temporary_config(updated_fields=config_fields):
        assert Configuration.instance().identification.name == placeholdervalue

    # Several levels of recursion
    config_fields = [
        ("placeholders", "placeholder1", "{name}"),
        ("placeholders", "placeholder2", placeholdervalue),
        ("identification", "name", "{placeholder2}"),
        ("identification", "company", "{placeholder1}"),
    ]

    with temporary_config(updated_fields=config_fields):
        assert Configuration.instance().identification.company == placeholdervalue


def test_swedish_characters_in_configuration():
    """
    TEST: Loading a configuration file with Swedish characters

    EXPECTED: The Swedish characters are correctly loaded
    """

    company = "Företag med åäö"
    email = "kontakt@företag.se"

    config_fields = [
        ("identification", "company", company),
        ("identification", "email", email),
    ]

    with temporary_config(updated_fields=config_fields):
        assert Configuration.instance().identification.company == company
        assert Configuration.instance().identification.email == email


class TestInvoicePattern:

    @pytest.mark.parametrize(
        "language",
        [
            language_tools.Language.SWE,
            language_tools.Language.ENG,
        ],
    )
    @pytest.mark.parametrize(
        "divider",
        [
            " ",
            "-",
            ".",
            "_",
            "",
        ],
    )
    def test_substitution(self, divider, language):
        """
        TEST: Loading a configuration file with the invoice pattern substitution
              parametrized with different dividers and languages

        EXPECTED: The invoice pattern is correctly parsed and usable to generate invoice names
        """

        invoice_number = 123
        company = "testcompany"
        expected_month = language_tools.month_to_string(date.today().month, language)
        expected_date = date.today().strftime("%Y-%m-%d")
        expected_invoice_name = f"{company}{divider}{expected_date}{divider}{expected_month}{divider}FAKTURA{divider}{invoice_number}"

        config_pattern = f"{{company}}{divider}{{date}}{divider}{{month:{language.value}}}{divider}FAKTURA{divider}{{number}}"
        config_fields = [
            ("billing", "invoice_pattern", config_pattern),
            ("identification", "company", company),
        ]

        with temporary_config(updated_fields=config_fields):
            invoice_pattern = Configuration.instance().billing.invoice_pattern
            invoice_pattern.set_number(invoice_number)

            # Check that the pattern contains the number substitution
            assert invoice_pattern.contains_number()

            # Verify that the pattern works correctly and generates the expected invoice name
            assert invoice_pattern.to_string() == expected_invoice_name
            assert invoice_pattern.to_string_with_number(
                99
            ) == expected_invoice_name.replace(str(invoice_number), "99")

            # Verify that the regexp works correctly and can be matched to the expected invoice name
            regexp = invoice_pattern.get_regexp()
            print(f"Generated regexp: {regexp}")
            match = re.match(regexp, expected_invoice_name)
            assert match is not None
            assert match.group(0) == expected_invoice_name

            # Verify that the regexp is case insensitive
            match_upper = re.match(regexp, expected_invoice_name.upper())
            assert match_upper is not None
            assert match_upper.group(0) == expected_invoice_name.upper()

            # Use the pattern to find the number value from the expected invoice name
            found_number = invoice_pattern.find_substitution_value(
                "number", expected_invoice_name
            )
            assert found_number == str(invoice_number)


def test_number_outside_invoice_pattern():
    """
    TEST: Loading a configuration file with {number} in another field than invoice_pattern

    EXPECTED: AssertionError is raised, instead of the number silently becoming 0
    """

    with pytest.raises(AssertionError, match="invoice_subject"):
        with temporary_config([("mailing", "invoice_subject", "Faktura {number}")]):
            pass


def test_email_substitution_and_percent_sign():
    """
    TEST: Loading a configuration file with the {email} substitution pattern and a percent sign

    EXPECTED: The email is substituted and the percent sign is kept
    """

    with temporary_config([("mailing", "pdf_body", "100% {email}")]):
        assert Configuration.instance().mailing.pdf_body == "100% user@domain.com"


def test_self_referring_placeholder():
    """
    TEST: Loading a configuration file with a placeholder that refers to itself

    EXPECTED: AssertionError is raised, instead of loading forever
    """

    with pytest.raises(AssertionError, match="refer to themselves"):
        with temporary_config([("identification", "name", "{name}")]):
            pass
