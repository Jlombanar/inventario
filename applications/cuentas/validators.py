from django.core.exceptions import ValidationError

class LongitudMinimaValidator:
    def __init__(self, min_length=8):
        self.min_length = min_length

    def validate(self, password, user=None):
        if len(password) < self.min_length:
            raise ValidationError(
                f"La contraseña es demasiado corta. Debe tener al menos {self.min_length} caracteres.",
                code='password_too_short',
            )

    def get_help_text(self):
        return f"La contraseña debe tener al menos {self.min_length} caracteres."


class ContraseñaComunValidator:
    def __init__(self):
        self.contraseñas_comunes = ["123456", "password", "123", "qwerty", "abc123"]

    def validate(self, password, user=None):
        if password.lower() in self.contraseñas_comunes:
            raise ValidationError(
                "La contraseña es demasiado común.",
                code='password_too_common',
            )

    def get_help_text(self):
        return "La contraseña no debe ser demasiado común."


class ContraseñaNumericaValidator:
    def validate(self, password, user=None):
        if password.isdigit():
            raise ValidationError(
                "La contraseña no puede ser completamente numérica.",
                code='password_entirely_numeric',
            )

    def get_help_text(self):
        return "La contraseña no debe ser completamente numérica."
