from datetime import date
from config.substitution_modules.substitution_module import (
    SubstitutionModule,
    register_substitution_module,
)


@register_substitution_module
class YearSubstitution(SubstitutionModule):

    def match(self) -> str:
        return r"\d{4}"  # Four numbers only

    @classmethod
    def name(cls) -> str:
        return "year"

    def to_string(self) -> str:
        return date.today().year.__str__()
