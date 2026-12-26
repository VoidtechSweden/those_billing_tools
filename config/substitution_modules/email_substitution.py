import re
from config.config import Configuration
from config.substitution_modules.substitution_module import (
    SubstitutionModule,
    register_substitution_module,
)


@register_substitution_module
class EmailSubstitution(SubstitutionModule):

    def match(self) -> str:
        return re.escape(Configuration.instance().identification.email)

    @classmethod
    def name(cls) -> str:
        return "email"

    def to_string(self) -> str:
        return Configuration.instance().identification.email
