from django import forms

INPUT = "input"
SELECT = "input pr-8"
CHECK = "checkbox"


class StyledFormMixin:
    """Gắn class Tailwind cho mọi widget để form Django khớp với design."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            w = field.widget
            if isinstance(w, (forms.CheckboxInput, forms.CheckboxSelectMultiple, forms.RadioSelect)):
                css = CHECK
            elif isinstance(w, forms.Select):
                css = SELECT
            elif isinstance(w, forms.Textarea):
                css = INPUT + " h-auto py-2.5"
            elif isinstance(w, forms.ClearableFileInput):
                css = "file-input"
            else:
                css = INPUT
            w.attrs["class"] = (w.attrs.get("class", "") + " " + css).strip()
            if field.required and not isinstance(w, forms.CheckboxInput):
                w.attrs.setdefault("required", True)

    def full_clean(self):
        super().full_clean()
        for name in self.errors:
            if name in self.fields:
                self.fields[name].widget.attrs["aria-invalid"] = "true"


class StyledForm(StyledFormMixin, forms.Form):
    pass


class StyledModelForm(StyledFormMixin, forms.ModelForm):
    pass
