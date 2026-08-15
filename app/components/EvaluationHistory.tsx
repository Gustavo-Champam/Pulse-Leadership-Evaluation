"use client";

import {
  initials,
  type TeamMember,
  type TeamResponse,
} from "../lib/evaluations";

type EvaluationHistoryProps = {
  team: TeamResponse | null;
  onShowHistory: (member: TeamMember) => void;
};

export function EvaluationHistory({
  team,
  onShowHistory,
}: EvaluationHistoryProps) {
  return (
    <section className="history-page">
      <span className="eyebrow accent">Evolução da equipe</span>
      <h1>Histórico de avaliações</h1>
      <p>
        Consulte a avaliação efetiva de cada semana. Quando há mais de uma,
        prevalece a realizada pela liderança de maior nível hierárquico.
      </p>
      <div className="history-team-list">
        {(team?.members ?? []).map((person) => (
          <button
            key={person.id}
            type="button"
            onClick={() => onShowHistory(person)}
          >
            <span className={`avatar tone-${(person.id % 4) + 1}`}>
              {initials(person.name)}
            </span>
            <span>
              <strong>{person.name}</strong>
              <small>{person.position_name}</small>
              <small>
                {person.latest_cycle
                  ? `Última avaliação: ${person.latest_cycle}`
                  : "Sem avaliações registradas"}
              </small>
            </span>
            <span className="history-score">
              {person.latest_weighted_score !== null
                ? person.latest_weighted_score.toFixed(2).replace(".", ",")
                : "—"}
            </span>
            <span aria-hidden="true">→</span>
          </button>
        ))}
      </div>
    </section>
  );
}
