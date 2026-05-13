"""
SaaS Radar — Automação de pesquisa de tendências → Notion
Fontes: Reddit, Product Hunt, Google Trends (via SerpAPI opcional)
"""

import os
import sys
import json
import time
import requests
from datetime import datetime
from dotenv import load_dotenv
from google import genai

sys.stdout.reconfigure(encoding="utf-8")

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
NOTION_TOKEN = os.getenv("NOTION_TOKEN")
NOTION_DATABASE_ID = os.getenv("NOTION_DATABASE_ID")
REDDIT_CLIENT_ID = os.getenv("REDDIT_CLIENT_ID")
REDDIT_SECRET = os.getenv("REDDIT_SECRET")
PRODUCTHUNT_TOKEN = os.getenv("PRODUCTHUNT_TOKEN")  # opcional

NOTION_HEADERS = {
    "Authorization": f"Bearer {NOTION_TOKEN}",
    "Content-Type": "application/json",
    "Notion-Version": "2022-06-28",
}

gemini_client = genai.Client(api_key=GEMINI_API_KEY)


# ─── COLETA DE DADOS ──────────────────────────────────────────────────────────

def get_reddit_token():
    auth = requests.auth.HTTPBasicAuth(REDDIT_CLIENT_ID, REDDIT_SECRET)
    data = {"grant_type": "client_credentials"}
    headers = {"User-Agent": "SaaSRadar/1.0"}
    r = requests.post("https://www.reddit.com/api/v1/access_token",
                      auth=auth, data=data, headers=headers)
    return r.json().get("access_token")


def fetch_reddit_posts(niche: str, limit: int = 30) -> list[dict]:
    """Busca posts relevantes no Reddit sobre dores e necessidades."""
    if not REDDIT_CLIENT_ID:
        print("  [Reddit] Credenciais não configuradas, pulando...")
        return []

    try:
        token = get_reddit_token()
        headers = {
            "Authorization": f"bearer {token}",
            "User-Agent": "SaaSRadar/1.0"
        }

        subreddits = [
            "entrepreneur", "SaaS", "startups", "smallbusiness",
            "productivity", "nocode", "webdev", "freelance"
        ]

        posts = []
        queries = [
            f"{niche} problem",
            f"{niche} tools recommendations",
            f"I hate when {niche}",
            f"need software {niche}",
            f"{niche} workflow automation"
        ]

        for query in queries[:3]:
            url = f"https://oauth.reddit.com/search"
            params = {
                "q": query,
                "sort": "relevance",
                "t": "year",
                "limit": 10,
                "restrict_sr": False
            }
            r = requests.get(url, headers=headers, params=params)
            if r.status_code == 200:
                for post in r.json()["data"]["children"]:
                    d = post["data"]
                    if d.get("score", 0) > 10:
                        posts.append({
                            "title": d.get("title", ""),
                            "text": d.get("selftext", "")[:500],
                            "score": d.get("score", 0),
                            "comments": d.get("num_comments", 0),
                            "subreddit": d.get("subreddit", ""),
                            "url": f"https://reddit.com{d.get('permalink', '')}"
                        })
            time.sleep(0.5)

        posts.sort(key=lambda x: x["score"], reverse=True)
        return posts[:limit]

    except Exception as e:
        print(f"  [Reddit] Erro: {e}")
        return []


def fetch_producthunt_launches(niche: str) -> list[dict]:
    """Busca lançamentos recentes no Product Hunt via GraphQL."""
    if not PRODUCTHUNT_TOKEN:
        print("  [Product Hunt] Token não configurado, pulando...")
        return []

    query = """
    {
      posts(first: 20, order: VOTES) {
        edges {
          node {
            name
            tagline
            description
            votesCount
            commentsCount
            website
            topics { edges { node { name } } }
          }
        }
      }
    }
    """
    try:
        r = requests.post(
            "https://api.producthunt.com/v2/api/graphql",
            json={"query": query},
            headers={
                "Authorization": f"Bearer {PRODUCTHUNT_TOKEN}",
                "Content-Type": "application/json"
            }
        )
        products = []
        for edge in r.json()["data"]["posts"]["edges"]:
            p = edge["node"]
            topics = [t["node"]["name"] for t in p.get("topics", {}).get("edges", [])]
            if niche.lower() in " ".join(topics).lower() or \
               niche.lower() in (p.get("description") or "").lower():
                products.append({
                    "name": p["name"],
                    "tagline": p["tagline"],
                    "votes": p["votesCount"],
                    "website": p.get("website", "")
                })
        return products[:15]
    except Exception as e:
        print(f"  [Product Hunt] Erro: {e}")
        return []


# ─── ANÁLISE COM GEMINI ───────────────────────────────────────────────────────

def analyze_with_claude(niche: str, reddit_posts: list, ph_products: list) -> list[dict]:
    """Envia os dados coletados para o Gemini analisar e gerar ideias de SaaS."""

    reddit_text = "\n".join([
        f"- [{p['score']} upvotes] r/{p['subreddit']}: {p['title']} | {p['text'][:200]}"
        for p in reddit_posts[:20]
    ]) or "Nenhum dado coletado."

    ph_text = "\n".join([
        f"- {p['name']} ({p['votes']} votos): {p['tagline']}"
        for p in ph_products
    ]) or "Nenhum dado coletado."

    prompt = f"""Você é um analista especialista em oportunidades de mercado para SaaS.

Analise o nicho: "{niche}"

=== REDDIT (posts e discussões coletados) ===
{reddit_text}

=== PRODUCT HUNT (produtos recentes lançados) ===
{ph_text}

Se houver dados acima, use-os como base. Se não houver dados, use seu conhecimento de mercado para identificar dores reais e lacunas no nicho.

Identifique 4-6 oportunidades concretas de SaaS para esse nicho.

Retorne APENAS um JSON válido, sem markdown, sem texto extra:
{{
  "ideas": [
    {{
      "name": "Nome do SaaS (curto e descritivo)",
      "problem": "Qual dor exata resolve (baseado nos dados acima)",
      "target_audience": "Para quem é (específico)",
      "demand_level": "Alta" ou "Média" ou "Emergente",
      "revenue_model": "Como monetizar (ex: SaaS mensal $29-99/mês)",
      "competitors": "Concorrentes existentes ou gaps no mercado",
      "validation_signal": "Evidência específica dos dados coletados que valida a demanda",
      "mvp_suggestion": "O que construir primeiro para validar",
      "tags": ["tag1", "tag2", "tag3"]
    }}
  ],
  "market_summary": "Resumo em 2-3 frases das maiores oportunidades encontradas",
  "hot_keywords": ["keyword1", "keyword2", "keyword3", "keyword4", "keyword5"]
}}"""

    response = gemini_client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt
    )
    text = response.text.strip()
    text = text.replace("```json", "").replace("```", "").strip()
    return json.loads(text)


# ─── NOTION ───────────────────────────────────────────────────────────────────

def create_notion_database(parent_page_id: str) -> str:
    """Cria o banco de dados no Notion se não existir."""
    payload = {
        "parent": {"type": "page_id", "page_id": parent_page_id},
        "title": [{"type": "text", "text": {"content": "🚀 SaaS Radar — Oportunidades"}}],
        "properties": {
            "Nome do SaaS": {"title": {}},
            "Nicho": {"select": {}},
            "Demanda": {
                "select": {
                    "options": [
                        {"name": "Alta", "color": "green"},
                        {"name": "Média", "color": "yellow"},
                        {"name": "Emergente", "color": "blue"},
                    ]
                }
            },
            "Problema que Resolve": {"rich_text": {}},
            "Público-alvo": {"rich_text": {}},
            "Modelo de Receita": {"rich_text": {}},
            "Concorrentes": {"rich_text": {}},
            "Sinal de Validação": {"rich_text": {}},
            "Sugestão de MVP": {"rich_text": {}},
            "Tags": {"multi_select": {}},
            "Data de Análise": {"date": {}},
            "Status": {
                "select": {
                    "options": [
                        {"name": "Nova ideia", "color": "gray"},
                        {"name": "Validando", "color": "yellow"},
                        {"name": "Em desenvolvimento", "color": "blue"},
                        {"name": "Descartada", "color": "red"},
                    ]
                }
            },
        }
    }

    r = requests.post("https://api.notion.com/v1/databases",
                      headers=NOTION_HEADERS, json=payload)
    if r.status_code == 200:
        db_id = r.json()["id"]
        print(f"  ✅ Banco de dados criado: {db_id}")
        return db_id
    else:
        raise Exception(f"Erro ao criar banco: {r.status_code} — {r.text}")


def add_idea_to_notion(database_id: str, idea: dict, niche: str):
    """Adiciona uma ideia de SaaS como página no banco de dados do Notion."""

    demand_map = {"Alta": "Alta", "Média": "Média", "Emergente": "Baixa"}
    demand = demand_map.get(idea.get("demand_level", "Média"), "Média")

    notas = "\n\n".join(filter(None, [
        f"Nicho: {niche}",
        f"Problema: {idea.get('problem', '')}",
        f"Público-alvo: {idea.get('target_audience', '')}",
        f"Concorrentes: {idea.get('competitors', '')}",
        f"MVP sugerido: {idea.get('mvp_suggestion', '')}",
    ]))[:2000]

    tags = [{"name": tag} for tag in idea.get("tags", [])]

    payload = {
        "parent": {"database_id": database_id},
        "properties": {
            "Nome": {
                "title": [{"text": {"content": idea["name"]}}]
            },
            "Demanda": {
                "select": {"name": demand}
            },
            "Monetização": {
                "rich_text": [{"text": {"content": idea.get("revenue_model", "")[:2000]}}]
            },
            "Fontes": {
                "rich_text": [{"text": {"content": idea.get("validation_signal", "")[:2000]}}]
            },
            "Notas": {
                "rich_text": [{"text": {"content": notas}}]
            },
            "Mercado-alvo": {"multi_select": tags},
            "Data da pesquisa": {
                "date": {"start": datetime.now().strftime("%Y-%m-%d")}
            },
            "Status": {
                "select": {"name": "Nova"}
            }
        }
    }

    r = requests.post("https://api.notion.com/v1/pages",
                      headers=NOTION_HEADERS, json=payload)
    if r.status_code == 200:
        print(f"  ✅ Adicionado: {idea['name']}")
    else:
        print(f"  ❌ Erro ao adicionar {idea['name']}: {r.status_code} — {r.text[:200]}")


def add_summary_page(database_id: str, niche: str, summary: str, keywords: list):
    """Adiciona uma página de sumário da análise."""
    payload = {
        "parent": {"database_id": database_id},
        "properties": {
            "Nome": {
                "title": [{"text": {"content": f"Sumario — {niche} ({datetime.now().strftime('%d/%m/%Y')})"}}]
            },
            "Demanda": {"select": {"name": "Alta"}},
            "Notas": {
                "rich_text": [{"text": {"content": summary[:2000]}}]
            },
            "Mercado-alvo": {
                "multi_select": [{"name": kw[:100]} for kw in keywords[:5]]
            },
            "Data da pesquisa": {
                "date": {"start": datetime.now().strftime("%Y-%m-%d")}
            },
            "Status": {"select": {"name": "Nova"}}
        }
    }
    requests.post("https://api.notion.com/v1/pages",
                  headers=NOTION_HEADERS, json=payload)


# ─── RADAR LOCAL ─────────────────────────────────────────────────────────────

CATEGORIAS_LOCAIS = [
    "Salões de beleza e barbearias",
    "Restaurantes, lanchonetes e marmitarias",
    "Academias e estúdios fitness",
    "Clínicas, consultórios e laboratórios",
    "Lojas de roupa, calçados e acessórios",
    "Oficinas mecânicas e auto centers",
    "Escolas, cursos e reforço escolar",
    "Imobiliárias e corretores de imóveis",
    "Petshops e clínicas veterinárias",
    "Contabilidades e escritórios de advocacia",
]


def analyze_local_opportunities(city: str) -> dict:
    """Usa Gemini para identificar oportunidades digitais em negócios locais da região."""

    cats_text = "\n".join(f"- {c}" for c in CATEGORIAS_LOCAIS)

    prompt = f"""Você é um especialista em transformação digital para pequenos negócios no Brasil.

Analise oportunidades de serviços digitais para negócios locais em:
Cidade/Região: {city}

Categorias de negócios a analisar:
{cats_text}

Para cada categoria, identifique oportunidades reais onde o negócio:
- Não tem site ou tem presença digital fraca
- Depende de indicações e redes sociais informais
- Poderia se beneficiar de uma landing page, sistema de agendamento ou micro-SaaS simples

Gere 6-8 oportunidades concretas e acionáveis.

Retorne APENAS um JSON válido, sem markdown, sem texto extra:
{{
  "opportunities": [
    {{
      "business_type": "Tipo de negócio (ex: Salão de beleza)",
      "digital_gap": "O que está faltando digitalmente",
      "solution_type": "Landing Page ou Micro-SaaS ou Sistema de Agendamento ou Automação",
      "solution_description": "O que construir especificamente (seja concreto)",
      "estimated_price": "Quanto cobrar (ex: R$ 800 landing page ou R$ 97/mês)",
      "market_size": "Estimativa de quantos negócios desse tipo existem na região",
      "revenue_potential": "Alta ou Média ou Baixa",
      "quick_win": true ou false,
      "tags": ["tag1", "tag2"]
    }}
  ],
  "city_summary": "Resumo das 3 maiores oportunidades digitais na região",
  "hot_segments": ["segmento1", "segmento2", "segmento3"]
}}"""

    response = gemini_client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt
    )
    text = response.text.strip()
    text = text.replace("```json", "").replace("```", "").strip()
    return json.loads(text)


def add_local_opportunity_to_notion(database_id: str, opp: dict, city: str):
    """Adiciona uma oportunidade local como página no banco de dados do Notion."""

    demand_map = {"Alta": "Alta", "Média": "Média", "Baixa": "Baixa"}
    demand = demand_map.get(opp.get("revenue_potential", "Média"), "Média")

    notas = "\n\n".join(filter(None, [
        f"Cidade: {city}",
        f"Tipo de negócio: {opp.get('business_type', '')}",
        f"Lacuna digital: {opp.get('digital_gap', '')}",
        f"Solução: {opp.get('solution_description', '')}",
        f"Preço estimado: {opp.get('estimated_price', '')}",
        f"Mercado local: {opp.get('market_size', '')}",
        f"Quick win: {'Sim' if opp.get('quick_win') else 'Nao'}",
    ]))[:2000]

    tags = [{"name": tag} for tag in opp.get("tags", [])]
    tags.append({"name": f"Local"})
    tags.append({"name": city.split("-")[0].strip()[:50]})

    nome = f"[LOCAL] {opp.get('business_type', '')} — {opp.get('solution_type', '')}"

    payload = {
        "parent": {"database_id": database_id},
        "properties": {
            "Nome": {
                "title": [{"text": {"content": nome[:255]}}]
            },
            "Demanda": {"select": {"name": demand}},
            "Monetização": {
                "rich_text": [{"text": {"content": opp.get("estimated_price", "")[:2000]}}]
            },
            "Fontes": {
                "rich_text": [{"text": {"content": f"Radar Local — {city}"}}]
            },
            "Notas": {
                "rich_text": [{"text": {"content": notas}}]
            },
            "Mercado-alvo": {"multi_select": tags},
            "Data da pesquisa": {
                "date": {"start": datetime.now().strftime("%Y-%m-%d")}
            },
            "Status": {"select": {"name": "Nova"}}
        }
    }

    r = requests.post("https://api.notion.com/v1/pages",
                      headers=NOTION_HEADERS, json=payload)
    if r.status_code == 200:
        print(f"  ✅ {opp.get('business_type')} — {opp.get('solution_type')}")
    else:
        print(f"  ❌ Erro: {r.status_code} — {r.text[:200]}")


def run_local_research(city: str, database_id: str = None, parent_page_id: str = None):
    """Pipeline de pesquisa de oportunidades digitais para negócios locais."""

    print(f"\n{'='*55}")
    print(f"📍 Radar Local — Analisando: '{city}'")
    print(f"{'='*55}")

    print("\n🧠 Analisando oportunidades com Gemini...")
    result = analyze_local_opportunities(city)
    opportunities = result.get("opportunities", [])
    summary = result.get("city_summary", "")
    segments = result.get("hot_segments", [])
    print(f"  {len(opportunities)} oportunidades identificadas")

    print("\n📝 Enviando para o Notion...")
    db_id = database_id
    if not db_id:
        if not parent_page_id:
            raise ValueError("Forneça database_id ou parent_page_id")
        db_id = create_notion_database(parent_page_id)

    for opp in opportunities:
        add_local_opportunity_to_notion(db_id, opp, city)
        time.sleep(0.3)

    print(f"\n✅ Concluído! {len(opportunities)} oportunidades salvas no Notion.")
    print(f"   Resumo: {summary}")
    print(f"   Segmentos quentes: {', '.join(segments)}")

    return {"database_id": db_id, "opportunities_count": len(opportunities)}


# ─── ORQUESTRADOR PRINCIPAL ───────────────────────────────────────────────────

def run_research(niche: str, database_id: str = None, parent_page_id: str = None):
    """
    Executa o pipeline completo de pesquisa para um nicho.

    Args:
        niche: Nicho ou público-alvo a pesquisar (ex: "freelancers de design")
        database_id: ID do banco Notion existente (ou None para criar novo)
        parent_page_id: ID da página pai para criar novo banco (se database_id=None)
    """
    print(f"\n{'='*55}")
    print(f"🔍 SaaS Radar — Analisando: '{niche}'")
    print(f"{'='*55}")

    # 1. Coleta de dados
    print("\n📡 Coletando dados...")
    reddit_posts = fetch_reddit_posts(niche)
    print(f"  Reddit: {len(reddit_posts)} posts encontrados")

    ph_products = fetch_producthunt_launches(niche)
    print(f"  Product Hunt: {len(ph_products)} produtos encontrados")

    # 2. Análise com Gemini
    print("\n🧠 Analisando com Gemini...")
    result = analyze_with_claude(niche, reddit_posts, ph_products)
    ideas = result.get("ideas", [])
    summary = result.get("market_summary", "")
    keywords = result.get("hot_keywords", [])
    print(f"  {len(ideas)} ideias geradas")

    # 3. Notion
    print("\n📝 Enviando para o Notion...")
    db_id = database_id
    if not db_id:
        if not parent_page_id:
            raise ValueError("Forneça database_id ou parent_page_id")
        db_id = create_notion_database(parent_page_id)

    add_summary_page(db_id, niche, summary, keywords)
    for idea in ideas:
        add_idea_to_notion(db_id, idea, niche)
        time.sleep(0.3)  # respeitar rate limit da API do Notion

    print(f"\n✅ Concluído! {len(ideas)} ideias salvas no Notion.")
    print(f"   Resumo: {summary}")
    print(f"   Keywords quentes: {', '.join(keywords)}")

    return {"database_id": db_id, "ideas_count": len(ideas), "ideas": ideas}


# ─── ENTRADA ──────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import sys

    # Uso: python saas_radar.py "freelancers de design" [database_id]
    niche = sys.argv[1] if len(sys.argv) > 1 else "freelancers"
    db_id = sys.argv[2] if len(sys.argv) > 2 else os.getenv("NOTION_DATABASE_ID")
    parent = os.getenv("NOTION_PARENT_PAGE_ID")

    run_research(
        niche=niche,
        database_id=db_id if db_id else None,
        parent_page_id=parent if not db_id else None
    )
