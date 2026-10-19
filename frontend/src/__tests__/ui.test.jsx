import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { EstadoBadge, KpiCard, Pagination, Modal, AlarmBanner, Alert, EmptyState, PageHeader, Field } from "../components/ui";
import Gauge from "../components/Gauge";

describe("componentes de interfaz", () => {
  it("EstadoBadge usa la clase del estado (verde solo aprobado)", () => {
    const { rerender } = render(<EstadoBadge estado="APROBADO" />);
    expect(screen.getByText("APROBADO")).toHaveClass("badge--aprobado");
    rerender(<EstadoBadge estado="SIN RECETA" />);
    expect(screen.getByText("SIN RECETA")).toHaveClass("badge--sin-receta");
    rerender(<EstadoBadge estado="RECHAZADO" />);
    expect(screen.getByText("RECHAZADO")).toHaveClass("badge--rechazado");
  });
  it("KpiCard muestra valor, etiqueta y pista", () => {
    render(<KpiCard label="Aprobadas" value={80} hint="87%" tone="ok" />);
    expect(screen.getByText("80")).toBeInTheDocument();
    expect(screen.getByText("87%")).toBeInTheDocument();
  });
  it("Alert no renderiza sin mensaje y usa role=alert en error", () => {
    const { container, rerender } = render(<Alert>{""}</Alert>);
    expect(container).toBeEmptyDOMElement();
    rerender(<Alert>Falló</Alert>);
    expect(screen.getByRole("alert")).toHaveTextContent("Falló");
  });
  it("EmptyState, PageHeader y Field", () => {
    render(<><EmptyState /><PageHeader title="T" subtitle="S"><button>A</button></PageHeader><Field label="Nombre" id="n" hint="ayuda"><input id="n" /></Field></>);
    expect(screen.getByText("Sin datos para mostrar.")).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "T" })).toBeInTheDocument();
    expect(screen.getByLabelText("Nombre")).toBeInTheDocument();
    expect(screen.getByText("ayuda")).toBeInTheDocument();
  });
  it("Pagination deshabilita límites y avisa el cambio", async () => {
    const onChange = vi.fn();
    const { rerender } = render(<Pagination offset={0} limit={20} count={20} onChange={onChange} />);
    expect(screen.getByRole("button", { name: /Anterior/ })).toBeDisabled();
    await userEvent.click(screen.getByRole("button", { name: /Siguiente/ }));
    expect(onChange).toHaveBeenCalledWith(20);
    rerender(<Pagination offset={20} limit={20} count={5} onChange={onChange} />);
    expect(screen.getByRole("button", { name: /Siguiente/ })).toBeDisabled();
    await userEvent.click(screen.getByRole("button", { name: /Anterior/ }));
    expect(onChange).toHaveBeenLastCalledWith(0);
  });
  it("Modal es accesible y se cierra con Escape y con el botón", async () => {
    const onClose = vi.fn();
    render(<Modal title="Detalle" onClose={onClose}>contenido</Modal>);
    expect(screen.getByRole("dialog", { name: "Detalle" })).toBeInTheDocument();
    await userEvent.keyboard("{Escape}");
    expect(onClose).toHaveBeenCalledTimes(1);
    await userEvent.click(screen.getByRole("button", { name: "Cerrar" }));
    expect(onClose).toHaveBeenCalledTimes(2);
  });
  it("AlarmBanner lista alarmas y permite reconocer", async () => {
    const onReconocer = vi.fn();
    const alarmas = [{ id_alarma: 1, descripcion: "3 rechazos", fecha_hora: "2026-10-14T08:00:00" }];
    const { rerender, container } = render(<AlarmBanner alarmas={alarmas} onReconocer={onReconocer} />);
    expect(screen.getByRole("alert")).toHaveTextContent("1 alarma pendiente");
    await userEvent.click(screen.getByRole("button", { name: "Reconocer" }));
    expect(onReconocer).toHaveBeenCalledWith(alarmas[0]);
    rerender(<AlarmBanner alarmas={alarmas} puedeReconocer={false} onReconocer={onReconocer} />);
    expect(screen.queryByRole("button", { name: "Reconocer" })).toBeNull();
    rerender(<AlarmBanner alarmas={[]} />);
    expect(container).toBeEmptyDOMElement();
  });
  it("Gauge expone el ángulo como texto alternativo", () => {
    render(<Gauge angulo={45} />);
    expect(screen.getByRole("img")).toHaveAttribute("aria-label", "Ángulo de salida 45.0 grados");
  });
});
