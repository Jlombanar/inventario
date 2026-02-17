from django import forms
from applications.cuentas.models import Usuario
from django.core.exceptions import ValidationError
from django.contrib.auth.password_validation import validate_password

class UsuarioForm(forms.ModelForm):
    # Nota: Usamos 'password' en lugar de 'contraseña' si es un campo heredado de AbstractUser
    # Asumo que tu modelo Usuario mapea 'password' (heredado)
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control password-input', # 🎯 Clase para JavaScript
            'placeholder': 'Dejar vacío para no cambiar'
        }),
        label="Contraseña",
        required=False
    )

    # Añadimos un __init__ para manejar si estamos creando o editando
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Si es un formulario de creación (no tiene instancia), hacemos el campo requerido
        if not self.instance.pk:
            self.fields['password'].required = True
        
        # 🔹 Limitar las opciones del rol solo a 'Vendedor'
        self.fields['rol'].choices = [('vendedor', 'Vendedor')]

    class Meta:
        model = Usuario
        # Nota: Cambié 'contraseña' por 'password' para que Django lo maneje correctamente
        fields = ['username', 'nombre', 'apellido', 'email', 'telefono', 'rol', 'password'] 
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control'}),
            'nombre': forms.TextInput(attrs={'class': 'form-control'}),
            'apellido': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'telefono': forms.TextInput(attrs={'class': 'form-control'}),
            'rol': forms.Select(attrs={'class': 'form-select',}),
        }

        # 🎯 MEJOR PRÁCTICA: Usar labels fuera de widgets para ModelForms
        labels = {
            'email': 'Dirección de correo electrónico', # O 'Correo electrónico'
            'username': 'Nombre de usuario',
            # Puedes añadir más campos aquí si quieres cambiar sus etiquetas
        }
    
    # --- 🎯 VALIDACIONES PERSONALIZADAS ---

    # 1. Validación de Unicidad de Usuario (redundante, pero explícita es mejor)
    def clean_username(self):
        username = self.cleaned_data.get('username')
        if Usuario.objects.filter(username=username).exists():
            # Si estamos editando un usuario existente, excluimos su propio username
            if self.instance and self.instance.username == username:
                return username
            raise forms.ValidationError("Este nombre de usuario ya está registrado.")
        return username

    # 2. Validación de Unicidad de Email (CRUCIAL)
    def clean_email(self):
        email = self.cleaned_data.get('email')
        if Usuario.objects.filter(email__iexact=email).exists():
            # Si estamos editando un usuario existente, excluimos su propio email
            if self.instance and self.instance.email == email:
                return email
            raise forms.ValidationError("Este correo electrónico ya está registrado.")
        return email

    # 3. Validación de Teléfono (Formato 10 dígitos)
    def clean_telefono(self):
        telefono = self.cleaned_data.get("telefono")
        if telefono and not telefono.isdigit():
            raise forms.ValidationError("El teléfono solo debe contener números.")
        if telefono and len(telefono) != 10:
            raise forms.ValidationError("El número de teléfono debe tener exactamente 10 dígitos.")
        return telefono
    
    # 4. Validación de Contraseña (Seguridad)
    def clean_password(self):
        password = self.cleaned_data.get("password")
        
        if password:
            try:
                # Usa tus validadores de seguridad definidos en settings.py
                validate_password(password, user=None)
            except ValidationError as e:
                raise forms.ValidationError(e.messages)
        
        # Si no se introduce una contraseña (edición), devolvemos None, 
        # y la vista lo ignorará.
        return password