import { useEffect, useState } from "react";
import { apiFetch } from "../auth";
import "./Sidebar.css";

type Item = { id: string; title: string };

type Props = {
  activeId: string | null;
  refreshKey: number;         // change après chaque message envoyé
  onSelect: (id: string) => void;
  onNew: () => void;
};

export default function Sidebar({ activeId, refreshKey, onSelect, onNew }: Props) {
  const [items, setItems] = useState<Item[]>([]);
  const [error, setError] = useState(false);
  const [open, setOpen] = useState(() => window.innerWidth > 700);

  useEffect(() => {
    apiFetch("/api/conversations")
      .then((r) => (r.ok ? r.json() : Promise.reject()))
      .then((data: Item[]) => { setItems(data); setError(false); })
      .catch(() => setError(true));
  }, [refreshKey]);

  if (!open) {
    return <button className="sidebar-toggle" onClick={() => setOpen(true)} aria-label="Ouvrir l’historique">☰</button>;
  }

  return (
    <aside className="sidebar">
      <div className="sidebar-top">
        <button className="sidebar-new" onClick={onNew}>+ Nouvelle conversation</button>
        <button className="sidebar-close" onClick={() => setOpen(false)} aria-label="Fermer">×</button>
      </div>
      {error && <p className="sidebar-info">Historique indisponible.</p>}
      {!error && items.length === 0 && <p className="sidebar-info">Aucune conversation.</p>}
      <ul>
        {items.map((c) => (
          <li key={c.id}>
            <button className={c.id === activeId ? "active" : ""} onClick={() => onSelect(c.id)}>
              {c.title}
            </button>
          </li>
        ))}
      </ul>
    </aside>
  );
}