"""Pruebas de configuración, seguridad criptográfica, política de contraseñas
y limitador de tasa."""
import pytest
from fastapi import HTTPException

from src.core import config
from src.core.password_policy import validar_password
from src.core.ratelimit import SlidingWindowLimiter
from src.core.security import hash_password, verify_password, create_access_token, decode_access_token
import jwt


def test_hash_no_es_texto_plano_y_verifica():
    h = hash_password("Clave#Segura-99")
    assert h != "Clave#Segura-99" and h.startswith("$2")
    assert verify_password("Clave#Segura-99", h)
    assert not verify_password("otra", h)


def test_hash_con_sal_distinta():
    h1 = hash_password("Clave#Segura-99")
    h2 = hash_password("Clave#Segura-99")
    assert h1 != h2


def test_verify_password_hash_corrupto():
    assert verify_password("x", "no-es-un-hash") is False


def test_jwt_roundtrip_y_claims():
    payload = decode_access_token(create_access_token("ana", "Operador", 3))
    assert payload["sub"] == "ana" and payload["rol"] == "Operador" and payload["tv"] == 3
    assert payload["iss"] == "aza-trefilado" and payload["jti"]


def test_jwt_manipulado_o_firma_ajena():
    token = create_access_token("ana", "Operador")
    assert decode_access_token(token + "x") is None
    falso = jwt.encode({"sub": "ana", "iss": "aza-trefilado"}, "otra-clave-distinta-0123456789abcdef", algorithm="HS256")
    assert decode_access_token(falso) is None


def test_jwt_algoritmo_none_rechazado():
    import base64
    import json
    cab = base64.urlsafe_b64encode(json.dumps({"alg": "none", "typ": "JWT"}).encode()).rstrip(b"=").decode()
    cuerpo = base64.urlsafe_b64encode(json.dumps({"sub": "admin", "iss": "aza-trefilado"}).encode()).rstrip(b"=").decode()
    assert decode_access_token(f"{cab}.{cuerpo}.") is None


def test_jwt_sin_expiracion_rechazado():
    """Un token válido en firma pero sin `exp` no se acepta (no hay tokens eternos)."""
    from src.core.config import settings
    eterno = jwt.encode({"sub": "ana", "iss": "aza-trefilado"}, settings.secret_key, algorithm=settings.algorithm)
    assert decode_access_token(eterno) is None


def test_jwt_clave_publica_como_secreto_hmac_rechazado():
    """Confusión de algoritmo (CVE-2024-33663): firmar HS256 con una clave pública PEM no sirve."""
    pem = b"-----BEGIN PUBLIC KEY-----\nMFkwEwYHKoZIzj0CAQYIKoZIzj0DAQcDQgAE\n-----END PUBLIC KEY-----\n"
    try:
        falso = jwt.encode({"sub": "admin", "iss": "aza-trefilado", "exp": 9999999999}, pem, algorithm="HS256")
    except Exception:  # PyJWT puede negarse a usar una clave PEM como secreto HMAC
        return
    assert decode_access_token(falso) is None


@pytest.mark.parametrize("password,fragmento", [
    ("corta1", "al menos"), ("password", "común"), ("12345678", "común"),
    ("aaaaaaaaa", "repetir"), ("123456789", "común"), ("987654321", "secuencia"),
    ("x" * 80, "demasiado larga"),
])
def test_politica_rechaza(password, fragmento):
    assert any(fragmento in e for e in validar_password(password))


def test_politica_rechaza_usuario_en_clave():
    assert any("usuario" in e for e in validar_password("marta-2026-xx", "marta"))


def test_politica_acepta_frase_larga_sin_composicion():
    assert validar_password("tres caballos corren veloz") == []


def test_limitador_bloquea_y_retry_after():
    lim = SlidingWindowLimiter(2, 60)
    lim.check("ip"); lim.check("ip")
    with pytest.raises(HTTPException) as e:
        lim.check("ip")
    assert e.value.status_code == 429 and "Retry-After" in e.value.headers


def test_limitador_independiente_por_clave_y_reset():
    lim = SlidingWindowLimiter(1, 60)
    lim.check("a"); lim.check("b")
    lim.reset(); lim.check("a")


def test_config_falla_sin_secretos(monkeypatch):
    monkeypatch.delenv("AZA_SECRET_KEY")
    monkeypatch.setattr(config, "_parse_dotenv", lambda _ruta: {})   # ignora un .env real del desarrollador
    with pytest.raises(config.ConfigError, match="AZA_SECRET_KEY"):
        config.load_settings()


@pytest.mark.parametrize("clave,valor", [
    ("AZA_SECRET_KEY", "corta"), ("AZA_SECRET_KEY", "dev-secret-key" + "x" * 30),
    ("AZA_CAPTURE_API_KEY", "dev-capture-key"),
])
def test_config_rechaza_secretos_debiles(monkeypatch, clave, valor):
    monkeypatch.setenv(clave, valor)
    with pytest.raises(config.ConfigError):
        config.load_settings()


def test_config_entero_invalido(monkeypatch):
    monkeypatch.setenv("AZA_ALARM_THRESHOLD", "abc")
    with pytest.raises(config.ConfigError):
        config.load_settings()


def test_config_cors_nunca_comodin(monkeypatch):
    monkeypatch.setenv("AZA_CORS_ORIGINS", "*,http://a.cl")
    assert config.load_settings().cors_origins == ["http://a.cl"]


def test_dotenv_se_lee(tmp_path, monkeypatch):
    archivo = tmp_path / ".env"
    archivo.write_text("# comentario\nAZA_ALARM_THRESHOLD=7\nBASURA\nOTRA='x'\n", encoding="utf-8")
    assert config._parse_dotenv(archivo) == {"AZA_ALARM_THRESHOLD": "7", "OTRA": "x"}
    assert config._parse_dotenv(tmp_path / "noexiste") == {}
