# compras/forms.py

from django import forms
from django.forms import inlineformset_factory, BaseInlineFormSet
from .models import Compra, CompraDetalle
from applications.productos.models import Producto
from applications.proveedores.models import Proveedor
from applications.compras.models import Gasto


class CompraForm(forms.ModelForm):
    class Meta:
        model = Compra
        fields = ['proveedor', 'tipo']
        # 🎯 AGREGAR WIDGETS AQUÍ PARA CONTROLAR EL CSS 🎯
        widgets = {
            'proveedor': forms.Select(attrs={'class': 'form-control select-corto'}), # <-- CLASE AÑADIDA
            'tipo': forms.Select(attrs={'class': 'form-control'}),
        }

    # 🎯 CORRECCIÓN: Filtrar el QuerySet del Proveedor 🎯
    def __init__(self, *args, **kwargs):
        # 1. Extraer el usuario que fue pasado desde la vista (user=request.user)
        self.user = kwargs.pop('user', None) 
        super().__init__(*args, **kwargs)

        if self.user:
            # 2. Definir el QuerySet base
            proveedores_qs = Proveedor.objects.all()
            
            # 3. Aplicar el filtro condicional basado en el rol
            if self.user.rol == 'admin':
                # El admin ve los proveedores que él creó
                proveedores_qs = proveedores_qs.filter(usuario=self.user)
            else:
                # El vendedor/otro usuario ve los proveedores de su administrador
                proveedores_qs = proveedores_qs.filter(usuario=self.user.creado_por)
                
            # 4. Asignar el QuerySet filtrado al campo 'proveedor'
            self.fields['proveedor'].queryset = proveedores_qs
            self.fields['proveedor'].widget.attrs.update({'class': 'form-control'})


# ------------------------------
#   FORMSET PROFESIONAL
# ------------------------------

class CompraDetalleFormSet(BaseInlineFormSet):

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)

        if self.user:
            if self.user.rol == 'admin':
                productos_qs = Producto.objects.filter(usuario=self.user)
            else:
                productos_qs = Producto.objects.filter(usuario=self.user.creado_por)

            for form in self.forms:
                form.fields['producto'].queryset = productos_qs

                # 🔒 Ocultar categoría
                if 'categoria' in form.fields:
                    form.fields['categoria'].widget = forms.HiddenInput()

                # 🎯 WIDGETS NUEVOS
                form.fields['precio_venta'].widget.attrs.update({
                    'class': 'form-control'
                })

                form.fields['tiene_caducidad'].widget = forms.Select(
                    choices=[(False, 'No'), (True, 'Sí')],
                    attrs={
                        'class': 'form-control tiene-caducidad'
                    }
                )

                form.fields['fecha_caducidad'].widget = forms.DateInput(
                    attrs={
                        'type': 'date',
                        'class': 'form-control fecha-caducidad'
                    }
                )

    def clean(self):
        super().clean()

        tiene_items = False

        for form in self.forms:
            if form.cleaned_data.get('DELETE', False):
                continue

            producto = form.cleaned_data.get('producto')

            if producto:
                tiene_items = True

                # 🔴 VALIDACIÓN DE CADUCIDAD
                if form.cleaned_data.get('tiene_caducidad') and not form.cleaned_data.get('fecha_caducidad'):
                    raise forms.ValidationError(
                        "Si el producto tiene caducidad, debe ingresar la fecha."
                    )

        if not tiene_items:
            raise forms.ValidationError(
                "Debe agregar al menos un producto a la compra."
            )

# Crear el formset usando el formset personalizado
CompraDetalleFormSet = inlineformset_factory(
    Compra,
    CompraDetalle,
    formset=CompraDetalleFormSet,
    fields=['producto', 
            'cantidad', 
            'precio',          # precio compra
            'precio_venta',    # 🟢 nuevo
            'tiene_caducidad', # 🟢 nuevo
            'fecha_caducidad', # 🟢 nuevo 
            'categoria'
            ],
    extra=1,
    can_delete=True
)

class GastoForm(forms.ModelForm):
    class Meta:
        model = Gasto
        fields = ['concepto', 'descripcion', 'monto']
        widgets = {
            'concepto': forms.TextInput(attrs={'class': 'form-control'}),
            'descripcion': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'monto': forms.NumberInput(attrs={'class': 'form-control'}),
        }