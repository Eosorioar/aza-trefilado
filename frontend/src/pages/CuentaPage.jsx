/** Cambio de contraseña propio (política NIST SP 800-63B validada en el servidor). */
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import api from "../services/api";
import { useAuth } from "../context/AuthContext";
import { Alert, Field, PageHeader } from "../components/ui";
import { evaluarPassword, mensajeError } from "../utils/format";

/** Cambio de contraseña propio (UC-03), con indicador de fortaleza orientativo. */
export default function CuentaPage() {
  const { auth, logout } = useAuth();
  const navigate = useNavigate();
  const [actual, setActual] = useState("");
  const [nueva, setNueva] = useState("");
  const [repetir, setRepetir] = useState("");
  const [error, setError] = useState("");
  const fuerza = evaluarPassword(nueva);

  async function enviar(e) {
    e.preventDefault();
    setError("");
    if (nueva !== repetir) return setError("Las contraseñas nuevas no coinciden.");
    try {
      await api.post("/auth/cambiar-password", { password_actual: actual, password_nueva: nueva });
      logout();
      void navigate("/login", { replace: true });
    } catch (err) {
      setError(mensajeError(err));
    }
  }

  return (
    <>
      <PageHeader title="Mi cuenta" subtitle={`${auth?.username} · ${auth?.rol}`} />
      <form className="card" style={{ maxWidth: 480 }} onSubmit={enviar}>
        <h2>Cambiar contraseña</h2>
        <Alert>{error}</Alert>
        <Field label="Contraseña actual" id="pw-actual"><input id="pw-actual" type="password" autoComplete="current-password" value={actual} onChange={(e) => setActual(e.target.value)} required /></Field>
        <Field label="Contraseña nueva" id="pw-nueva" hint="Mínimo 8 caracteres. Evite contraseñas comunes o con su usuario; una frase larga es mejor.">
          <input id="pw-nueva" type="password" autoComplete="new-password" value={nueva} onChange={(e) => setNueva(e.target.value)} required />
        </Field>
        <div className="password-meter" aria-hidden="true"><span className={`l${fuerza.nivel}`} style={{ width: `${(fuerza.nivel / 3) * 100}%` }} /></div>
        <p className="muted" aria-live="polite">{fuerza.texto}</p>
        <Field label="Repetir contraseña nueva" id="pw-repetir"><input id="pw-repetir" type="password" autoComplete="new-password" value={repetir} onChange={(e) => setRepetir(e.target.value)} required /></Field>
        <button type="submit" className="btn btn--primary">Guardar contraseña</button>
        <p className="muted">Al cambiarla se cerrarán todas las sesiones abiertas.</p>
      </form>
    </>
  );
}
