from django import forms
from .models import Cliente
import re

class ClienteForm(forms.ModelForm):
    class Meta:
        model = Cliente
        fields = ['nombre', 'telefono', 'documento']
        widgets = {
            'nombre': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nombre completo',
                'maxlength': '150'
            }),
            'telefono': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Teléfono (ej: 3001234567 o +573001234567)',
                'maxlength': '13',  # Cambiado de 10 a 13 para permitir +57
            }),
            'documento': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Cédula o Tarjeta de identidad',
                'maxlength': '11',
                'pattern': '[0-9]*',
                'inputmode': 'numeric'
            }),
        }

    def clean_nombre(self):
        nombre = self.cleaned_data.get('nombre', '').strip()
        
        # 1. Solo letras y espacios
        if not re.match(r'^[a-zA-ZáéíóúÁÉÍÓÚñÑ\s]+$', nombre):
            raise forms.ValidationError("El nombre solo puede contener letras y espacios.")
        
        # 2. Mínimo 2 palabras (nombre + apellido)
        palabras = nombre.split()
        if len(palabras) < 2:
            raise forms.ValidationError("Debe ingresar al menos nombre y apellido.")
        
        # 3. No permitir letras repetidas más de 3 veces
        if re.search(r'(.)\1{3,}', nombre):
            raise forms.ValidationError("El nombre contiene letras repetidas de forma no válida.")
        
        # 4. Palabras muy cortas (menos de 3 letras) solo permitidas si hay 3+ palabras
        palabras_cortas = [p for p in palabras if len(p) <= 2]
        if palabras_cortas and len(palabras) < 3:
            raise forms.ValidationError("Ingrese el nombre completo (nombre y apellidos).")
        
        return nombre

    def clean_telefono(self):
        telefono = self.cleaned_data.get('telefono', '').strip()
        
        if not telefono:
            return telefono  # Permitir vacío (campo opcional)
        
        # Limpiar el teléfono (quitar espacios, guiones, paréntesis)
        telefono_limpio = telefono.replace(' ', '').replace('-', '').replace('(', '').replace(')', '')
        
        # Aceptar formato con +57 (13 caracteres) o sin +57 (10 dígitos)
        if telefono_limpio.startswith('+57'):
            # Formato: +573001234567 (debe tener 13 caracteres)
            if len(telefono_limpio) != 13 or not telefono_limpio[1:].isdigit():
                raise forms.ValidationError('El teléfono con +57 debe tener 13 caracteres (+57 + 10 dígitos).')
        elif telefono_limpio.startswith('57') and len(telefono_limpio) == 12:
            # Formato: 573001234567 (12 caracteres sin el +)
            if not telefono_limpio.isdigit():
                raise forms.ValidationError('El teléfono solo puede contener números.')
            # Agregar el + al inicio
            telefono_limpio = f'+{telefono_limpio}'
        elif len(telefono_limpio) == 10:
            # Formato: 3001234567 (10 dígitos sin código de país)
            if not telefono_limpio.isdigit():
                raise forms.ValidationError('El teléfono solo puede contener números.')
            # Agregar +57 al inicio
            telefono_limpio = f'+57{telefono_limpio}'
        else:
            raise forms.ValidationError('El teléfono debe tener 10 dígitos o formato +573001234567.')
        
        # Validar que no exista otro cliente con el mismo teléfono
        qs = Cliente.objects.filter(telefono=telefono_limpio, activo=True)
        if self.instance.pk:  # Si es edición, excluir el cliente actual
            qs = qs.exclude(pk=self.instance.pk)
        
        if qs.exists():
            raise forms.ValidationError("Ya existe un cliente con este teléfono.")
        
        return telefono_limpio  # Retornar el teléfono formateado con +57

    def clean_documento(self):
        documento = self.cleaned_data.get('documento', '').strip()
        
        if not documento:
            return documento  # Permitir vacío (campo opcional)
        
        # 1. Solo números
        if not re.match(r'^\d+$', documento):
            raise forms.ValidationError("El documento solo puede contener números.")
        
        # 2. Longitud válida (6-11 dígitos para cédula o tarjeta de identidad)
        if len(documento) < 6 or len(documento) > 11:
            raise forms.ValidationError("El documento debe tener entre 6 y 11 dígitos.")
        
        # 3. Validar que no exista otro cliente con el mismo documento
        qs = Cliente.objects.filter(documento=documento, activo=True)
        if self.instance.pk:  # Si es edición, excluir el cliente actual
            qs = qs.exclude(pk=self.instance.pk)
        
        if qs.exists():
            raise forms.ValidationError("Ya existe un cliente con este documento.")
        
        return documento