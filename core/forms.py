from django import forms
from django.contrib.auth.forms import BaseUserCreationForm
from django.core.exceptions import ValidationError

from .models import User

from django.contrib.auth.forms import AuthenticationForm
from django.conf import settings
from django.core.validators import FileExtensionValidator

from pathlib import Path

class CitizenRegistrationForm(BaseUserCreationForm):

    first_name = forms.CharField(
        label="First name",
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "autocomplete": "given-name",
        }),
    )

    last_name = forms.CharField(
        label="Last name",
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "autocomplete": "family-name",
        }),
    )

    email = forms.EmailField(
        label="Email address",
        required=True,
        widget=forms.EmailInput(attrs={
            "class": "form-control",
            "autocomplete": "email",
            "placeholder": "you@example.com",
        }),
    )

    phone = forms.CharField(
        label="Phone number",
        max_length=20,
        required=False,
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "autocomplete": "tel",
        }),
    )

    cin = forms.CharField(
        label="CIN",
        max_length=30,
        required=False,
        widget=forms.TextInput(attrs={
            "class": "form-control",
        }),
    )

    class Meta(BaseUserCreationForm.Meta):
        model = User

        fields = (
            "first_name",
            "last_name",
            "email",
            "phone",
            "cin",
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for field_name in ("password1", "password2"):
            self.fields[field_name].widget.attrs.update({
                "class": "form-control",
                "autocomplete": "new-password",
            })

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()

        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError(
                "An account with this email address already exists."
            )

        return email



class EmailLoginForm(AuthenticationForm):

    username = forms.EmailField(
        label="Email address",
        max_length=254,
        widget=forms.EmailInput(attrs={
            "class": "form-control",
            "placeholder": "you@example.com",
            "autocomplete": "email",
        }),
    )

    password = forms.CharField(
        label="Password",
        strip=False,
        widget=forms.PasswordInput(attrs={
            "class": "form-control",
            "placeholder": "Your password",
            "autocomplete": "current-password",
        }),
    )

    def __init__(self, *args, lang="en", **kwargs):
        super().__init__(*args, **kwargs)
        if lang == "ar":
            self.fields["username"].widget.attrs["placeholder"] = "name@example.com"
            self.fields["password"].widget.attrs["placeholder"] = "كلمة العبور"
        elif lang == "fr":
            self.fields["username"].widget.attrs["placeholder"] = "vous@exemple.com"
            self.fields["password"].widget.attrs["placeholder"] = "Votre mot de passe"

    def clean_username(self):
        return self.cleaned_data["username"].strip().lower()


class DocumentUploadForm(forms.Form):
    required_document_id = forms.IntegerField(widget=forms.HiddenInput())
    file = forms.FileField(
        validators=[FileExtensionValidator(
            allowed_extensions=["pdf", "jpg", "jpeg", "png"]
        )],
        widget=forms.ClearableFileInput(attrs={
            "accept": ".pdf,.jpg,.jpeg,.png",
            "class": "form-control",
        }),
    )

    def clean_file(self):
        uploaded = self.cleaned_data["file"]
        limit = getattr(settings, "MAX_UPLOAD_SIZE_BYTES", 10 * 1024 * 1024)

        if uploaded.size <= 0:
            raise ValidationError("The uploaded file is empty.")

        if uploaded.size > limit:
            raise ValidationError(
                f"The file exceeds the {limit // (1024 * 1024)} MB upload limit."
            )

        extension = Path(uploaded.name).suffix.lower()
        allowed_extensions = {".pdf", ".jpg", ".jpeg", ".png"}
        if extension not in allowed_extensions:
            raise ValidationError(
                "Only PDF, JPG, JPEG, and PNG files are allowed."
            )

        uploaded.seek(0)
        header = uploaded.read(16)
        uploaded.seek(0)

        signatures = {
            "pdf": header.startswith(b"%PDF-"),
            "jpeg": header.startswith(b"\xff\xd8\xff"),
            "png": header.startswith(b"\x89PNG\r\n\x1a\n"),
        }
        if extension == ".pdf":
            valid_signature = signatures["pdf"]
        elif extension in {".jpg", ".jpeg"}:
            valid_signature = signatures["jpeg"]
        else:
            valid_signature = signatures["png"]

        if not valid_signature:
            raise ValidationError(
                "The file contents do not match a valid "
                f"{extension.lstrip('.').upper()} document."
            )

        return uploaded


class CINDocumentUploadForm(forms.Form):
    front_file = forms.FileField(
        label="Upload CIN front side",
        validators=[FileExtensionValidator(
            allowed_extensions=["jpg", "jpeg", "png"]
        )],
        widget=forms.ClearableFileInput(attrs={
            "accept": ".jpg,.jpeg,.png",
            "class": "form-control",
        }),
    )
    back_file = forms.FileField(
        label="Upload CIN back side",
        validators=[FileExtensionValidator(
            allowed_extensions=["jpg", "jpeg", "png"]
        )],
        widget=forms.ClearableFileInput(attrs={
            "accept": ".jpg,.jpeg,.png",
            "class": "form-control",
        }),
    )

    def _clean_cin_image(self, field_name):
        uploaded = self.cleaned_data[field_name]
        limit = getattr(settings, "MAX_UPLOAD_SIZE_BYTES", 10 * 1024 * 1024)
        if uploaded.size <= 0:
            raise ValidationError("The uploaded image is empty.")
        if uploaded.size > limit:
            raise ValidationError(
                f"The image exceeds the {limit // (1024 * 1024)} MB upload limit."
            )

        extension = Path(uploaded.name).suffix.lower()
        uploaded.seek(0)
        header = uploaded.read(16)
        uploaded.seek(0)
        valid_signature = (
            extension in {".jpg", ".jpeg"} and header.startswith(b"\xff\xd8\xff")
        ) or (
            extension == ".png" and header.startswith(b"\x89PNG\r\n\x1a\n")
        )
        if not valid_signature:
            raise ValidationError(
                "The file contents do not match a valid "
                f"{extension.lstrip('.').upper()} image."
            )
        return uploaded

    def clean_front_file(self):
        return self._clean_cin_image("front_file")

    def clean_back_file(self):
        return self._clean_cin_image("back_file")


class ProfileUpdateForm(forms.Form):
    first_name = forms.CharField(
        label="First name",
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )
    last_name = forms.CharField(
        label="Last name",
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )
    phone = forms.CharField(
        label="Phone number",
        max_length=20,
        required=False,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "+216 ..."}),
    )
    cin = forms.CharField(
        label="CIN (8 digits)",
        max_length=30,
        required=False,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "12345678"}),
    )
    municipality = forms.CharField(
        label="Municipality",
        max_length=120,
        required=False,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g., Tunis"}),
    )
    address = forms.CharField(
        label="Address",
        required=False,
        widget=forms.Textarea(attrs={"class": "form-control", "rows": 3}),
    )

    def __init__(self, *args, lang="en", **kwargs):
        super().__init__(*args, **kwargs)
        if lang == "ar":
            self.fields["municipality"].widget.attrs["placeholder"] = "مثلاً: تونس"
        elif lang == "fr":
            self.fields["municipality"].widget.attrs["placeholder"] = "ex. Tunis"

    def clean_cin(self):
        cin = (self.cleaned_data.get("cin") or "").strip()
        if cin and (not cin.isdigit() or len(cin) != 8):
            raise ValidationError("CIN must contain exactly 8 digits when provided.")
        return cin


class EmployeeCommentForm(forms.Form):
    text = forms.CharField(
        label="Internal note",
        required=True,
        max_length=3000,
        widget=forms.Textarea(attrs={
            "class": "form-control",
            "rows": 3,
            "placeholder": "Write an internal note for municipal agents...",
        }),
    )
    visibility = forms.ChoiceField(
        label="Visibility",
        required=False,
        choices=(
            ("internal", "Internal only (municipal agents)"),
            ("public", "Visible to citizen (sends notification)"),
        ),
        initial="internal",
        widget=forms.HiddenInput(),
    )

    def __init__(self, *args, lang="en", **kwargs):
        super().__init__(*args, **kwargs)
        if lang == "ar":
            self.fields["text"].widget.attrs["placeholder"] = "اكتب ملاحظة داخلية للأعوان البلديين فقط..."
        elif lang == "fr":
            self.fields["text"].widget.attrs["placeholder"] = "Rédigez une note interne pour les agents municipaux..."

    def clean_visibility(self):
        return self.cleaned_data.get("visibility") or "internal"


class EmployeeAdditionalDocsForm(forms.Form):
    delivery_mode = forms.ChoiceField(
        label="Submission method",
        required=False,
        choices=(
            ("online_upload", "Online — upload supplementary document"),
            ("in_person", "In person — bring originals to nearest municipality"),
        ),
        initial="online_upload",
        widget=forms.Select(attrs={"class": "form-control form-control-sm"}),
    )
    reason = forms.CharField(
        label="Missing or complementary documents required",
        required=True,
        max_length=3000,
        widget=forms.Textarea(attrs={
            "class": "form-control",
            "rows": 3,
            "placeholder": "Specify the supplementary document to upload or which original documents to bring in person...",
        }),
    )

    def __init__(self, *args, lang="en", **kwargs):
        super().__init__(*args, **kwargs)
        if lang == "ar":
            self.fields["delivery_mode"].choices = (
                ("online_upload", "عبر البوابة — رفع وثيقة إضافية"),
                ("in_person", "حضورياً — إحضار الوثائق الأصلية لأقرب دائرة بلدية"),
            )
            self.fields["reason"].widget.attrs["placeholder"] = "اذكر الوثيقة الإضافية المطلوبة أو الأصول الواجب الاستظهار بها لدى أقرب دائرة بلدية..."
        elif lang == "fr":
            self.fields["delivery_mode"].choices = (
                ("online_upload", "En ligne — déposer une pièce complémentaire"),
                ("in_person", "En personne — apporter les originaux à la municipalité la plus proche"),
            )
            self.fields["reason"].widget.attrs["placeholder"] = "Indiquez la pièce complémentaire à joindre ou les originaux à présenter sur place..."

    def clean_delivery_mode(self):
        return self.cleaned_data.get("delivery_mode") or "online_upload"


class EmployeeRejectForm(forms.Form):
    reason = forms.CharField(
        label="Rejection reason (mandatory)",
        required=True,
        max_length=3000,
        widget=forms.Textarea(attrs={
            "class": "form-control",
            "rows": 3,
            "placeholder": "Provide the official municipal reason for rejecting this request...",
        }),
    )

    def __init__(self, *args, lang="en", **kwargs):
        super().__init__(*args, **kwargs)
        if lang == "ar":
            self.fields["reason"].widget.attrs["placeholder"] = "اذكر السبب الرسمي لرفض هذا المطلب..."
        elif lang == "fr":
            self.fields["reason"].widget.attrs["placeholder"] = "Indiquez le motif officiel du rejet de cette demande..."


class EmployeeApproveForm(forms.Form):
    note = forms.CharField(
        label="Official approval note (optional)",
        required=False,
        max_length=2000,
        widget=forms.Textarea(attrs={
            "class": "form-control",
            "rows": 2,
            "placeholder": "Optional remark to appear on the issued certificate and citizen email...",
        }),
    )
    final_pdf = forms.FileField(
        label="Upload custom signed PDF (optional — leave empty to auto-generate official PDF)",
        required=False,
        validators=[FileExtensionValidator(allowed_extensions=["pdf"])],
        widget=forms.ClearableFileInput(attrs={
            "accept": ".pdf",
            "class": "form-control",
        }),
    )

    def __init__(self, *args, lang="en", **kwargs):
        super().__init__(*args, **kwargs)
        if lang == "ar":
            self.fields["note"].widget.attrs["placeholder"] = "ملاحظة اختيارية تضاف للوثيقة الصادرة (اتركه فارغاً للإصدار الآلي)..."
        elif lang == "fr":
            self.fields["note"].widget.attrs["placeholder"] = "Remarque facultative sur le document délivré..."

    def clean_final_pdf(self):
        uploaded = self.cleaned_data.get("final_pdf")
        if not uploaded:
            return None
        limit = getattr(settings, "MAX_UPLOAD_SIZE_BYTES", 10 * 1024 * 1024)
        if uploaded.size <= 0:
            raise ValidationError("The uploaded PDF file is empty.")
        if uploaded.size > limit:
            raise ValidationError(
                f"The PDF exceeds the {limit // (1024 * 1024)} MB limit."
            )
        uploaded.seek(0)
        header = uploaded.read(8)
        uploaded.seek(0)
        if not header.startswith(b"%PDF-"):
            raise ValidationError("The uploaded file is not a valid PDF document.")
        return uploaded
