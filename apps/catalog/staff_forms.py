import json

from django import forms

from apps.core.forms import StyledModelForm
from apps.core.utils import slugify_vi
from apps.news.content import clean_html

from .models import Brand, Category, Product


class ProductForm(StyledModelForm):
    labels = forms.MultipleChoiceField(label="Nhãn", choices=Product.Label.choices, required=False, widget=forms.CheckboxSelectMultiple)

    class Meta:
        model = Product
        fields = ["name", "category", "brand", "code", "subtitle", "description", "perks", "warranty", "labels",
                  "is_active", "is_featured", "allow_preorder", "slug", "meta_title", "meta_description"]
        widgets = {"perks": forms.Textarea(attrs={"rows": 3}), "description": forms.Textarea}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["slug"].required = False
        self.fields["category"].queryset = Category.objects.order_by("order", "name")
        self.fields["brand"].queryset = Brand.objects.order_by("name")
        self.fields["category"].empty_label = "Chọn danh mục"
        self.fields["brand"].empty_label = "Chọn hãng"

    def clean_description(self):
        return clean_html(self.cleaned_data.get("description", ""))

    def clean_slug(self):
        slug = slugify_vi(self.cleaned_data.get("slug") or self.cleaned_data.get("name") or "")[:220]
        if not slug:
            return slug
        clash = Product.objects.filter(slug=slug).exclude(pk=self.instance.pk)
        if clash.exists():
            raise forms.ValidationError("Đường dẫn đã được dùng cho sản phẩm khác.")
        return slug


class CategoryForm(StyledModelForm):
    spec_template = forms.CharField(required=False, widget=forms.HiddenInput)
    tag_names = forms.CharField(label="Nhu cầu", required=False, help_text="Cách nhau bằng dấu phẩy. Ví dụ: Gaming, Mỏng nhẹ, Học tập")

    class Meta:
        model = Category
        fields = ["name", "slug", "description", "option_label", "illustration", "image", "show_in_menu", "is_active"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["slug"].required = False
        if self.instance.pk:
            self.fields["tag_names"].initial = ", ".join(self.instance.tags.values_list("name", flat=True))

    def clean_slug(self):
        slug = slugify_vi(self.cleaned_data.get("slug") or self.cleaned_data.get("name") or "")[:140]
        if Category.objects.filter(slug=slug).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("Đường dẫn đã được dùng cho danh mục khác.")
        return slug

    def clean_spec_template(self):
        raw = self.cleaned_data.get("spec_template") or "[]"
        try:
            data = json.loads(raw)
        except ValueError:
            raise forms.ValidationError("Mẫu thông số không hợp lệ.")
        groups = []
        for g in data if isinstance(data, list) else []:
            name = str(g.get("group", "")).strip()[:120]
            fields = [{"name": str(f.get("name", "")).strip()[:120], "filter": bool(f.get("filter"))}
                      for f in g.get("fields", []) if str(f.get("name", "")).strip()]
            if name:
                groups.append({"group": name, "fields": fields})
        return groups

    def save(self, commit=True):
        obj = super().save(commit=False)
        obj.spec_template = self.cleaned_data["spec_template"]
        if commit:
            obj.save()
            names = [n.strip() for n in self.cleaned_data.get("tag_names", "").split(",") if n.strip()]
            obj.tags.exclude(name__in=names).delete()
            for i, n in enumerate(names):
                tag, _ = obj.tags.get_or_create(name=n)
                if tag.order != i:
                    tag.order = i
                    tag.save(update_fields=["order"])
        return obj


class BrandForm(StyledModelForm):
    class Meta:
        model = Brand
        fields = ["name", "slug", "description", "origin", "logo", "categories", "is_active", "show_on_home"]
        widgets = {"categories": forms.CheckboxSelectMultiple}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["slug"].required = False
        self.fields["categories"].required = False

    def clean_slug(self):
        slug = slugify_vi(self.cleaned_data.get("slug") or self.cleaned_data.get("name") or "")[:140]
        if Brand.objects.filter(slug=slug).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("Đường dẫn đã được dùng cho hãng khác.")
        return slug
