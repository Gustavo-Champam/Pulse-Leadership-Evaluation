"use client";

import { useMemo, useState } from "react";
import {
  formatCyclePeriod,
  initials,
  type TeamMember,
  type TeamResponse,
} from "../lib/evaluations";

type RelationshipFilter = "Todos" | "Direto" | "Indireto";

type EvaluationListProps = {
  cycle: string;
  team: TeamResponse | null;
  loading: boolean;
  onStartEvaluation: (member: TeamMember) => void;
  onShowEvaluation: (member: TeamMember, evaluationId?: number | null) => void;
};

const filters: RelationshipFilter[] = ["Todos", "Direto", "Indireto"];

export function EvaluationList({
  cycle,
  team,
  loading,
  onStartEvaluation,
  onShowEvaluation,
}: EvaluationListProps) {
  const [filter, setFilter] = useState<RelationshipFilter>("Todos");
  const [search, setSearch] = useState("");

  const members = useMemo(() => {
    const query = search.trim().toLocaleLowerCase("pt-BR");
    return (team?.members ?? []).filter((person) => {
      const matchesFilter =
        filter === "Todos" || person.relationship === filter;
      const matchesSearch =
        !query ||
        `${person.name} ${person.position_name}`
          .toLocaleLowerCase("pt-BR")
          .includes(query);
      return matchesFilter && matchesSearch;
    });
  }, [filter, search, team]);

  return (
    <>
      <section className="hero-card">
        <div>
          <span className="eyebrow accent">
            Semana de {formatCyclePeriod(cycle)}
          </span>
          <h1>Transforme feedback em crescimento.</h1>
          <p>
            Avalie as pessoas da sua hierarquia com critérios claros. Depois do
            envio, as respostas ficam protegidas contra alterações.
          </p>
        </div>
        <div
          className="progress-ring"
          aria-label={`${team?.completed_by_leader ?? 0} de ${team?.total ?? 0} avaliações concluídas`}
        >
          <strong>{team?.completed_by_leader ?? 0}</strong>
          <span>de {team?.total ?? 0}</span>
        </div>
      </section>

      <div className="section-heading team-heading">
        <div>
          <h2>Sua hierarquia</h2>
          <p>Diretos e indiretos disponíveis para a liderança selecionada.</p>
        </div>
        <div className="team-tools">
          <label className="search-box">
            <span aria-hidden="true">⌕</span>
            <input
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="Buscar pessoa"
              aria-label="Buscar pessoa"
            />
          </label>
          <div className="segmented" aria-label="Filtrar por relação">
            {filters.map((item) => (
              <button
                className={filter === item ? "selected" : ""}
                key={item}
                onClick={() => setFilter(item)}
                type="button"
              >
                {item}
              </button>
            ))}
          </div>
        </div>
      </div>

      {loading ? (
        <div className="loading-grid" aria-label="Carregando equipe">
          <span />
          <span />
          <span />
          <span />
        </div>
      ) : (
        <div className="employee-grid">
          {members.map((person) => (
            <article className="employee-card" key={person.id}>
              <div className={`avatar tone-${(person.id % 4) + 1}`}>
                {initials(person.name)}
              </div>
              <div className="employee-info">
                <span className="relation-tag">{person.relationship}</span>
                <h3>{person.name}</h3>
                <p>{person.position_name}</p>
              </div>
              {person.latest_evaluation_id && (
                <button
                  className="evaluation-badge"
                  onClick={() =>
                    onShowEvaluation(person, person.latest_evaluation_id)
                  }
                  type="button"
                >
                  <span>
                    Última avaliação · Nota{" "}
                    {person.latest_weighted_score?.toFixed(2).replace(".", ",")}
                  </span>
                  {person.latest_cycle} · por {person.latest_evaluator_name}
                </button>
              )}
              <button
                className={`primary-action ${!person.can_evaluate ? "complete" : ""}`}
                onClick={() =>
                  person.can_evaluate
                    ? onStartEvaluation(person)
                    : onShowEvaluation(person, person.effective_evaluation_id)
                }
                type="button"
              >
                {person.can_evaluate
                  ? person.effective_evaluation_id
                    ? "Avaliar também"
                    : "Iniciar avaliação"
                  : "Avaliação enviada"}
                <span aria-hidden="true">
                  {person.can_evaluate ? "→" : "✓"}
                </span>
              </button>
            </article>
          ))}
        </div>
      )}

      {!loading && members.length === 0 && (
        <div className="empty-state">
          <strong>Nenhuma pessoa encontrada.</strong>
          <span>Ajuste a busca ou o filtro selecionado.</span>
        </div>
      )}
    </>
  );
}
