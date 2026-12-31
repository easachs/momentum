"""Building blocks shared by every app's forms.

Forms decide *what* can be edited and how it is validated. How a field *looks* is decided in one
place: `momentum/templates/components/form_fields.html`.
"""

from django import forms


class DateInput(forms.DateInput):
    """A date field that uses the browser's native date picker."""

    input_type = "date"

    def __init__(self, attrs=None):
        # The browser only accepts ISO dates as a starting value, whatever the page's locale.
        super().__init__(attrs, format="%Y-%m-%d")


class OwnedModelForm(forms.ModelForm):
    """Base form for records that belong to a user.

    By default a ModelForm only validates the fields it displays, so a rule like "one habit per name
    *per user*" is skipped, and the duplicate surfaces as a database error and a 500 page. The Owned
    views in `core/views.py` give the form a record that already has its owner. Here we include that
    owner in validation, so the user gets a proper message instead.
    """

    def _get_validation_exclusions(self):
        exclude = super()._get_validation_exclusions()
        if self.instance.user_id:
            exclude.discard("user")
        return exclude
