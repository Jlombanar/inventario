# applications/proveedores/forms.py

from django import forms
from .models import Proveedor
from django.core.validators import RegexValidator

# Validador de teléfono (exactamente 10 dígitos)
phone_regex = RegexValidator(
    regex=r'^\d{10}$',
    message='Ingresa un número de teléfono válido de 10 dígitos.'
)

class ProveedorForm(forms.ModelForm):

    # Sobrescribimos el campo teléfono para añadir el validador
    telefono = forms.CharField(
        max_length=10,
        validators=[phone_regex],
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Teléfono'
        }),
    )

    class Meta:
        model = Proveedor
        fields = ['nombre', 'empresa', 'telefono', 'correo', 'direccion']
        widgets = {
            'nombre': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nombre del proveedor'
            }),
            'empresa': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nombre de la empresa'
            }),
            'correo': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'Correo electrónico',
                'required': True
            }),
            'direccion': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Dirección'
            }),
        }

    # Validación personalizada del correo (opcional, solo mejora el mensaje)
    def clean_correo(self):
        correo = self.cleaned_data.get('correo')
        return correo

    # Recibimos el usuario desde la vista
    def __init__(self, *args, **kwargs):
        self.request_user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)

    # Validación de negocio: proveedor único por usuario (nombre + empresa)
    def clean(self):
        cleaned_data = super().clean()
        empresa = cleaned_data.get('empresa')
        telefono = cleaned_data.get('telefono')

        if not self.request_user:
            return cleaned_data

        # --- VALIDAR EMPRESA ÚNICA POR USUARIO ---
        if empresa:
            qs_empresa = Proveedor.objects.filter(
                usuario=self.request_user,
                empresa__iexact=empresa
            )

            if self.instance.pk:
                qs_empresa = qs_empresa.exclude(pk=self.instance.pk)

            if qs_empresa.exists():
                self.add_error(
                    'empresa',
                    '❌ Ya tienes un proveedor registrado con esta empresa.'
                )

        # --- VALIDAR TELÉFONO ÚNICO POR USUARIO ---
        if telefono:
            qs_telefono = Proveedor.objects.filter(
                usuario=self.request_user,
                telefono=telefono
            )

            if self.instance.pk:
                qs_telefono = qs_telefono.exclude(pk=self.instance.pk)

            if qs_telefono.exists():
                self.add_error(
                    'telefono',
                    '❌ Ya tienes un proveedor registrado con este teléfono.'
                )

        return cleaned_data

