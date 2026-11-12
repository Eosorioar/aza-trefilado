import { useState } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { Alert, Field } from "../components/ui";
import { HOME_BY_ROLE, mensajeError } from "../utils/format";

/** Pantalla de ingreso (UC-01): valida las credenciales y envía al usuario a su inicio. */
export default function LoginPage() {
  const { auth, login } = useAuth();
  const navigate = useNavigate();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [enviando, setEnviando] = useState(false);

  if (auth) return <Navigate to={HOME_BY_ROLE[auth.rol] || "/"} replace />;

  async function enviar(e) {
    e.preventDefault();
    setError("");
    setEnviando(true);
    try {
      const rol = await login(username.trim(), password);
      void navigate(HOME_BY_ROLE[rol] || "/", { replace: true });
    } catch (err) {
      setError(mensajeError(err, "No se pudo iniciar sesión."));
    } finally {
      setEnviando(false);
    }
  }

  return (
    <main className="login">
      <form className="login__card" onSubmit={enviar} noValidate>
        <h1>Monitoreo y Trazabilidad del Trefilado</h1>
        <p className="muted">Aceros AZA · Robotic Systems Chile</p>
        <Alert>{error}</Alert>
        <Field label="Usuario" id="username">
          <input id="username" autoComplete="username" value={username} onChange={(e) => setUsername(e.target.value)} required />
        </Field>
        <Field label="Contraseña" id="password">
          <input id="password" type="password" autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} required />
        </Field>
        <button type="submit" className="btn btn--primary" style={{ width: "100%" }} disabled={enviando || !username || !password}>
          {enviando ? "Ingresando…" : "Ingresar"}
        </button>
      </form>
    </main>
  );
}
