# Radar SaaS — Documentação Completa

## O que é este projeto

Automação que pesquisa tendências de mercado, dores e oportunidades de negócio em duas frentes:

1. **Radar de Nichos** — pesquisa oportunidades de SaaS em nichos nacionais (Reddit, Product Hunt + análise com Gemini)
2. **Radar Local** — identifica negócios físicos na sua região que precisam de landing page, micro-SaaS ou automação

Tudo salvo automaticamente no Notion, organizado por demanda, monetização e status.

---

## Arquitetura

```
scheduler.py              ← agendador (cron ou manual)
    ├── run_research()    ← pipeline de nichos nacionais
    └── run_local_research() ← pipeline de oportunidades locais
            │
            └── saas_radar.py
                    ├── fetch_reddit_posts()          → coleta posts do Reddit
                    ├── fetch_producthunt_launches()  → coleta produtos do Product Hunt
                    ├── analyze_with_claude()         → análise de nichos com Gemini
                    ├── analyze_local_opportunities() → análise local com Gemini
                    └── add_*_to_notion()             → salva no Notion
```

---

## Stack utilizada

| Tecnologia | Uso |
|---|---|
| Python 3.14 | Linguagem principal |
| Google Gemini 2.5 Flash | Análise de mercado e geração de ideias |
| Notion API | Banco de dados de oportunidades |
| Reddit API | Coleta de dados de tendências (opcional) |
| Product Hunt API | Coleta de lançamentos (opcional) |
| `schedule` lib | Agendamento automático |

---

## Configuração

### 1. Instalar dependências

```bash
pip install anthropic requests python-dotenv schedule google-genai
```

### 2. Criar o arquivo `.env`

Copie `.env.example` para `.env` e preencha:

```env
# Google Gemini — https://aistudio.google.com/apikey
GEMINI_API_KEY=AIza...

# Notion — https://www.notion.so/my-integrations
NOTION_TOKEN=secret_...
NOTION_DATABASE_ID=d7e6928869ef44c1a4e806e94b86a2c6

# Agendamento (8h | daily | weekly)
SCHEDULE_INTERVAL=weekly

# Opcionais
REDDIT_CLIENT_ID=
REDDIT_SECRET=
PRODUCTHUNT_TOKEN=
```

### 3. Conectar integração ao Notion

- Abrir a página "🛰️ Radar SaaS" no Notion
- Clicar `···` → **Connect to** → selecionar a integração **"SaaS Radar"**

---

## Como usar

### Testar um nicho específico

```bash
python saas_radar.py "pequenas clínicas médicas" d7e6928869ef44c1a4e806e94b86a2c6
```

### Testar o Radar Local

```python
from saas_radar import run_local_research
run_local_research("Valparaíso de Goiás - GO", database_id="d7e6928869ef44c1a4e806e94b86a2c6")
```

### Rodar tudo agora (nichos + local)

```bash
python scheduler.py --now
```

### Agendar automático

```bash
python scheduler.py --interval 8h      # a cada 8 horas
python scheduler.py --interval daily   # todo dia às 8h
python scheduler.py --interval weekly  # toda segunda às 8h
```

---

## Notion — Banco de dados

**Database ID:** `d7e6928869ef44c1a4e806e94b86a2c6`
**Página principal:** 🛰️ Radar SaaS

| Coluna | Tipo | Descrição |
|---|---|---|
| Nome | Título | Nome da oportunidade ou SaaS |
| Status | Select | Nova / Em análise / Validada / Descartada |
| Demanda | Select | Alta / Média / Baixa |
| Concorrência | Select | Inexistente / Baixa / Média / Alta |
| Mercado-alvo | Multi-select | Tags e região (ex: Local, Valparaíso) |
| Monetização | Texto | Modelo de receita / preço estimado |
| Fontes | Texto | Origem dos dados ou cidade (Radar Local) |
| Notas | Texto | Problema, público-alvo, MVP, quick win |
| Data da pesquisa | Data | Data de geração |

Entradas do **Radar Local** têm prefixo `[LOCAL]` no nome e tags de cidade no Mercado-alvo.

---

## Nichos configurados

Edite a lista `NICHOS` em `scheduler.py`:

```python
NICHOS = [
    "freelancers e agências de marketing",
    "pequenas clínicas e consultórios médicos",
    "criadores de conteúdo e influenciadores",
    "desenvolvedores indie e solopreneurs",
    "e-commerce e dropshipping",
]
```

## Regiões do Radar Local

Edite a lista `REGIOES` em `scheduler.py`:

```python
REGIOES = [
    "Valparaíso de Goiás - GO",
    "Brasília - DF",
    "Entorno do DF (Luziânia, Novo Gama, Cidade Ocidental - GO)",
]
```

---

## Categorias analisadas no Radar Local

Definidas em `CATEGORIAS_LOCAIS` no `saas_radar.py`:

- Salões de beleza e barbearias
- Restaurantes, lanchonetes e marmitarias
- Academias e estúdios fitness
- Clínicas, consultórios e laboratórios
- Lojas de roupa, calçados e acessórios
- Oficinas mecânicas e auto centers
- Escolas, cursos e reforço escolar
- Imobiliárias e corretores de imóveis
- Petshops e clínicas veterinárias
- Contabilidades e escritórios de advocacia

---

## Modelo de IA

Usa **Google Gemini 2.5 Flash** via `google-genai` SDK.

- **Gratuito** no tier do Google AI Studio (1.500 req/dia)
- Chave em: https://aistudio.google.com/apikey
- Para trocar o modelo, altere `model="gemini-2.5-flash"` em `saas_radar.py`

---

## Repositório

**GitHub:** https://github.com/RafaelSilva308/Radar_SaaS
