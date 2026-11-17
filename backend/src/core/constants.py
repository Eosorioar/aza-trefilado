"""Constantes compartidas (evita literales repetidos y errores de tipeo)."""

# Roles (RBAC)
ROL_OPERADOR = "Operador"
ROL_SUPERVISOR = "Supervisor"
ROL_GERENCIA = "Gerencia"
ROL_ADMIN = "Administrador"
ROLES_VALIDOS = (ROL_OPERADOR, ROL_SUPERVISOR, ROL_GERENCIA, ROL_ADMIN)
ROLES_ANALITICA = (ROL_SUPERVISOR, ROL_GERENCIA, ROL_ADMIN)

# Estados de inspección (idénticos al sistema real de AZA)
ESTADO_APROBADO = "APROBADO"
ESTADO_RECHAZADO = "RECHAZADO"
ESTADO_SIN_RECETA = "SIN RECETA"
ESTADOS_VALIDOS = (ESTADO_APROBADO, ESTADO_RECHAZADO, ESTADO_SIN_RECETA)

# Alarmas
TIPO_RECHAZOS_CONSECUTIVOS = "RECHAZOS_CONSECUTIVOS"

# Acciones de auditoría
ACC_LOGIN_OK = "login_ok"
ACC_LOGIN_FALLIDO = "login_fallido"
ACC_BLOQUEO = "cuenta_bloqueada"
ACC_CREAR = "crear"
ACC_EDITAR = "editar"
ACC_EXPORTAR = "exportar"
ACC_CAMBIO_PASSWORD = "cambio_clave"  # noqa: S105  # nosec B105
ACC_RECONOCER = "reconocer_alarma"

# Mensajes reutilizados
MSG_LOTE_NO_ENCONTRADO = "Lote no encontrado"
MSG_RECETA_NO_ENCONTRADA = "Receta no encontrada"
MSG_USUARIO_NO_ENCONTRADO = "Usuario no encontrado"
MSG_INSPECCION_NO_ENCONTRADA = "Inspección no encontrada"
MSG_ALARMA_NO_ENCONTRADA = "Alarma no encontrada"
MSG_LIMITES_INVALIDOS = "limite_min debe ser menor que limite_max"
MSG_CREDENCIALES = "Usuario o contraseña incorrectos"
MSG_RANGO_FECHAS = "La fecha de inicio no puede ser posterior a la de fin"
MSG_ULTIMO_ADMIN = "Debe existir al menos un administrador activo"

# Entidades de auditoría
ENT_USUARIO = "usuario"
ENT_RECETA = "receta"
ENT_LOTE = "lote"
ENT_ALARMA = "alarma"
ENT_CONFIG = "configuracion_alarma"
ENT_INSPECCION = "inspeccion"

# Formato real de carpeta de captura: Trigger_NNNN_YYYYMMDD_HHMMSS
PATRON_CARPETA = r"^Trigger_(\d{4,6})_(\d{8})_(\d{6})$"
