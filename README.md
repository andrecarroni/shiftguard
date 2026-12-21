# ShiftGuard

A constraint-aware workforce scheduler with an interactive browser UI and a typed REST API. Designed around a realistic but **synthetic** hospital staffing problem; no employer or patient data is included.

## Run locally

```sh
python -m venv .venv
# Activate the virtual environment for your operating system.
pip install -r requirements.txt
uvicorn shiftguard.api:app --port 8080
```

Open http://localhost:8080. Edit the example plan, import a JSON file, compute assignments and export the result. Interactive OpenAPI documentation is at `/docs`. Alternatively run `docker build -t shiftguard . && docker run --rm -p 8080:8080 shiftguard`.

## Architecture and decisions

- Pydantic validates IDs, aware timestamps, request bounds and intervals.
- A pure scheduling engine computes eligible workers, then searches feasible assignments using branch-and-bound under a configurable node budget. Indistinguishable slots are searched once per combination.
- Objective: maximize covered slots, then minimize sum of squared assigned minutes (workload balancing).
- Enforces skills, availability, minimum rest, overlapping shifts and maximum total minutes across the submitted planning horizon.
- Reports unfilled slots instead of violating constraints. The result distinguishes a proven optimum from a budget-limited incumbent.
- FastAPI exposes the solver and serves a dependency-free, responsive interface. No persistent data or external service is needed.

```mermaid
flowchart LR
    A[JSON or UI] --> B[Validation]
    B --> C[Candidate filtering]
    C --> D[Bounded search]
    D --> E[Coverage, gaps and workloads]
```

## API
`POST /api/v1/plan` accepts the schema in [example](examples/plan.json).

```sh
curl -H 'Content-Type: application/json' --data-binary @examples/plan.json http://localhost:8080/api/v1/plan
python -m unittest discover -s tests -v
```

## Limitations / security
This is a portfolio demonstrator, not a certified HR system. Maximum minutes apply to the submitted horizon rather than rolling weeks. Supply prior/next shifts when evaluating real rest rules; manual review is necessary. The endpoint is not authenticated: run locally or add authenticated access, rate limits, HTTPS and operational audit controls before exposing it to other users. Do not use real health data.

## Português

Planejador de plantões com interface web, API REST e algoritmo de otimização. Distribui profissionais por competência, afastamentos, descanso e limite de horas; informa lacunas e a prova de otimalidade. Os dados de demonstração são completamente fictícios.

Para executar, instale as dependências e inicie o comando Uvicorn descrito acima. A página permite editar/importar JSON, calcular a escala e exportar o resultado. Os testes verificam a validação, a cobertura e as restrições. Não é um sistema hospitalar de produção.

## Development transparency

This is an AI-assisted portfolio project. The source, algorithm, tests and limitations are available for review and learning. GitHub Actions is configured; local test results do not imply a successful remote workflow run.
