"use client";

import {
  type FormEvent,
  useCallback,
  useEffect,
  useMemo,
  useState,
} from "react";
import {
  EvaluationDialog,
  type DialogView,
} from "./components/EvaluationDialog";
import { EvaluationHistory } from "./components/EvaluationHistory";
import { EvaluationList } from "./components/EvaluationList";
import { type PageTab, Sidebar } from "./components/Sidebar";
import {
  currentIsoWeek,
  type EvaluationDetail,
  type EvaluationSummary,
  type Leader,
  type Question,
  requestApi,
  type TeamMember,
  type TeamResponse,
} from "./lib/evaluations";

export function EvaluationApp() {
  const [leaders, setLeaders] = useState<Leader[]>([]);
  const [questions, setQuestions] = useState<Question[]>([]);
  const [leaderId, setLeaderId] = useState(0);
  const [cycle, setCycle] = useState(currentIsoWeek);
  const [team, setTeam] = useState<TeamResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [tab, setTab] = useState<PageTab>("evaluations");
  const [member, setMember] = useState<TeamMember | null>(null);
  const [dialog, setDialog] = useState<DialogView | null>(null);
  const [detail, setDetail] = useState<EvaluationDetail | null>(null);
  const [history, setHistory] = useState<EvaluationSummary[]>([]);
  const [answers, setAnswers] = useState<Record<number, number>>({});
  const [confirming, setConfirming] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [notice, setNotice] = useState("");

  useEffect(() => {
    Promise.all([
      requestApi<Leader[]>("/leaders"),
      requestApi<Question[]>("/questions"),
    ])
      .then(([leaderData, questionData]) => {
        setLeaders(leaderData);
        setQuestions(questionData);

        const savedLeaderId = Number(localStorage.getItem("pulse.leaderId"));
        const initialLeaderId = leaderData.some(
          (leader) => leader.id === savedLeaderId,
        )
          ? savedLeaderId
          : (leaderData[0]?.id ?? 0);
        setLeaderId(initialLeaderId);
      })
      .catch((reason) => setError(reason.message))
      .finally(() => setLoading(false));
  }, []);

  const loadTeam = useCallback(async () => {
    if (!leaderId) return;

    setLoading(true);
    setError("");
    try {
      const data = await requestApi<TeamResponse>(
        `/leaders/${leaderId}/team?cycle=${cycle}`,
      );
      setTeam(data);
    } catch (reason) {
      setError(
        reason instanceof Error
          ? reason.message
          : "Falha ao carregar a equipe.",
      );
    } finally {
      setLoading(false);
    }
  }, [leaderId, cycle]);

  useEffect(() => {
    if (!leaderId) return;

    localStorage.setItem("pulse.leaderId", String(leaderId));
    const timer = window.setTimeout(() => void loadTeam(), 0);
    return () => window.clearTimeout(timer);
  }, [leaderId, loadTeam]);

  useEffect(() => {
    const closeOnEscape = (event: KeyboardEvent) => {
      if (event.key === "Escape") closeDialog();
    };
    window.addEventListener("keydown", closeOnEscape);
    return () => window.removeEventListener("keydown", closeOnEscape);
  }, []);

  const selectedLeader = leaders.find((leader) => leader.id === leaderId);
  const weightedPreview = useMemo(
    () =>
      questions.reduce(
        (total, question) =>
          total + (answers[question.id] ?? 0) * question.weight,
        0,
      ) / 100,
    [answers, questions],
  );

  function closeDialog() {
    setDialog(null);
    setMember(null);
    setDetail(null);
    setHistory([]);
    setAnswers({});
    setConfirming(false);
  }

  function startEvaluation(person: TeamMember) {
    setMember(person);
    setAnswers({});
    setConfirming(false);
    setDialog("form");
  }

  function answerQuestion(questionId: number, score: number) {
    setAnswers((current) => ({ ...current, [questionId]: score }));
    setConfirming(false);
  }

  async function showEvaluation(
    person: TeamMember,
    evaluationId = person.effective_evaluation_id ??
      person.latest_evaluation_id,
  ) {
    if (!evaluationId) return;

    setMember(person);
    setDetail(null);
    setDialog("detail");
    try {
      setDetail(
        await requestApi<EvaluationDetail>(
          `/evaluations/${evaluationId}?viewer_id=${leaderId}`,
        ),
      );
    } catch (reason) {
      setError(
        reason instanceof Error
          ? reason.message
          : "Falha ao abrir a avaliação.",
      );
      closeDialog();
    }
  }

  async function showHistory(person: TeamMember) {
    setMember(person);
    setHistory([]);
    setDialog("history");
    try {
      setHistory(
        await requestApi<EvaluationSummary[]>(
          `/employees/${person.id}/evaluations?viewer_id=${leaderId}`,
        ),
      );
    } catch (reason) {
      setError(
        reason instanceof Error
          ? reason.message
          : "Falha ao abrir o histórico.",
      );
      closeDialog();
    }
  }

  async function openHistoryEvaluation(item: EvaluationSummary) {
    if (!member) return;

    setDialog("detail");
    setDetail(null);
    try {
      setDetail(
        await requestApi<EvaluationDetail>(
          `/evaluations/${item.id}?viewer_id=${leaderId}`,
        ),
      );
    } catch (reason) {
      setError(
        reason instanceof Error
          ? reason.message
          : "Falha ao abrir a avaliação.",
      );
      closeDialog();
    }
  }

  async function submitEvaluation(event: FormEvent) {
    event.preventDefault();
    if (!member || !leaderId) return;

    if (Object.keys(answers).length !== questions.length) {
      setError("Responda todas as perguntas antes de continuar.");
      return;
    }
    if (!confirming) {
      setConfirming(true);
      return;
    }

    setSubmitting(true);
    setError("");
    try {
      const created = await requestApi<EvaluationDetail>("/evaluations", {
        method: "POST",
        body: JSON.stringify({
          evaluator_id: leaderId,
          evaluatee_id: member.id,
          cycle,
          responses: questions.map((question) => ({
            question_id: question.id,
            score: answers[question.id],
          })),
        }),
      });
      setDetail(created);
      setDialog("detail");
      setNotice(`Avaliação de ${member.name} enviada com sucesso.`);
      window.setTimeout(() => setNotice(""), 4500);
      await loadTeam();
    } catch (reason) {
      setError(
        reason instanceof Error
          ? reason.message
          : "Falha ao enviar a avaliação.",
      );
      setConfirming(false);
    } finally {
      setSubmitting(false);
    }
  }

  if (!loading && error && leaders.length === 0) {
    return (
      <main className="connection-state">
        <span className="brand-mark">P</span>
        <h1>Não foi possível conectar à API.</h1>
        <p>{error}</p>
        <button type="button" onClick={() => window.location.reload()}>
          Tentar novamente
        </button>
      </main>
    );
  }

  return (
    <main className="app-shell">
      <Sidebar leader={selectedLeader} activeTab={tab} onTabChange={setTab} />

      <section className="workspace">
        <header className="topbar">
          <label className="cycle-control">
            <span className="eyebrow">Ciclo de avaliação</span>
            <input
              type="week"
              value={cycle}
              onChange={(event) => setCycle(event.target.value)}
              aria-label="Semana da avaliação"
            />
          </label>
          <label className="leader-switcher">
            <span>Visualizar como</span>
            <select
              value={leaderId}
              onChange={(event) => setLeaderId(Number(event.target.value))}
              aria-label="Selecionar liderança"
            >
              {leaders.map((leader) => (
                <option key={leader.id} value={leader.id}>
                  {leader.name}
                </option>
              ))}
            </select>
          </label>
        </header>

        <div className="content">
          {tab === "evaluations" ? (
            <EvaluationList
              cycle={cycle}
              team={team}
              loading={loading}
              onStartEvaluation={startEvaluation}
              onShowEvaluation={(person, evaluationId) =>
                void showEvaluation(person, evaluationId)
              }
            />
          ) : (
            <EvaluationHistory
              team={team}
              onShowHistory={(person) => void showHistory(person)}
            />
          )}
        </div>
      </section>

      {notice && (
        <div className="toast" role="status">
          ✓ {notice}
        </div>
      )}
      {error && leaders.length > 0 && (
        <button
          className="error-toast"
          type="button"
          onClick={() => setError("")}
          aria-label="Fechar erro"
        >
          {error} <span>×</span>
        </button>
      )}

      {dialog && member && (
        <EvaluationDialog
          view={dialog}
          member={member}
          cycle={cycle}
          questions={questions}
          answers={answers}
          confirming={confirming}
          submitting={submitting}
          weightedPreview={weightedPreview}
          detail={detail}
          history={history}
          onAnswer={answerQuestion}
          onClose={closeDialog}
          onSubmit={submitEvaluation}
          onOpenHistoryEvaluation={(item) => void openHistoryEvaluation(item)}
        />
      )}
    </main>
  );
}
