export type Leader = {
  id: number;
  name: string;
  email: string;
  position_name: string;
  descendant_count: number;
};

export type Question = {
  id: number;
  text: string;
  weight: number;
  display_order: number;
};

export type TeamMember = {
  id: number;
  name: string;
  email: string;
  position_name: string;
  depth: number;
  relationship: "Direto" | "Indireto";
  own_evaluation_id: number | null;
  effective_evaluation_id: number | null;
  effective_evaluator_name: string | null;
  effective_weighted_score: number | null;
  latest_evaluation_id: number | null;
  latest_evaluator_name: string | null;
  latest_weighted_score: number | null;
  latest_cycle: string | null;
  can_evaluate: boolean;
};

export type TeamResponse = {
  leader: Leader;
  cycle: string;
  total: number;
  completed_by_leader: number;
  members: TeamMember[];
};

export type EvaluationDetail = {
  id: number;
  evaluator_id: number;
  evaluator_name: string;
  evaluatee_id: number;
  evaluatee_name: string;
  cycle: string;
  weighted_score: number;
  submitted_at: string;
  responses: Array<{
    question_id: number;
    question: string;
    weight: number;
    score: number;
  }>;
};

export type EvaluationSummary = {
  id: number;
  evaluator_id: number;
  evaluator_name: string;
  cycle: string;
  weighted_score: number;
  submitted_at: string;
};

export const scoreLabels = [
  "",
  "A desenvolver",
  "Em evolução",
  "Consistente",
  "Referência",
];

function apiBaseUrl() {
  if (process.env.NEXT_PUBLIC_API_URL) {
    return process.env.NEXT_PUBLIC_API_URL;
  }

  if (
    typeof window !== "undefined" &&
    ["localhost", "127.0.0.1"].includes(window.location.hostname)
  ) {
    return "http://localhost:8000/api";
  }

  return "/api";
}

export async function requestApi<T>(
  path: string,
  init?: RequestInit,
): Promise<T> {
  const response = await fetch(`${apiBaseUrl()}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...init?.headers,
    },
  });
  const body = await response.json().catch(() => ({}));

  if (!response.ok) {
    throw new Error(body.detail || "Não foi possível concluir a solicitação.");
  }

  return body as T;
}

export function currentIsoWeek() {
  const today = new Date();
  const utcDate = new Date(
    Date.UTC(today.getFullYear(), today.getMonth(), today.getDate()),
  );
  const weekday = utcDate.getUTCDay() || 7;
  utcDate.setUTCDate(utcDate.getUTCDate() + 4 - weekday);

  const yearStart = new Date(Date.UTC(utcDate.getUTCFullYear(), 0, 1));
  const elapsedDays =
    (utcDate.getTime() - yearStart.getTime()) / 86_400_000 + 1;
  const week = Math.ceil(elapsedDays / 7);

  return `${utcDate.getUTCFullYear()}-W${String(week).padStart(2, "0")}`;
}

export function formatCyclePeriod(cycle: string) {
  const match = /^(\d{4})-W(\d{2})$/.exec(cycle);
  if (!match) return cycle;

  const year = Number(match[1]);
  const week = Number(match[2]);
  const januaryFourth = new Date(Date.UTC(year, 0, 4));
  const monday = new Date(januaryFourth);
  monday.setUTCDate(
    januaryFourth.getUTCDate() -
      (januaryFourth.getUTCDay() || 7) +
      1 +
      (week - 1) * 7,
  );

  const sunday = new Date(monday);
  sunday.setUTCDate(monday.getUTCDate() + 6);

  const formatter = new Intl.DateTimeFormat("pt-BR", {
    day: "2-digit",
    month: "short",
    timeZone: "UTC",
  });
  return `${formatter.format(monday)} a ${formatter.format(sunday)}`;
}

export function initials(name: string) {
  return name
    .split(" ")
    .slice(0, 2)
    .map((part) => part[0])
    .join("");
}
