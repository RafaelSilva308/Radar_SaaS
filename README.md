# 🚀 SaaS Radar — Automação de Pesquisa de Tendências → Notion

Pesquisa automaticamente dores, tendências e oportunidades de mercado no Reddit e Product Hunt,
analisa com Claude e salva tudo organizado no seu Notion.

---

## Resultado no Notion

Cada ideia de SaaS vira uma entrada no banco com:
- Nome, nicho, nível de demanda
- Problema que resolve (baseado em dados reais)
- Público-alvo, modelo de receita, concorrentes
- Sinal de validação (evidência real coletada)
- Sugestão de MVP
- Status (Nova ideia / Validando / Em desenvolvimento / Descartada)

---

## Configuração (5 minutos)

### 1. Instalar dependências

```bash
pip install anthropic requests python-dotenv schedule
```

### 2. Configurar variáveis de ambiente

```bash
cp .env.example .env
# Edite o .env com suas chaves
```

#### Chaves necessárias:

**Anthropic** (obrigatório)
→ https://console.anthropic.com/keys

**Notion** (obrigatório)
1. Acesse https://www.notion.so/my-integrations
2. Clique em "New integration"
3. Dê um nome (ex: "SaaS Radar") e salve
4. Copie o "Internal Integration Token" → `NOTION_TOKEN`
5. Abra a página do Notion onde quer criar o banco
6. Clique em `···` (canto superior direito) → "Add connections" → selecione sua integração
7. Copie o ID da página da URL → `NOTION_PARENT_PAGE_ID`

**Reddit** (opcional, mais dados)
1. Acesse https://www.reddit.com/prefs/apps
2. Clique em "create another app" → tipo "script"
3. Copie o client_id (abaixo do nome do app) e secret

**Product Hunt** (opcional)
→ https://www.producthunt.com/v2/oauth/applications

---

## Uso

### Rodar para um nicho específico

```bash
# Cria novo banco no Notion automaticamente
python saas_radar.py "freelancers de marketing"

# Usa banco existente
python saas_radar.py "pequenas clínicas" SEU_DATABASE_ID
```

### Rodar todos os nichos agora

```bash
python scheduler.py --now
```

### Agendar automático (toda segunda-feira às 8h)

```bash
python scheduler.py
```

### Cron job (Linux/Mac) — roda todo dia às 8h

```bash
crontab -e
# Adicione:
0 8 * * 1 cd /caminho/para/saas_radar && python scheduler.py --now
```

---

## Personalizar nichos

Edite a lista `NICHOS` no arquivo `scheduler.py`:

```python
NICHOS = [
    "freelancers e agências de marketing",
    "pequenas clínicas e consultórios",
    "criadores de conteúdo",
    # adicione os seus...
]
```

---

## Arquitetura

```
scheduler.py          ← agendador (cron ou manual)
    └── saas_radar.py ← pipeline principal
            ├── fetch_reddit_posts()      → coleta posts reais
            ├── fetch_producthunt_launches() → coleta produtos
            ├── analyze_with_claude()     → gera ideias com IA
            └── add_idea_to_notion()      → salva no Notion
```
