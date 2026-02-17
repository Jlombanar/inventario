from django import forms
from django.core.exceptions import ValidationError
from .models import Venta, DetalleVenta


class VentaForm(forms.ModelForm):

    class Meta:
        model = Venta
        fields = ['cliente', 'forma_pago', 'banco', 'referencia']
        widgets = {
            'cliente': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nombre del cliente'
            }),
            'forma_pago': forms.Select(attrs={
                'class': 'form-select'
            }),
            'banco': forms.Select(attrs={
                'class': 'form-select'
            }),
            'referencia': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Número o código de referencia'
            }),
        }

    def clean(self):
        cleaned_data = super().clean()
        forma_pago = cleaned_data.get('forma_pago')
        banco = cleaned_data.get('banco')
        referencia = cleaned_data.get('referencia')

        # 🔐 VALIDACIÓN CONDICIONAL
        if forma_pago == 'Transferencia':
            if not banco:
                raise ValidationError({
                    'banco': 'Debes seleccionar un banco para pagos por transferencia.'
                })
            if not referencia:
                raise ValidationError({
                    'referencia': 'Debes ingresar la referencia de la transferencia.'
                })
        else:
            # Si es efectivo, limpiamos estos campos
            cleaned_data['banco'] = None
            cleaned_data['referencia'] = None

        return cleaned_data

    def save(self, commit=True, usuario=None):
        venta = super().save(commit=False)

        if usuario:
            venta.usuario = usuario
            venta.vendedor = usuario

        if commit:
            venta.save()

        return venta


class DetalleVentaForm(forms.ModelForm):

    class Meta:
        model = DetalleVenta
        fields = ['producto', 'cantidad', 'precio_unitario']
        widgets = {
            'producto': forms.Select(attrs={'class': 'form-select'}),
            'cantidad': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 1
            }),
            'precio_unitario': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01'
            }),
        }
