# Endpoints da API

Base local: `http://localhost:8000/api`

## Leituras

### `GET /health`

Usado pelo health check do Compose. Retorna `{"status": "ok"}`.

### `GET /leaders`

Lista somente funcionários que têm alguém abaixo deles na hierarquia.

### `GET /questions`

Retorna as seis perguntas, seus pesos e a ordem usada na tela.

### `GET /leaders/{leader_id}/team`

Recebe `cycle` na query string, no formato de semana ISO. A resposta contém os
subordinados diretos e indiretos, a avaliação que prevalece no ciclo e a
indicação de quem ainda pode ser avaliado pelo líder atual.

Exemplo:

```http
GET /api/leaders/4/team?cycle=2026-W33
```

### `GET /evaluations/{evaluation_id}`

Recebe `viewer_id` na query string. O backend só retorna a avaliação quando o
visualizador é um líder do funcionário avaliado.

### `GET /employees/{employee_id}/evaluations`

Também exige `viewer_id`. Retorna uma avaliação efetiva por ciclo, da mais
recente para a mais antiga.

## Envio de avaliação

### `POST /evaluations`

```json
{
  "evaluator_id": 4,
  "evaluatee_id": 8,
  "cycle": "2026-W33",
  "responses": [
    { "question_id": 1, "score": 3 },
    { "question_id": 2, "score": 3 },
    { "question_id": 3, "score": 4 },
    { "question_id": 4, "score": 3 },
    { "question_id": 5, "score": 4 },
    { "question_id": 6, "score": 3 }
  ]
}
```

O retorno é `201` com a avaliação completa. Casos esperados de erro:

- `403` quando o avaliado não está abaixo do avaliador
- `409` quando já existe um envio desse líder para a pessoa no mesmo ciclo
- `422` para ciclo, notas ou conjunto de respostas inválido

Os erros usam o formato `{"detail": "mensagem"}`.

## Swagger

Com a API rodando:

- `http://localhost:8000/docs`
