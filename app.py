import streamlit as st
import json
import os
import threading
import requests
from datetime import datetime, date
from pathlib import Path
from dotenv import load_dotenv

# ── Caminhos ───────────────────────────────────────────────────────────────────
BASE_DIR      = Path(__file__).parent
ENV_PATH      = BASE_DIR / ".env"
CONFIG_PATH   = BASE_DIR / "config.json"
HIST_PATH     = BASE_DIR / "historico.json"

if ENV_PATH.exists():
    load_dotenv(ENV_PATH, override=True)

# ── Helpers ────────────────────────────────────────────────────────────────────

DEFAULT_CONFIG = {
    "servicos": [
        {
            "id": 1,
            "nome": "Administração de Condomínio",
            "descricao": "Prestação de serviços de administração de condomínio residencial.",
            "codigo_servico": "6911700",
            "aliquota_iss": 3.0,
        }
    ],
    "tributos_padrao": {"pis": 0.0, "cofins": 0.0, "csll": 0.0},
    "simples_nacional": True,
    "modo_debug": True,
}


def load_config() -> dict:
    if CONFIG_PATH.exists():
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return DEFAULT_CONFIG.copy()


def save_config(cfg: dict):
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)


def load_hist() -> list:
    if HIST_PATH.exists():
        with open(HIST_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def save_hist(h: list):
    with open(HIST_PATH, "w", encoding="utf-8") as f:
        json.dump(h, f, indent=2, ensure_ascii=False)


def buscar_cnpj(cnpj: str) -> dict | None:
    c = "".join(filter(str.isdigit, cnpj))
    if len(c) != 14:
        return None
    try:
        r = requests.get(f"https://brasilapi.com.br/api/cnpj/v1/{c}", timeout=10)
        return r.json() if r.status_code == 200 else None
    except Exception:
        return None


def fmt_cnpj(cnpj: str) -> str:
    c = "".join(filter(str.isdigit, cnpj))
    if len(c) == 14:
        return f"{c[:2]}.{c[2:5]}.{c[5:8]}/{c[8:12]}-{c[12:]}"
    return cnpj


# ── Layout ─────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Gerador de NFS-e",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.title("📄 Gerador de NFS-e")
st.caption("Automação para emissão de Nota Fiscal de Serviços Eletrônica — nfse.gov.br")

cfg = load_config()

tab1, tab2, tab3 = st.tabs(["📤 Emitir NFS-e", "⚙️ Configurações", "📋 Serviços"])

# ══════════════════════════════════════════════════════════════════════════════
# TAB 1 — EMITIR NFS-e
# ══════════════════════════════════════════════════════════════════════════════
with tab1:
    st.subheader("Dados da Nota Fiscal")

    # ── Competência ──────────────────────────────────────────────────────────
    col_mes, col_ano = st.columns(2)
    hoje = date.today()
    meses = ["Janeiro","Fevereiro","Março","Abril","Maio","Junho",
             "Julho","Agosto","Setembro","Outubro","Novembro","Dezembro"]
    with col_mes:
        mes_sel = st.selectbox("Mês de Competência", range(1, 13),
                               index=hoje.month - 1,
                               format_func=lambda m: meses[m - 1])
    with col_ano:
        ano_sel = st.number_input("Ano de Competência", value=hoje.year,
                                  min_value=2020, max_value=2040, step=1)

    competencia_str = f"{mes_sel:02d}/{int(ano_sel)}"

    # ── Tomador ──────────────────────────────────────────────────────────────
    st.markdown("---")
    st.subheader("Tomador (quem contratou o serviço)")

    col_cnpj, col_buscar = st.columns([4, 1])
    with col_cnpj:
        cnpj_input = st.text_input("CNPJ do Tomador", placeholder="00.000.000/0000-00",
                                   key="cnpj_input")
    with col_buscar:
        st.write("")
        st.write("")
        buscar = st.button("🔍 Buscar", use_container_width=True)

    if buscar and cnpj_input:
        with st.spinner("Consultando Receita Federal..."):
            dados_cnpj = buscar_cnpj(cnpj_input)
        if dados_cnpj:
            st.session_state["nome_auto"] = dados_cnpj.get("razao_social", "")
            st.success(f"Empresa encontrada: **{st.session_state['nome_auto']}**")
        else:
            st.warning("CNPJ não encontrado. Preencha a razão social manualmente.")

    nome_default = st.session_state.get("nome_auto", "")
    nome_tomador = st.text_input("Razão Social do Tomador", value=nome_default,
                                 key="nome_tomador")

    # ── Serviço ──────────────────────────────────────────────────────────────
    st.markdown("---")
    st.subheader("Serviço")

    servicos = cfg.get("servicos", [])
    if not servicos:
        st.warning("Nenhum serviço cadastrado. Adicione na aba **Serviços**.")
        svc = {}
    else:
        nomes_svc = [s["nome"] for s in servicos]
        idx_svc = st.selectbox("Serviço prestado", range(len(nomes_svc)),
                               format_func=lambda i: nomes_svc[i])
        svc = servicos[idx_svc]
        descricao = st.text_area("Descrição do Serviço (editável)",
                                 value=svc.get("descricao", ""), height=100)

    col_val, col_simples = st.columns(2)
    with col_val:
        valor = st.number_input("Valor do Serviço (R$)", min_value=0.01,
                                value=0.01, format="%.2f")
    with col_simples:
        simples = st.checkbox("Simples Nacional",
                              value=cfg.get("simples_nacional", True))

    # ── Tributos ─────────────────────────────────────────────────────────────
    st.markdown("---")
    st.subheader("Tributos")
    trib = cfg.get("tributos_padrao", {})
    c1, c2, c3 = st.columns(3)
    with c1:
        pis    = st.number_input("PIS (%)",    value=float(trib.get("pis", 0.0)),
                                 min_value=0.0, format="%.2f")
    with c2:
        cofins = st.number_input("COFINS (%)", value=float(trib.get("cofins", 0.0)),
                                 min_value=0.0, format="%.2f")
    with c3:
        csll   = st.number_input("CSLL (%)",   value=float(trib.get("csll", 0.0)),
                                 min_value=0.0, format="%.2f")

    # ── Botões ────────────────────────────────────────────────────────────────
    st.markdown("---")
    col_gerar, col_teste = st.columns(2)
    with col_gerar:
        gerar = st.button("🚀 Gerar NFS-e", type="primary", use_container_width=True)
    with col_teste:
        testar = st.button("🧪 Modo Teste (não envia)", use_container_width=True,
                           help="Preenche o formulário mas NÃO clica em Emitir. Use para verificar se está tudo certo.")

    if gerar or testar:
        modo_teste = testar and not gerar
        nfse_login = os.getenv("NFSE_LOGIN", "")
        nfse_senha = os.getenv("NFSE_SENHA", "")

        erros = []
        if not nfse_login or not nfse_senha:
            erros.append("Configure o **login e senha** na aba Configurações.")
        if not cnpj_input:
            erros.append("Informe o **CNPJ do Tomador**.")
        if not nome_tomador:
            erros.append("Informe a **Razão Social do Tomador**.")
        if not svc:
            erros.append("Selecione ou cadastre um **Serviço**.")
        if valor <= 0:
            erros.append("O **Valor do Serviço** deve ser maior que zero.")

        if erros:
            for e in erros:
                st.error(f"⚠️ {e}")
        else:
            dados_nf = {
                "competencia":    competencia_str,
                "cnpj_tomador":   "".join(filter(str.isdigit, cnpj_input)),
                "nome_tomador":   nome_tomador,
                "valor":          valor,
                "simples_nacional": simples,
                "pis":            pis,
                "cofins":         cofins,
                "csll":           csll,
                "descricao":      descricao if svc else "",
                "codigo_servico": svc.get("codigo_servico", ""),
            }

            resultado: dict = {}

            def run_bot():
                from bot.nfse_bot import NfseBot
                headless = not cfg.get("modo_debug", True)
                bot = NfseBot(nfse_login, nfse_senha, headless=headless)
                resultado["r"] = bot.gerar_nf(dados_nf, modo_teste=modo_teste)

            spinner_msg = "🧪 Modo Teste — preenchendo formulário sem enviar..." if modo_teste else "🤖 Abrindo navegador e preenchendo formulário..."
            with st.spinner(spinner_msg):
                t = threading.Thread(target=run_bot, daemon=True)
                t.start()
                t.join()

            r = resultado.get("r", {"sucesso": False, "erro": "Sem resposta do bot."})

            if r.get("sucesso"):
                if r.get("modo_teste"):
                    st.info("🧪 **Modo Teste concluído!** O formulário foi preenchido mas a nota NÃO foi enviada.")
                    shot = r.get("screenshot_teste")
                    if shot and Path(shot).exists():
                        st.image(shot, caption="Formulário preenchido (screenshot do teste)")
                else:
                    numero = r.get("numero_nf", "N/A")
                    st.success(f"✅ NFS-e gerada! Número: **{numero}**")
                    st.balloons()

                    hist = load_hist()
                    hist.insert(0, {
                        "Data":        datetime.now().strftime("%d/%m/%Y %H:%M"),
                        "Competência": dados_nf["competencia"],
                        "Tomador":     nome_tomador,
                        "CNPJ":        fmt_cnpj(dados_nf["cnpj_tomador"]),
                        "Valor":       f"R$ {valor:,.2f}",
                        "Nº NF":       numero,
                    })
                    save_hist(hist)
            else:
                st.error(f"❌ Erro: {r.get('erro', 'Desconhecido')}")
                shot = r.get("screenshot_erro")
                if shot and Path(shot).exists():
                    st.image(shot, caption="Tela no momento do erro")
                st.info("Dica: ative **Mostrar navegador** nas Configurações para acompanhar passo a passo.")

    # ── Histórico ─────────────────────────────────────────────────────────────
    hist = load_hist()
    if hist:
        st.markdown("---")
        st.subheader("📜 Histórico de NFS-e Geradas")
        import pandas as pd
        st.dataframe(pd.DataFrame(hist), use_container_width=True, hide_index=True)

# ══════════════════════════════════════════════════════════════════════════════
# TAB 2 — CONFIGURAÇÕES
# ══════════════════════════════════════════════════════════════════════════════
with tab2:
    st.subheader("Credenciais — nfse.gov.br")

    login_v = st.text_input("Login (CPF, CNPJ ou e-mail gov.br)",
                            value=os.getenv("NFSE_LOGIN", ""), key="cfg_login")
    senha_v = st.text_input("Senha", type="password", key="cfg_senha",
                            help="A senha não aparece por segurança. Preencha sempre que salvar.")

    st.markdown("---")
    st.subheader("Execução")
    debug_v = st.checkbox("Mostrar o navegador durante a geração",
                          value=cfg.get("modo_debug", True),
                          help="Recomendado manter ativado para acompanhar e corrigir se necessário")

    st.markdown("---")
    st.subheader("Tributos Padrão")
    trib2 = cfg.get("tributos_padrao", {})
    ct1, ct2, ct3 = st.columns(3)
    with ct1:
        dp  = st.number_input("PIS (%)",    value=float(trib2.get("pis", 0.0)),
                              min_value=0.0, format="%.2f", key="dp_pis")
    with ct2:
        dc  = st.number_input("COFINS (%)", value=float(trib2.get("cofins", 0.0)),
                              min_value=0.0, format="%.2f", key="dp_cofins")
    with ct3:
        dcs = st.number_input("CSLL (%)",   value=float(trib2.get("csll", 0.0)),
                              min_value=0.0, format="%.2f", key="dp_csll")

    ds = st.checkbox("Simples Nacional por padrão",
                     value=cfg.get("simples_nacional", True), key="dp_simples")

    if st.button("💾 Salvar Configurações", type="primary"):
        with open(ENV_PATH, "w", encoding="utf-8") as f:
            f.write(f"NFSE_LOGIN={login_v}\nNFSE_SENHA={senha_v}\n")

        cfg.update({
            "modo_debug": debug_v,
            "simples_nacional": ds,
            "tributos_padrao": {"pis": dp, "cofins": dc, "csll": dcs},
        })
        save_config(cfg)
        load_dotenv(ENV_PATH, override=True)
        st.success("✅ Configurações salvas!")

# ══════════════════════════════════════════════════════════════════════════════
# TAB 3 — SERVIÇOS
# ══════════════════════════════════════════════════════════════════════════════
with tab3:
    st.subheader("Serviços Cadastrados")
    st.caption("Esses serviços aparecem como opções na hora de emitir a NFS-e.")

    svcs: list = cfg.get("servicos", [])

    for i, svc_item in enumerate(svcs):
        with st.expander(f"📋 {svc_item.get('nome', f'Serviço {i+1}')}", expanded=(i == 0)):
            ca, cb = st.columns([3, 1])
            with ca:
                svc_item["nome"] = st.text_input("Nome", value=svc_item.get("nome", ""),
                                                  key=f"s_nome_{i}")
                svc_item["descricao"] = st.text_area("Descrição padrão",
                                                      value=svc_item.get("descricao", ""),
                                                      height=80, key=f"s_desc_{i}")
            with cb:
                svc_item["codigo_servico"] = st.text_input("Código do Serviço",
                                                            value=svc_item.get("codigo_servico", ""),
                                                            key=f"s_cod_{i}")
                svc_item["aliquota_iss"] = st.number_input("ISS (%)",
                                                            value=float(svc_item.get("aliquota_iss", 3.0)),
                                                            min_value=0.0, format="%.2f",
                                                            key=f"s_iss_{i}")

            if st.button("🗑️ Remover este serviço", key=f"s_del_{i}"):
                svcs.pop(i)
                cfg["servicos"] = svcs
                save_config(cfg)
                st.rerun()

    col_add, col_save = st.columns(2)
    with col_add:
        if st.button("➕ Novo Serviço", use_container_width=True):
            svcs.append({
                "id": len(svcs) + 1,
                "nome": "Novo Serviço",
                "descricao": "",
                "codigo_servico": "",
                "aliquota_iss": 3.0,
            })
            cfg["servicos"] = svcs
            save_config(cfg)
            st.rerun()
    with col_save:
        if st.button("💾 Salvar Serviços", type="primary", use_container_width=True):
            cfg["servicos"] = svcs
            save_config(cfg)
            st.success("✅ Serviços salvos!")
