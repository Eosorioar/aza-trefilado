import { useState } from "react";
import api from "../services/api";
import { Modal, Field, Alert } from "./ui";
import { mensajeError } from "../utils/format";

/** Reconocer una alarma deja registro de usuario, hora y comentario opcional. */
export default function ReconocerModal({ alarma, onClose, onHecho }) {
  const [comentario, setComentario] = useState("");
  const [error, setError] = useState("");
  const [enviando, setEnviando] = useState(false);

  async function confirmar(e) {
    e.preventDefault();
    setEnviando(true);
    try {
      await api.patch(`/alarmas/${alarma.id_alarma}/reconocer`, { comentario: comentario || null });
      onHecho();
    } catch (err) {
      setError(mensajeError(err));
      setEnviando(false);
    }
  }

  return (
    <Modal title="Reconocer alarma" onClose={onClose}>
      <p>{alarma.descripcion}</p>
      <form onSubmit={confirmar}>
        <Alert>{error}</Alert>
        <Field label="Comentario (opcional)" id="comentario" hint="Máximo 300 caracteres">
          <textarea id="comentario" rows={3} maxLength={300} value={comentario} onChange={(e) => setComentario(e.target.value)} />
        </Field>
        <button type="submit" className="btn btn--primary" disabled={enviando}>Confirmar reconocimiento</button>
      </form>
    </Modal>
  );
}
