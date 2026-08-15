"use client";

import type { FormEventHandler } from "react";
import {
  type EvaluationDetail,
  type EvaluationSummary,
  formatCyclePeriod,
  initials,
  type Question,
  scoreLabels,
  type TeamMember,
} from "../lib/evaluations";

export type DialogView = "form" | "detail" | "history";

type EvaluationDialogProps = {
  view: DialogView;
  member: TeamMember;
  cycle: string;
  questions: Question[];
  answers: Record<number, number>;
  confirming: boolean;
  submitting: boolean;
  weightedPreview: number;
  detail: EvaluationDetail | null;
  history: EvaluationSummary[];
  onAnswer: (questionId: number, score: number) => void;
  onClose: () => void;
  onSubmit: FormEventHandler<HTMLFormElement>;
  onOpenHistoryEvaluation: (evaluation: EvaluationSummary) => void;
};

export function EvaluationDialog({
  view,
  member,
  cycle,
  questions,
  answers,
  confirming,
  submitting,
  weightedPreview,
  detail,
  history,
  onAnswer,
  onClose,
  onSubmit,
  onOpenHistoryEvaluation,
}: EvaluationDialogProps) {
  return (
    <div className="modal-backdrop">
      <section
        className="dialog"
        role="dialog"
        aria-modal="true"
        aria-labelledby="dialog-title"
      >
        <header className="dialog-header">
          <div className={`avatar tone-${(member.id % 4) + 1}`}>
            {initials(member.name)}
          </div>
          <div>
            <span className="eyebrow">{member.relationship}</span>
            <h2 id="dialog-title">{member.name}</h2>
            <p>{member.position_name}</p>
          </div>
          <button
            className="close-button"
            onClick={onClose}
            type="button"
            aria-label="Fechar"
          >
            ×
          </button>
        </header>

        {view === "form" && (
          <form onSubmit={onSubmit} className="evaluation-form">
            <div className="form-intro">
              <strong>Avaliação de {formatCyclePeriod(cycle)}</strong>
              <span>Escala de 1 a 4 · todas as respostas são obrigatórias</span>
            </div>

            {questions.map((question, index) => (
              <fieldset key={question.id}>
                <legend>
                  <span>{String(index + 1).padStart(2, "0")}</span>
                  <strong>{question.text}</strong>
                  <small>Peso {question.weight}%</small>
                </legend>
                <div className="score-options">
                  {[1, 2, 3, 4].map((score) => (
                    <label
                      key={score}
                      className={
                        answers[question.id] === score ? "checked" : ""
                      }
                    >
                      <input
                        type="radio"
                        name={`question-${question.id}`}
                        value={score}
                        checked={answers[question.id] === score}
                        onChange={() => onAnswer(question.id, score)}
                      />
                      <strong>{score}</strong>
                      <span>{scoreLabels[score]}</span>
                    </label>
                  ))}
                </div>
              </fieldset>
            ))}

            <footer className="form-footer">
              <div>
                <span>Nota ponderada</span>
                <strong>
                  {weightedPreview
                    ? weightedPreview.toFixed(2).replace(".", ",")
                    : "—"}
                </strong>
              </div>
              {confirming && (
                <p>
                  <strong>Confirme o envio.</strong> As respostas não poderão
                  ser alteradas.
                </p>
              )}
              <button
                className={confirming ? "danger-confirm" : "submit-button"}
                disabled={submitting}
                type="submit"
              >
                {submitting
                  ? "Enviando…"
                  : confirming
                    ? "Enviar definitivamente"
                    : "Revisar e continuar"}
              </button>
            </footer>
          </form>
        )}

        {view === "detail" && (
          <div className="detail-view">
            {!detail ? (
              <div className="dialog-loading">Carregando respostas…</div>
            ) : (
              <>
                <div className="score-summary">
                  <div>
                    <span>Nota ponderada</span>
                    <strong>
                      {detail.weighted_score.toFixed(2).replace(".", ",")}
                    </strong>
                    <small>de 4,00</small>
                  </div>
                  <p>
                    Avaliação enviada por{" "}
                    <strong>{detail.evaluator_name}</strong>
                    <br />
                    em {new Date(detail.submitted_at).toLocaleString("pt-BR")}
                  </p>
                </div>
                <div className="response-list">
                  {detail.responses.map((response, index) => (
                    <article key={response.question_id}>
                      <span>{String(index + 1).padStart(2, "0")}</span>
                      <div>
                        <strong>{response.question}</strong>
                        <small>Peso {response.weight}%</small>
                      </div>
                      <b>{response.score}</b>
                      <em>{scoreLabels[response.score]}</em>
                    </article>
                  ))}
                </div>
                <div className="immutable-note">
                  <span aria-hidden="true">◇</span>
                  <p>
                    <strong>Registro protegido</strong>
                    Esta avaliação foi enviada e não pode mais ser alterada.
                  </p>
                </div>
              </>
            )}
          </div>
        )}

        {view === "history" && (
          <div className="history-dialog">
            <p>
              A avaliação efetiva de cada ciclo considera a maior hierarquia
              entre os envios existentes.
            </p>
            {history.length === 0 ? (
              <div className="empty-state">
                <strong>Nenhuma avaliação encontrada.</strong>
                <span>O histórico aparecerá após o primeiro envio.</span>
              </div>
            ) : (
              history.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => onOpenHistoryEvaluation(item)}
                >
                  <span>
                    <strong>{item.cycle}</strong>
                    <small>
                      {formatCyclePeriod(item.cycle)} · {item.evaluator_name}
                    </small>
                  </span>
                  <b>{item.weighted_score.toFixed(2).replace(".", ",")}</b>
                  <span aria-hidden="true">→</span>
                </button>
              ))
            )}
          </div>
        )}
      </section>
    </div>
  );
}
