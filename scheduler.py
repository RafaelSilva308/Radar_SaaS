"""
Agendador — roda o SaaS Radar automaticamente para múltiplos nichos.

Uso:
  python scheduler.py --now                 # roda imediatamente
  python scheduler.py --interval 8h        # a cada 8 horas
  python scheduler.py --interval daily     # todo dia às 08:00
  python scheduler.py --interval weekly    # toda segunda às 08:00

Ou configure via .env:
  SCHEDULE_INTERVAL=daily
"""

import schedule
import time
import os
import sys
from saas_radar import run_research, run_local_research
from dotenv import load_dotenv

load_dotenv()

DATABASE_ID = os.getenv("NOTION_DATABASE_ID")
PARENT_PAGE_ID = os.getenv("NOTION_PARENT_PAGE_ID")

# ─── Configure seus nichos aqui ───────────────────────────────────────────────
NICHOS = [
    "freelancers e agências de marketing",
    "pequenas clínicas e consultórios médicos",
    "criadores de conteúdo e influenciadores",
    "desenvolvedores indie e solopreneurs",
    "e-commerce e dropshipping",
]

# ─── Configure suas regiões para o Radar Local ────────────────────────────────
REGIOES = [
    "Valparaíso de Goiás - GO",
    "Brasília - DF",
    "Entorno do DF (Luziânia, Novo Gama, Cidade Ocidental - GO)",
]
# ──────────────────────────────────────────────────────────────────────────────

INTERVALOS_VALIDOS = ("8h", "daily", "weekly")


def run_all():
    print(f"\n🚀 Iniciando rodada — {len(NICHOS)} nichos + {len(REGIOES)} regiões locais")

    print(f"\n── Radar de Nichos ──")
    for niche in NICHOS:
        try:
            run_research(
                niche=niche,
                database_id=DATABASE_ID if DATABASE_ID else None,
                parent_page_id=PARENT_PAGE_ID if not DATABASE_ID else None
            )
        except Exception as e:
            print(f"  ❌ Erro no nicho '{niche}': {e}")
        time.sleep(2)

    print(f"\n── Radar Local ──")
    for city in REGIOES:
        try:
            run_local_research(
                city=city,
                database_id=DATABASE_ID if DATABASE_ID else None,
                parent_page_id=PARENT_PAGE_ID if not DATABASE_ID else None
            )
        except Exception as e:
            print(f"  ❌ Erro na região '{city}': {e}")
        time.sleep(2)

    print("\n✅ Rodada completa!")


def configurar_agendamento(intervalo: str):
    if intervalo == "8h":
        schedule.every(8).hours.do(run_all)
        print("⏰ Agendador ativo — rodando a cada 8 horas")
    elif intervalo == "daily":
        schedule.every().day.at("08:00").do(run_all)
        print("⏰ Agendador ativo — rodando todo dia às 08:00")
    elif intervalo == "weekly":
        schedule.every().monday.at("08:00").do(run_all)
        print("⏰ Agendador ativo — rodando toda segunda-feira às 08:00")
    else:
        print(f"❌ Intervalo inválido: '{intervalo}'. Use: {', '.join(INTERVALOS_VALIDOS)}")
        sys.exit(1)

    print("   Use --now para rodar imediatamente\n")
    while True:
        schedule.run_pending()
        time.sleep(60)


if __name__ == "__main__":
    if "--now" in sys.argv:
        run_all()
    else:
        # Prioridade: argumento --interval > variável SCHEDULE_INTERVAL > padrão weekly
        intervalo = "weekly"
        if "--interval" in sys.argv:
            idx = sys.argv.index("--interval")
            if idx + 1 < len(sys.argv):
                intervalo = sys.argv[idx + 1]
            else:
                print("❌ Informe o intervalo após --interval. Exemplo: --interval daily")
                sys.exit(1)
        elif os.getenv("SCHEDULE_INTERVAL"):
            intervalo = os.getenv("SCHEDULE_INTERVAL")

        configurar_agendamento(intervalo)
