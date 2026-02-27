from django import forms
from django.contrib.auth.forms import AuthenticationForm

from .models import Article, Review, System


class ReviewForm(forms.ModelForm):
    systems = forms.ModelMultipleChoiceField(
        queryset=System.objects.all(),
        required=False,
        widget=forms.CheckboxSelectMultiple,
    )
    new_system_name = forms.CharField(required=False)

    class Meta:
        model = Review
        fields = [
            "reviewer_name",
            "is_related_to_plant",
            "status",
            "action_note",
        ]

    def __init__(self, *args, article: Article, **kwargs):
        super().__init__(*args, **kwargs)
        self.article = article
        if not System.objects.exists():
            defaults = ["SCADA", "DCS", "PLC", "ERP", "Email", "Web Server"]
            for name in defaults:
                System.objects.get_or_create(name=name)
        self.fields["systems"].queryset = System.objects.all().order_by("name")
        self.fields["systems"].initial = article.systems.values_list("pk", flat=True)
        self.fields["reviewer_name"].widget.attrs.update({"class": "form-control"})
        self.fields["is_related_to_plant"].widget.attrs.update({"class": "form-check-input"})
        self.fields["status"].widget = forms.RadioSelect(choices=self.fields["status"].choices)
        self.fields["action_note"].widget.attrs.update({"class": "form-control", "rows": 4})
        self.fields["new_system_name"].widget.attrs.update(
            {"class": "form-control", "placeholder": "เพิ่มหมวดหมู่ระบบใหม่"}
        )

    def save(self, commit: bool = True) -> Review:
        review = super().save(commit=False)
        review.article = self.article
        if commit:
            review.save()
            systems = self.cleaned_data.get("systems")
            if systems is not None:
                self.article.systems.set(systems)
            new_system_name = (self.cleaned_data.get("new_system_name") or "").strip()
            if new_system_name:
                existing = System.objects.filter(name__iexact=new_system_name).first()
                if existing is None:
                    existing = System.objects.create(name=new_system_name)
                self.article.systems.add(existing)
        return review


class ADLoginForm(AuthenticationForm):
    username = forms.CharField(
        max_length=150,
        widget=forms.TextInput(
            attrs={"class": "form-control", "placeholder": "Username (AD หรือ Local)"}
        ),
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={"class": "form-control", "placeholder": "Password"})
    )
