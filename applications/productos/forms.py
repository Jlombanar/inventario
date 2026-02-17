from django import forms
from .models import Producto
from django.core.exceptions import ValidationError # <-- ¡Añadir!
from django.forms.widgets import TextInput, NumberInput

class ProductoForm(forms.ModelForm):
    """Formulario para crear o editar productos con estilo Bootstrap."""
    
    def __init__(self, *args, **kwargs):
        # 1. Recupera el 'user' y 'is_edit' de los kwargs (lo pasaremos desde la vista)
        self.user = kwargs.pop('user', None)
        self.is_edit = kwargs.pop('is_edit', False)
        super().__init__(*args, **kwargs)

        self.fields['precio'].localize = True
        self.fields['precio_compra'].localize = True
        
        # Si no es edición (es creación), REMOVER el campo precio completamente
        if not self.is_edit:
            self.fields.pop('precio', None)
        else:
            self.fields['precio'].required = True

    class Meta:
        model = Producto
        fields = ['nombre', 'categoria', 'precio', 'precio_compra' ,'stock', 'codigo_de_barras']  # Incluye el nuevo campo 'categoria'
        widgets = {
            'nombre': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ingrese el nombre del producto'
            }),

            'codigo_de_barras': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ingrese el código de barras del producto'
            }),

            'categoria': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ingrese la categoría del producto'
            }),

            'precio_compra': TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ingrese el precio de compra',
                'readonly': 'readonly'  # Hacer que el campo sea de solo lectura
            }),

            'precio': TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ingrese el precio de venta',
                
            }),
            'stock': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ingrese la cantidad en stock',
                'min': '0',
                'readonly': 'readonly'  # Hacer que el campo sea de solo lectura
            }),
        }

    def clean_precio(self):
        precio = self.cleaned_data.get('precio')
        if precio is not None and precio < 0:
            raise forms.ValidationError("El precio no puede ser negativo.")
        return precio

    def clean_stock(self):
        stock = self.cleaned_data.get('stock')
        if stock is not None and stock < 0:
            raise forms.ValidationError("El stock no puede ser negativo.")
        return stock
    
    def clean(self):
        cleaned_data = super().clean()
        codigo = cleaned_data.get('codigo_de_barras')
        
        # 2. Validar solo si tenemos el código y el usuario
        if codigo and self.user:
            # Filtra todos los productos con ese código para ESTE usuario
            qs = Producto.objects.filter(
                codigo_de_barras=codigo, 
                usuario=self.user
            )
            
            # Si estamos EDITANDO, excluimos la instancia actual.
            if self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)

            # Si el queryset todavía tiene elementos, significa que es un duplicado.
            if qs.exists():
                # 3. Lanzar la excepción de validación que la vista capturará.
                raise ValidationError(
                    "¡Advertencia! Ya existe un producto registrado con este mismo código de barras.",
                    code='duplicate_barcode'
                )
        
        return cleaned_data