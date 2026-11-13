"""
Política de contraseñas basada en NIST SP 800-63B y OWASP ASVS V2.1:
longitud mínima 8 (configurable), máximo 72 bytes (límite de bcrypt),
rechazo de contraseñas comunes/comprometidas (lista de bloqueo), de las que
contienen el nombre de usuario y de secuencias triviales. No se imponen
reglas de composición arbitrarias (NIST 800-63B §5.1.1.2).
"""
from typing import List

from src.core.config import settings

CONTRASENAS_COMUNES = {
    "password", "password1", "password123", "12345678", "123456789", "1234567890",
    "qwerty123", "qwertyuiop", "abc12345", "admin123", "administrador", "iloveyou",
    "11111111", "00000000", "letmein1", "welcome1", "contraseña", "contrasena",
    "aceros123", "aza12345", "trefilado", "operador1", "supervisor1", "1q2w3e4r",
    "12341234", "passw0rd", "changeme", "qazwsxedc", "football", "monkey123",
}
MAX_BYTES = 72


def validar_password(password: str, username: str = "") -> List[str]:
    """Devuelve la lista de incumplimientos (vacía si la contraseña es válida)."""
    errores: List[str] = []
    if len(password) < settings.password_min_length:
        errores.append(f"Debe tener al menos {settings.password_min_length} caracteres.")
    if len(password.encode("utf-8")) > MAX_BYTES:
        errores.append("Es demasiado larga (máximo 72 bytes).")
    if password.lower() in CONTRASENAS_COMUNES:
        errores.append("Es una contraseña común o comprometida.")
    if username and username.lower() in password.lower():
        errores.append("No puede contener el nombre de usuario.")
    if password and len(set(password)) == 1:
        errores.append("No puede repetir un mismo carácter.")
    if password.isdigit() and len(password) > 1 and _es_secuencia(password):
        errores.append("No puede ser una secuencia numérica simple.")
    return errores


def _es_secuencia(texto: str) -> bool:
    """Indica si un texto numérico es una secuencia simple ascendente o descendente (ej. 12345678)."""
    pasos = {int(b) - int(a) for a, b in zip(texto, texto[1:], strict=False)}
    return pasos <= {1} or pasos <= {-1}
