# Extrator de pedidos com saída estruturada

Transforma mensagens informais de clientes (estilo WhatsApp) em **pedidos estruturados e validados**, usando LLM (Gemini) com saída em JSON garantida por schema.

```
"oi sou o Gui, quero 2 coxinha e 1 refri gelado pra amanhã 15h, pode entregar"
```
```json
{
  "itens": [
    { "produto": "coxinha", "quantidade": 2, "observacao": null },
    { "produto": "refri", "quantidade": 1, "observacao": "gelado" }
  ],
  "forma_entrega": "entrega",
  "data": "2026-12-21",
  "hora": "15:00",
  "nome_cliente": "Gui"
}
```

## Por que este projeto

LLMs devolvem texto livre, e sistemas precisam de dados confiáveis. Este projeto mostra como colocar um LLM dentro de um sistema de forma segura: **schema + validação + retry + testes**.

## Como funciona

```
texto do cliente
      │
      ▼
 monta instrução (inclui a data de hoje) ──► Gemini (JSON no formato do schema)
      │                                           │
      │            ┌──────────────────────────────┘
      ▼            ▼
 valida com Pydantic ── ok ──► Pedido
      │
      └─ erro ──► reenvia ao modelo com a mensagem do erro (até 3 tentativas)
```

## Decisões de engenharia

- **Schema como contrato (Pydantic):** o mesmo schema orienta o modelo e valida a resposta. Dado fora das regras (quantidade ≤ 0, hora `25:00`, pedido sem itens) é rejeitado.
- **Retry com feedback:** quando a validação falha, o modelo recebe a resposta errada e o erro, e corrige.
- **Dois níveis de retry:** erros de infraestrutura (503, 429) usam backoff exponencial; erros de validação usam o retry com feedback. Erros 4xx não são repetidos.
- **Data de hoje no prompt:** sem ela, "amanhã" não vira data.
- **Campos ausentes viram `null`:** o modelo é instruído a não inventar informação.
- **Defesa contra prompt injection:** a mensagem do cliente vai delimitada e tratada como dado, não como instrução.
- **Injeção de dependência:** o extrator recebe o "gerador" como parâmetro, então os testes rodam sem internet e sem custo.
- **Limites na API:** texto de até 1000 caracteres; erros do serviço de IA viram `502` sem vazar detalhes internos.

## Como rodar

```bash
python -m venv .venv
.venv\Scripts\activate          # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # Windows: copy .env.example .env  (e preencha a chave)
```

Pela linha de comando:
```bash
python -m extrator "quero 2 coxinha e 1 refri pra amanhã 15h"
```

Como API:
```bash
uvicorn extrator.api:app --reload
# Swagger em http://127.0.0.1:8000/docs
curl -X POST http://127.0.0.1:8000/extrair -H "Content-Type: application/json" \
     -d '{"texto": "quero 2 coxinha pra entregar amanhã 15h"}'
```

## Testes

```bash
pytest
```
Os testes usam um gerador falso, então não consomem a API do Gemini.

## Limitações conhecidas e próximos passos

- Mensagens que não são pedido (ex.: "oi, tudo bem?") esgotam as tentativas e retornam `422`; dá para detectar isso antes, com um campo de intenção.
- A data de "hoje" usa o relógio do servidor; em produção, fixar o fuso `America/Bahia`.
- Falta um conjunto de avaliação (evals) com mensagens reais para medir a taxa de acerto por modelo.

## Stack

Python · Pydantic · Google Gemini (`google-genai`) · FastAPI · pytest
