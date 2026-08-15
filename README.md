# Pulse — Leadership Evaluation

O **Pulse** é um sistema de avaliação semanal de liderança desenvolvido para tornar o acompanhamento de desempenho mais simples, consistente e alinhado à estrutura organizacional.

A plataforma permite que uma liderança avalie qualquer pessoa abaixo dela na hierarquia, incluindo subordinados diretos e indiretos. Após o envio, a avaliação é considerada definitiva e fica bloqueada para edição ou exclusão.

O objetivo do projeto é centralizar as avaliações, aplicar as regras de negócio no backend e manter um histórico confiável de desempenho ao longo dos ciclos semanais.

---

## ✨ Principais funcionalidades

- Avaliações organizadas por **ciclos semanais ISO**.
- Lideranças podem avaliar colaboradores abaixo delas na hierarquia.
- Suporte a **subordinados diretos e indiretos**.
- Seis critérios de avaliação, com notas de **1 a 4**.
- Cálculo automático da nota final com base nos pesos das perguntas.
- Histórico de avaliações por colaborador.
- Exibição da última avaliação mesmo ao consultar um ciclo diferente.
- Bloqueio de avaliações após o envio.
- Proteção contra avaliações duplicadas no mesmo ciclo.
- Priorização da avaliação realizada pela liderança mais alta quando houver mais de uma avaliação no ciclo.
- Validação de permissões e regras de negócio no backend.

---

## 🛠️ Stack

### Frontend

- Next.js
- React
- TypeScript
- CSS

### Backend

- Python 3.12
- FastAPI
- Pydantic

### Banco de dados

- SQLite

### Testes

- Pytest
- Node.js Test Runner

### Ambiente local

- Docker
- Docker Compose

---

## 🚀 Executando com Docker

Com o Docker Desktop em execução, rode o seguinte comando na raiz do projeto:

```bash
docker compose up --build
```

Depois que os serviços forem iniciados:

- Aplicação: `http://localhost:3000`
- Swagger / documentação da API: `http://localhost:8000/docs`

O Docker Compose conecta o frontend e a API por meio da rede:

```text
pulse_network
```

O banco SQLite é armazenado no volume:

```text
pulse_data
```

Dessa forma, os dados permanecem disponíveis mesmo após reiniciar ou recriar os contêineres.

---

## 💻 Executando sem Docker

Para executar o projeto diretamente na máquina, é necessário ter instalado:

- Node.js `22.13+`
- npm
- Python `3.10+`

### 1. Configurando a API

Acesse a pasta `backend`:

```bash
cd backend
```

Crie um ambiente virtual:

```bash
python -m venv .venv
```

### Windows

Ative o ambiente virtual:

```powershell
.venv\Scripts\Activate.ps1
```

Instale as dependências e inicie a API:

```powershell
pip install -r requirements-dev.txt
uvicorn app.main:app --reload --port 8000
```

### macOS ou Linux

Ative o ambiente virtual:

```bash
source .venv/bin/activate
```

Instale as dependências e inicie a API:

```bash
pip install -r requirements-dev.txt
uvicorn app.main:app --reload --port 8000
```

---

### 2. Configurando o frontend

Em outro terminal, volte para a raiz do projeto e execute:

```bash
npm ci
npm run dev
```

O frontend ficará disponível em:

```text
http://localhost:3000
```

---

## ⚙️ Configuração

O Pulse não depende de integrações externas nem exige chaves de API.

Para desenvolvimento local, os valores padrão já são suficientes.

Caso seja necessário alterar URLs ou o caminho do banco de dados, copie o arquivo:

```text
.env.example
```

para:

```text
.env.local
```

E ajuste as variáveis conforme necessário:

```env
NEXT_PUBLIC_API_URL=http://localhost:8000/api
NEXT_PUBLIC_APP_URL=http://localhost:3000
PULSE_DB_PATH=backend/data/pulse.db
```

> O arquivo `.env.local` está incluído no `.gitignore` e não deve ser versionado.

---

## 🏗️ Arquitetura

```mermaid
flowchart LR
    browser["Browser"] --> web["Next.js"]
    web --> api["FastAPI"]
    api --> service["Regras de negócio"]
    service --> sqlite[("SQLite")]
```

A aplicação segue uma separação clara de responsabilidades.

O **React/Next.js** é responsável pela experiência de usuário e pelo consumo da API REST.

O **backend em FastAPI** concentra as regras de negócio, incluindo:

- permissões de acesso;
- validação da hierarquia;
- cálculo das notas;
- prevenção de avaliações duplicadas;
- bloqueio de avaliações já enviadas.

A camada de serviço acessa o SQLite utilizando queries parametrizadas.

Para identificar colaboradores abaixo de uma determinada liderança, incluindo níveis indiretos da estrutura organizacional, a aplicação utiliza **CTEs recursivas**.

---

## 📡 API

| Método | Rota                                                      | Descrição                                           |
| ------ | --------------------------------------------------------- | --------------------------------------------------- |
| `GET`  | `/api/health`                                             | Verifica a saúde da API                             |
| `GET`  | `/api/leaders`                                            | Lista as lideranças disponíveis                     |
| `GET`  | `/api/questions`                                          | Retorna as perguntas e seus respectivos pesos       |
| `GET`  | `/api/leaders/{leader_id}/team?cycle=YYYY-Www`            | Retorna a equipe disponível para avaliação no ciclo |
| `POST` | `/api/evaluations`                                        | Envia uma nova avaliação                            |
| `GET`  | `/api/evaluations/{evaluation_id}?viewer_id={id}`         | Consulta uma avaliação                              |
| `GET`  | `/api/employees/{employee_id}/evaluations?viewer_id={id}` | Retorna o histórico de avaliações de um colaborador |

Exemplos de payloads, parâmetros e respostas podem ser encontrados em:

[`docs/API.md`](docs/API.md)

A documentação interativa da API também fica disponível pelo Swagger em:

```text
http://localhost:8000/docs
```

---

## 📋 Regras de negócio

### Ciclos de avaliação

Cada ciclo representa uma semana ISO e utiliza o formato:

```text
YYYY-Www
```

Exemplo:

```text
2026-W32
```

### Hierarquia

Uma liderança pode avaliar ou consultar apenas colaboradores posicionados abaixo dela na hierarquia.

Isso inclui tanto:

- subordinados diretos;
- quanto subordinados indiretos.

### Avaliação por ciclo

Cada líder pode avaliar o mesmo colaborador apenas **uma vez por ciclo**.

### Notas

A avaliação possui seis perguntas.

Cada uma aceita apenas valores inteiros entre:

```text
1 e 4
```

### Cálculo da nota final

A nota final é calculada utilizando os pesos definidos para cada pergunta:

```text
nota_final = soma(nota × peso) / 100
```

### Múltiplas avaliações

Um colaborador pode receber avaliações de diferentes níveis de liderança dentro do mesmo ciclo.

Quando isso acontece, a avaliação realizada pela **liderança mais alta na hierarquia prevalece**.

### Imutabilidade

Após o envio, uma avaliação é considerada definitiva.

Ela não pode ser:

- editada;
- reenviada;
- apagada.

Essa regra garante a integridade do histórico de avaliações.

---

## 🧪 Testes e qualidade

O projeto possui verificações de qualidade tanto no frontend quanto no backend.

Para executá-las individualmente:

```bash
npm run lint
npm run format
npm run build
npm run test:render
npm run test:backend
```

Para executar o fluxo completo:

```bash
npm test
```

Esse comando executa o build da aplicação e as duas suítes de testes.

---

## 📁 Estrutura do projeto

```text
.
├── app/              # Frontend da aplicação
├── backend/
│   ├── app/          # API e regras de negócio
│   └── tests/        # Testes da API
├── docs/             # Documentação complementar
├── public/           # Imagens e ícones
└── ...
```

---

## 🔐 Princípios do projeto

Algumas decisões foram tomadas para manter o Pulse simples, previsível e confiável:

**Regras importantes ficam no backend.**
O frontend não é responsável por determinar quem pode avaliar quem ou por validar regras críticas.

**Avaliações enviadas são imutáveis.**
Isso preserva a consistência e a confiabilidade do histórico.

**A hierarquia é tratada de forma recursiva.**
Assim, o sistema suporta diferentes níveis organizacionais sem limitar as avaliações apenas aos subordinados diretos.

**O ambiente local deve ser simples de reproduzir.**
Por isso, o projeto pode ser iniciado por completo utilizando Docker Compose, sem necessidade de serviços externos.

---

## Pulse

Uma aplicação simples para transformar avaliações semanais de liderança em um processo estruturado, rastreável e confiável.
