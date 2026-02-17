from django import forms
from .models import Devolucion, DetalleDevolucion
from applications.ventas.models import Venta
from applications.productos.models import Producto
from applications.clientes.models import Cliente
from django.db.models import Q
import re


class DevolucionForm(forms.ModelForm):

    class Meta:
        model = Devolucion
        fields = ['cliente', 'venta', 'motivo']
        widgets = {
            'cliente': forms.Select(attrs={
                'class': 'form-select'
            }),
            'venta': forms.Select(attrs={
                'class': 'form-select'
            }),
            'motivo': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Motivo de la devolución (opcional)'
            })
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # 🔹 Solo clientes existentes
        self.fields['cliente'].queryset = Cliente.objects.all()
        
        # 🔹 Solo ventas con cliente_fk (ventas largas con derecho a devolución)
        self.fields['venta'].queryset = Venta.objects.filter(
            cliente_fk__isnull=False
        ).select_related('cliente_fk').order_by('-id')
        
        # Personalizar el label del select para mostrar info útil
        self.fields['venta'].label_from_instance = lambda obj: f"Venta #{obj.id} - {obj.cliente_fk.nombre} - ${obj.total_venta}"

    def clean_motivo(self):
        motivo = self.cleaned_data.get('motivo')
        
        if motivo:
            # Validar que el motivo no contenga solo números
            if re.match(r'^\d+$', motivo.strip()):
                raise forms.ValidationError("El motivo no puede contener solo números.")
            
            # Validar que tenga al menos un carácter alfabético
            if not re.search(r'[a-zA-ZáéíóúÁÉÍÓÚñÑ]', motivo):
                raise forms.ValidationError("El motivo debe contener texto válido.")
        
        return motivo
    
    def clean(self):
        cleaned_data = super().clean()
        venta = cleaned_data.get('venta')
        
        # ✅ Validar que no exista ya una devolución para esta venta
        if venta:
            devolucion_existente = Devolucion.objects.filter(venta=venta).exists()
            if devolucion_existente:
                raise forms.ValidationError(
                    f"❌ Ya existe una devolución registrada para la venta #{venta.id}. "
                    "Solo se permite una devolución por venta."
                )
        
        return cleaned_data

class DetalleDevolucionForm(forms.ModelForm):

    class Meta:
        model = DetalleDevolucion
        fields = ['producto', 'cantidad', 'precio_unitario']
        widgets = {
            'producto': forms.Select(attrs={
                'class': 'form-select'
            }),
            'cantidad': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 1
            }),
            'precio_unitario': forms.NumberInput(attrs={
                'class': 'form-control',
                'readonly': True
            }),
        }

    def clean_cantidad(self):
        cantidad = self.cleaned_data.get('cantidad')

        if cantidad <= 0:
            raise forms.ValidationError("La cantidad debe ser mayor a cero.")

        return cantidad

