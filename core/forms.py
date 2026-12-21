import os

from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import DocumentVault, Opportunity, Profile


class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=False)

    class Meta:
        model = User
        fields = ["username", "email", "password1", "password2"]


class ProfileForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ["full_name", "degree", "semester", "cgpa", "skills", "country", "interests"]


ALLOWED_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png", ".doc", ".docx"}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB


class DocumentForm(forms.ModelForm):
    class Meta:
        model = DocumentVault
        fields = ["name", "doc_type", "sensitivity", "file", "consent_rule"]
        widgets = {"consent_rule": forms.Textarea(attrs={"rows": 3})}

    def clean_file(self):
        uploaded = self.cleaned_data["file"]
        ext = os.path.splitext(uploaded.name)[1].lower()
        if ext not in ALLOWED_EXTENSIONS:
            raise forms.ValidationError(
                "Only PDF, JPG, PNG, DOC or DOCX files are allowed. "
                f"You selected a {ext or 'unknown'} file.")
        if uploaded.size > MAX_FILE_SIZE:
            raise forms.ValidationError(
                "This file is larger than 10 MB. Please upload a smaller, "
                "clear scan (most portals also reject very large files).")
        return uploaded


class OpportunityLeadForm(forms.ModelForm):
    """Add a candidate opportunity lead for the verification queue.

    It is saved as pending verification and stays hidden from the main
    list, chat and notifications until verified against the official page.
    """
    class Meta:
        model = Opportunity
        fields = ["kind", "title", "organisation", "country", "deadline",
                  "funding_type", "funding_detail", "eligibility",
                  "official_link", "source_type", "source"]
        widgets = {
            "deadline": forms.DateInput(attrs={"type": "date"}),
            "funding_detail": forms.Textarea(attrs={"rows": 3}),
            "eligibility": forms.Textarea(attrs={"rows": 3}),
        }

    def clean_official_link(self):
        link = self.cleaned_data["official_link"].strip()
        if not link.lower().startswith("https://"):
            raise forms.ValidationError(
                "The official link must start with https:// - "
                "please paste the official page link.")
        return link
