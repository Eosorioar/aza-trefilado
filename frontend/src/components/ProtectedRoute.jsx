import { Navigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { HOME_BY_ROLE } from "../utils/format";

/** Redirige a /login sin sesión y al inicio del rol si el rol no está permitido. */
export default function ProtectedRoute({ allowedRoles, children }) {
  const { auth } = useAuth();
  if (!auth) return <Navigate to="/login" replace />;
  if (allowedRoles && !allowedRoles.includes(auth.rol)) {
    return <Navigate to={HOME_BY_ROLE[auth.rol] || "/login"} replace />;
  }
  return children;
}
