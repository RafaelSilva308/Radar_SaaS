# Contexto do Projeto — SaaS Radar

## O que foi feito até aqui

### Objetivo
Criar uma automação que pesquisa tendências, dores e necessidades de mercado (Reddit, YouTube, Google Trends, Product Hunt etc.), analisa com Claude e salva as oportunidades de SaaS automaticamente no Notion.

---

## Arquivos do projeto

O projeto já tem 4 arquivos prontos (extraídos de um ZIP):

| Arquivo | Função |
|---|---|
| `saas_radar.py` | Pipeline principal: coleta → analisa → salva no Notion |
| `scheduler.py` | Agendador: roda para múltiplos nichos, suporta cron |
| `.env.example` | Template das variáveis de ambiente |
| `README.md` | Documentação completa |

### Arquitetura
```
scheduler.py          ← agendador (cron ou manual)
    └── saas_radar.py ← pipeline principal
            ├── fetch_reddit_posts()         → coleta posts reais do Reddit
            ├── fetch_producthunt_launches() → coleta produtos do Product Hunt
            ├── analyze_with_claude()        → gera ideias com Claude API
            └── add_idea_to_notion()         → salva no Notion via API
```

---

## Notion já configurado

O banco de dados no Notion **já foi criado** via MCP nesta conversa.

| Item | Valor |
|---|---|
| Página principal | 🛰️ Radar SaaS |
| Página ID | `35f75a3d-fa68-81b5-bf67-e13bf7d20585` |
| Banco de dados | 💡 Oportunidades |
| **Database ID** | `d7e6928869ef44c1a4e806e94b86a2c6` |

### Colunas do banco
- **Nome** (título), **Status** (Nova / Em análise / Validada / Descartada)
- **Demanda** (Alta / Média / Baixa)
- **Concorrência** (Inexistente / Baixa / Média / Alta)
- **Esforço técnico** (Baixo / Médio / Alto)
- **Mercado-alvo** (multi-select: Brasil, Global, B2B, B2C, PMEs, Criadores)
- **Monetização**, **Fontes**, **Data da pesquisa**, **Notas**

---

## Próximos passos — o que falta fazer

### 1. Instalar dependências
```bash
pip install anthropic requests python-dotenv schedule
```

### 2. Criar o arquivo `.env`
Copiar `.env.example` para `.env` e preencher:

```env
# Obrigatórios
ANTHROPIC_API_KEY=sk-ant-...
NOTION_TOKEN=secret_...
NOTION_DATABASE_ID=d7e6928869ef44c1a4e806e94b86a2c6

# Opcionais (mais fontes de dados)
REDDIT_CLIENT_ID=
REDDIT_SECRET=
PRODUCTHUNT_TOKEN=
```

#### Onde pegar cada chave:
- **Anthropic API Key** → https://console.anthropic.com/keys
- **Notion Integration Token** → https://www.notion.so/my-integrations
  - Criar nova integração chamada "SaaS Radar"
  - Copiar o token `secret_...`
  - **Importante:** Na página "🛰️ Radar SaaS" no Notion → `···` → "Connect to" → selecionar a integração
- **Reddit** (opcional) → https://www.reddit.com/prefs/apps → criar app do tipo "script"
- **Product Hunt** (opcional) → https://www.producthunt.com/v2/oauth/applications

### 3. Testar rodando para um nicho
```bash
# Usando o banco já existente
python saas_radar.py "pequenas clínicas médicas" d7e6928869ef44c1a4e806e94b86a2c6
```

### 4. Rodar todos os nichos de uma vez
```bash
python scheduler.py --now
```

### 5. Agendar automático (toda segunda-feira às 8h)
```bash
python scheduler.py
```

Ou via cron:
```bash
crontab -e
# Adicionar:
0 8 * * 1 cd /caminho/para/saas_radar && python scheduler.py --now
```

---

## Nichos pré-configurados no scheduler.py
```python
NICHOS = [
    "freelancers e agências de marketing",
    "pequenas clínicas e consultórios médicos",
    "criadores de conteúdo e influenciadores",
    "desenvolvedores indie e solopreneurs",
    "e-commerce e dropshipping",
]
```

---

## Observações importantes
- O script usa `claude-opus-4-5` para análise — pode trocar para `claude-sonnet-4-6` para economizar créditos
- Sem Reddit/Product Hunt configurados, o Claude ainda gera ideias mas sem dados reais de validação
- O banco do Notion já existe — **não precisa criar de novo**, só passar o `NOTION_DATABASE_ID` no `.env`
