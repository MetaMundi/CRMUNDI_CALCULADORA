# calculadora.py
# CRMundi - Módulo Financeiro / Aba: Calculadora
# Execução local: streamlit run calculadora.py
# Papel de usuário: definir env CRMUNDI_ROLE = "Admin" ou "User"

import os
import json
from decimal import Decimal, ROUND_HALF_UP, getcontext
from typing import Dict, List, Optional
from dataclasses import dataclass

import streamlit as st
import pandas as pd
from pydantic import BaseModel, Field, validator

getcontext().prec = 28

APP_TITLE = "CRMundi • Calculadora de Parcelas"
CONFIG_PATH = "rates_config.json"
DEFAULT_ACQUIRER = "Padrão"
MAX_PARCELAS = 12

# ---------- MODELOS DE DADOS ----------
class RateRow(BaseModel):
    parcelas: int = Field(ge=1, le=MAX_PARCELAS)
    taxa_percentual_sobre_bruto: float = Field(ge=0.0)

class AcquirerRates(BaseModel):
    nome: str
    taxas: List[RateRow]

    @validator("taxas")
    def _unique_parcelas(cls, v):
        seen = set()
        for r in v:
            if r.parcelas in seen:
                raise ValueError(f"Parcela duplicada: {r.parcelas}")
            seen.add(r.parcelas)
        return v

class RatesConfig(BaseModel):
    adquirentes: List[AcquirerRates]

    def get_adquirentes_nomes(self) -> List[str]:
        return [a.nome for a in self.adquirentes]

    def get_rates_map(self, adquirente_nome: str) -> Dict[int, Decimal]:
        for a in self.adquirentes:
            if a.nome == adquirente_nome:
                m = {}
                for r in a.taxas:
                    m[r.parcelas] = Decimal(str(r.taxa_percentual_sobre_bruto))
                return m
        return {}

# ---------- PERSISTÊNCIA ----------
DEFAULT_CONFIG = {
    "adquirentes": [
        {
            "nome": DEFAULT_ACQUIRER,
            "taxas": [
                {"parcelas": 1, "taxa_percentual_sobre_bruto": 4.20},
                {"parcelas": 2, "taxa_percentual_sobre_bruto": 6.09},
                {"parcelas": 3, "taxa_percentual_sobre_bruto": 7.01},
                {"parcelas": 4, "taxa_percentual_sobre_bruto": 7.91},
                {"parcelas": 5, "taxa_percentual_sobre_bruto": 8.80},
                {"parcelas": 6, "taxa_percentual_sobre_bruto": 9.67},
                {"parcelas": 7, "taxa_percentual_sobre_bruto": 12.59},
                {"parcelas": 8, "taxa_percentual_sobre_bruto": 13.42},
                {"parcelas": 9, "taxa_percentual_sobre_bruto": 14.25},
                {"parcelas": 10, "taxa_percentual_sobre_bruto": 15.06},
                {"parcelas": 11, "taxa_percentual_sobre_bruto": 15.87},
                {"parcelas": 12, "taxa_percentual_sobre_bruto": 16.66},
            ],
        }
    ]
}

def load_config() -> RatesConfig:
    if not os.path.exists(CONFIG_PATH):
        save_config(DEFAULT_CONFIG)
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        raw = json.load(f)
    return RatesConfig(**raw)

def save_config(cfg_dict: dict):
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg_dict, f, ensure_ascii=False, indent=2)

# ---------- LÓGICA FINANCEIRA ----------
@dataclass
class ParcelaResultado:
    parcelas: int
    total_a_cobrar: Decimal
    valor_parcela: Decimal
    valor_ultima_parcela_ajustada: Decimal

def arred2(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

def calcular_total_a_cobrar(valor_liquido: Decimal, taxa_percentual: Decimal) -> Decimal:
    denom = Decimal("1") - (taxa_percentual / Decimal("100"))
    if denom <= Decimal("0"):
        raise ValueError("Taxa inválida: resultado não definido (denominador <= 0).")
    total = valor_liquido / denom
    return total

def fatiar_em_parcelas(total: Decimal, n: int) -> (Decimal, Decimal):
    if n <= 0:
        raise ValueError("Número de parcelas deve ser >= 1")
    parcela_bruta = total / Decimal(n)
    parcela = arred2(parcela_bruta)
    if n == 1:
        return parcela, parcela
    soma_iniciais = parcela * Decimal(n - 1)
    ultima = arred2(total - soma_iniciais)
    if ultima == Decimal("-0.00"):
        ultima = Decimal("0.00")
    return parcela, ultima

def montar_tabela(valor_liquido: Decimal, rates_map: Dict[int, Decimal]) -> pd.DataFrame:
    linhas = []
    for n in range(1, MAX_PARCELAS + 1):
        taxa = rates_map.get(n)
        if taxa is None:
            linhas.append({
                "Parcelas": n,
                "Taxa (%) sobre bruto": None,
                "Total a Cobrar (R$)": None,
                "Parcela 1..(n-1) (R$)": None,
                "Última Parcela (R$)": None
            })
            continue
        total = calcular_total_a_cobrar(valor_liquido, taxa)
        parcela, ultima = fatiar_em_parcelas(total, n)
        linhas.append({
            "Parcelas": n,
            "Taxa (%) sobre bruto": float(taxa),
            "Total a Cobrar (R$)": float(arred2(total)),
            "Parcela 1..(n-1) (R$)": float(parcela),
            "Última Parcela (R$)": float(ultima),
        })
    df = pd.DataFrame(linhas)
    return df

# ---------- UI / UX ----------
st.set_page_config(page_title=APP_TITLE, page_icon="💳", layout="centered")
st.markdown(
    """
    <style>
    .crm-card {
        background: rgba(255,255,255,0.04);
        border: 1px solid rgba(255,255,255,0.08);
        border-radius: 16px;
        padding: 18px 18px 10px 18px;
        box-shadow: 0 4px 16px rgba(0,0,0,0.05);
    }
    .crm-subtle { color: rgba(255,255,255,0.75); font-size: 0.9rem; }
    .crm-title { font-weight: 700; font-size: 1.2rem; margin-bottom: 6px; }
    .stTextInput>div>div>input { font-size: 1.05rem; }
    .stNumberInput>div>div>input { font-size: 1.05rem; }
    .footer-note { font-size: 0.86rem; opacity: 0.85; }
    </style>
    """,
    unsafe_allow_html=True
)

st.title("💳 Calculadora de Parcelas (CRMundi)")

try:
    cfg = load_config()
except Exception as e:
    st.error(f"Erro ao carregar configuração de taxas: {e}")
    st.stop()

role = os.getenv("CRMUNDI_ROLE", "User")
is_admin = (role.strip().lower() == "admin")

st.markdown('<div class="crm-card">', unsafe_allow_html=True)
st.markdown('<div class="crm-title">1) Parâmetros da Cotação</div>', unsafe_allow_html=True)
col1, col2 = st.columns([1.2, 1])

adquirente_nome = col1.selectbox(
    "Maquininha / Adquirente",
    options=[a["nome"] for a in json.load(open(CONFIG_PATH, "r", encoding="utf-8"))["adquirentes"]],
    index=0,
    help="Selecione a adquirente (maquininha) usada por esta agência."
)

valor_liquido_input = col2.text_input(
    "Valor líquido desejado (R$)",
    value="1200,00",
    help="Quanto a agência precisa receber líquido (após taxas)."
)

def parse_money(txt: str) -> Optional[Decimal]:
    if txt is None or str(txt).strip() == "":
        return None
    s = str(txt).strip().replace("R$", "").replace(".", "").replace(" ", "").replace(",", ".")
    try:
        v = Decimal(s)
        if v < 0:
            return None
        return v
    except Exception:
        return None

valor_liquido = parse_money(valor_liquido_input)

# construir mapa de taxas da adquirente selecionada
raw_cfg = json.load(open(CONFIG_PATH, "r", encoding="utf-8"))
rates_map = {}
for a in raw_cfg["adquirentes"]:
    if a["nome"] == adquirente_nome:
        for r in a["taxas"]:
            rates_map[int(r["parcelas"])] = Decimal(str(r["taxa_percentual_sobre_bruto"]))

if not rates_map:
    st.warning("⚠️ Não há taxas configuradas para esta adquirente. Peça ao Admin para configurar.")
st.markdown('</div>', unsafe_allow_html=True)

st.markdown('<div class="crm-card">', unsafe_allow_html=True)
st.markdown('<div class="crm-title">2) Tabela de Parcelas</div>', unsafe_allow_html=True)
st.markdown('<div class="crm-subtle">Com base nas taxas da adquirente, mostramos o total a cobrar e a parcela para 1 a 12x. As parcelas são arredondadas a 2 casas e a última parcela é ajustada para fechar o total.</div>', unsafe_allow_html=True)

if valor_liquido is None:
    st.info("Informe um **valor líquido** válido para ver a simulação.")
else:
    try:
        tabela = montar_tabela(valor_liquido, rates_map)
        st.dataframe(
            tabela.style.format({
                "Taxa (%) sobre bruto": "{:.2f}",
                "Total a Cobrar (R$)": "R$ {:.2f}",
                "Parcela 1..(n-1) (R$)": "R$ {:.2f}",
                "Última Parcela (R$)": "R$ {:.2f}",
            }),
            use_container_width=True,
            hide_index=True
        )
        parcelas_destaque = st.slider("Destacar simulação em:", 1, MAX_PARCELAS, 6)
        destaque = tabela[tabela["Parcelas"] == parcelas_destaque].iloc[0]
        st.success(
            f"**{parcelas_destaque}x** • "
            f"Total a cobrar **R$ {destaque['Total a Cobrar (R$)']:.2f}** • "
            f"Parcelas **R$ {destaque['Parcela 1..(n-1) (R$)']:.2f}** "
            f"(última **R$ {destaque['Última Parcela (R$)']:.2f}**)"
        )
    except Exception as e:
        st.error(f"Erro no cálculo: {e}")

st.markdown('</div>', unsafe_allow_html=True)

with st.expander("ℹ️ Como calculamos (resumo)"):
    st.markdown(
        """
        **Lógica**  
        • A taxa da tabela é um percentual **sobre o bruto** cobrado do cliente.  
        • Fazemos *gross-up*: **Total = Líquido ÷ (1 − taxa%)**.  
        • A parcela é o total dividido por *n*.  
        • Arredondamos cada parcela a 2 casas e ajustamos a **última** para garantir que a soma feche o total.  
        """
    )

if is_admin:
    st.markdown('<div class="crm-card">', unsafe_allow_html=True)
    st.markdown('<div class="crm-title">3) Configuração de Taxas (Admin)</div>', unsafe_allow_html=True)
    st.caption("Disponível apenas para usuários com papel **Admin**. Em produção, conecte a um banco de dados e ACLs do CRMundi.")

    st.subheader("Adicionar/Editar Adquirente")
    with st.form("form_add_edit_acquirer", clear_on_submit=False):
        colA, colB = st.columns([1, 1])
        nome_adq = colA.text_input("Nome da adquirente", value=adquirente_nome)

        taxas_edit = []
        current_map = {}
        for a in raw_cfg["adquirentes"]:
            if a["nome"] == nome_adq:
                for r in a["taxas"]:
                    current_map[int(r["parcelas"])] = float(r["taxa_percentual_sobre_bruto"])

        st.write("Informe a **taxa % sobre o bruto** para cada número de parcelas:")
        cols = st.columns(4)
        for n in range(1, MAX_PARCELAS + 1):
            default_tax = float(current_map.get(n, 0.00))
            val = cols[(n-1) % 4].number_input(
                f"{n}x",
                min_value=0.00, max_value=99.99, step=0.01, value=default_tax,
                help="Percentual sobre o valor bruto cobrado do cliente."
            )
            taxas_edit.append({"parcelas": n, "taxa_percentual_sobre_bruto": float(val)})

        submitted = st.form_submit_button("💾 Salvar adquirente e taxas")
        if submitted:
            raw = json.load(open(CONFIG_PATH, "r", encoding="utf-8"))
            adquirentes = raw.get("adquirentes", [])
            found = None
            for i, a in enumerate(adquirentes):
                if a["nome"] == nome_adq:
                    found = i
                    break
            novo = {"nome": nome_adq, "taxas": taxas_edit}
            if found is None:
                adquirentes.append(novo)
            else:
                adquirentes[found] = novo
            raw["adquirentes"] = adquirentes
            try:
                RatesConfig(**raw)  # valida
                with open(CONFIG_PATH, "w", encoding="utf-8") as f:
                    json.dump(raw, f, ensure_ascii=False, indent=2)
                st.success(f"Configuração salva para **{nome_adq}**.")
            except Exception as e:
                st.error(f"Erro ao salvar configuração: {e}")

    st.subheader("Remover Adquirente")
    to_delete = st.selectbox(
        "Selecione para remover",
        options=[a["nome"] for a in raw_cfg["adquirentes"]],
        index=0
    )
    if st.button("🗑️ Remover adquirente selecionado"):
        raw = json.load(open(CONFIG_PATH, "r", encoding="utf-8"))
        raw["adquirentes"] = [a for a in raw.get("adquirentes", []) if a["nome"] != to_delete]
        try:
            RatesConfig(**raw)
            with open(CONFIG_PATH, "w", encoding="utf-8") as f:
                json.dump(raw, f, ensure_ascii=False, indent=2)
            st.warning(f"Adquirente **{to_delete}** removido.")
        except Exception as e:
            st.error(f"Erro ao remover adquirente: {e}")
    st.markdown('</div>', unsafe_allow_html=True)
else:
    st.markdown('<p class="footer-note">🔒 Área de configuração disponível apenas para Admin.</p>', unsafe_allow_html=True)
