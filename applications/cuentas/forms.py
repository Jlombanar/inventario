# cuentas/forms.py

from django import forms
from django.contrib.auth.forms import AuthenticationForm, SetPasswordForm
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from .models import Usuario, PasswordResetCode

class RegistroForm(forms.ModelForm):

    # 🎯 CORRECCIÓN: Definición explícita del campo email como requerido
    email = forms.EmailField(
        label="Dirección de correo electrónico", 
        required=True, # <--- ¡CLAVE! Hace que el campo sea obligatorio
        widget=forms.EmailInput(attrs={'placeholder': 'ejemplo@dominio.com'}) # Widget opcional para mejor UI
    )

    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'password-input'}), # 🎯 CLASE AÑADIDA
        label="Contraseña",
        help_text="Tu contraseña debe tener al menos 8 caracteres, no ser común, y contener números y letras."
    )
    confirmar_password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'password-confirm'}), # 🎯 CLASE AÑADIDA
        label="Confirmar contraseña"
    )

    first_name = forms.CharField(
    label="Nombre completo",
    required=False,
    widget=forms.TextInput(attrs={'placeholder': 'Tu nombre completo'})
    )

    class Meta:
        model = Usuario
        fields = ['username', 'email', 'first_name', 'telefono', 'password']

    # 🔹 Validación NUEVA de teléfono (10 dígitos)
    def clean_telefono(self):
        telefono = self.cleaned_data.get("telefono")

        if not telefono.isdigit():
            raise forms.ValidationError("El teléfono solo debe contener números.")

        if len(telefono) != 10:
            raise forms.ValidationError("El número de teléfono debe tener exactamente 10 dígitos.")

        return telefono

    def clean_password(self):
        password = self.cleaned_data.get("password")
        if password:
            try:
                validate_password(password, user=None)
            except ValidationError as e:
                raise forms.ValidationError(e.messages)
        return password

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        confirmar_password = cleaned_data.get("confirmar_password")

        if password and confirmar_password and password != confirmar_password:
            raise forms.ValidationError("Las contraseñas no coinciden.")

        return cleaned_data

    def save(self, commit=True):
        """
        Guardar el usuario con is_active=False hasta que confirme su email.
        """
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password"])
        user.email_verified = False
        user.is_active = False
        if commit:
            user.save()
        return user


class LoginForm(AuthenticationForm):
    username = forms.CharField(label="Usuario")
    password = forms.CharField(widget=forms.PasswordInput, label="Contraseña")


# ==========================================================
# FORMULARIOS PARA RECUPERACIÓN DE CONTRASEÑA PERSONALIZADA
# ==========================================================

class EmailForm(forms.Form):
    email = forms.EmailField(
        label="Correo Electrónico",
        widget=forms.EmailInput(attrs={'placeholder': 'Ingresa tu correo'}),
    )

class CodeVerificationForm(forms.Form):
    code = forms.CharField(
        label="Código de Verificación",
        max_length=6,
        widget=forms.TextInput(attrs={'placeholder': 'Código de 6 dígitos'}),
        help_text="El código expira en 10 minutos."
    )

    def clean_code(self):
        code = self.cleaned_data['code']
        if not code.isdigit() or len(code) != 6:
            raise forms.ValidationError("El código debe ser exactamente 6 dígitos numéricos.")
        return code


class CustomSetPasswordForm(SetPasswordForm):
    new_password1 = forms.CharField(
        label="Nueva Contraseña",
        widget=forms.PasswordInput(attrs={
            'placeholder': 'Nueva contraseña',
            'class': 'password-input' # 🎯 CLASE AÑADIDA
        }),
        help_text=SetPasswordForm.base_fields['new_password1'].help_text
    )
    new_password2 = forms.CharField(
        label="Confirmar Contraseña",
        widget=forms.PasswordInput(attrs={
            'placeholder': 'Confirma la nueva contraseña',
            'class': 'password-confirm' # 🎯 CLASE AÑADIDA
        })
    )

    def clean_new_password1(self):
        password1 = self.cleaned_data.get('new_password1')
        if len(password1) < 8:
            raise forms.ValidationError("La contraseña debe tener al menos 8 caracteres.")
        return password1
