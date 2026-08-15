"use client";

import { initials, type Leader } from "../lib/evaluations";

export type PageTab = "evaluations" | "history";

type SidebarProps = {
  leader?: Leader;
  activeTab: PageTab;
  onTabChange: (tab: PageTab) => void;
};

export function Sidebar({ leader, activeTab, onTabChange }: SidebarProps) {
  return (
    <aside className="sidebar">
      <div className="brand">
        <span className="brand-mark">P</span>
        <span>Pulse</span>
      </div>

      <nav aria-label="Navegação principal">
        <button
          className={`nav-item ${activeTab === "evaluations" ? "active" : ""}`}
          onClick={() => onTabChange("evaluations")}
          type="button"
        >
          <span aria-hidden="true">◎</span> Avaliações
        </button>
        <button
          className={`nav-item ${activeTab === "history" ? "active" : ""}`}
          onClick={() => onTabChange("history")}
          type="button"
        >
          <span aria-hidden="true">◷</span> Histórico
        </button>
      </nav>

      {leader && (
        <div className="sidebar-profile">
          <span className="avatar avatar-light">{initials(leader.name)}</span>
          <div>
            <strong>{leader.name}</strong>
            <span>{leader.position_name}</span>
          </div>
        </div>
      )}
    </aside>
  );
}
