from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout
from pathlib import Path
from datetime import datetime
import re
import time

LOGIN_URL = "https://www.nfse.gov.br/EmissorNacional/Login"
BASE_URL  = "https://www.nfse.gov.br/EmissorNacional"

# ──────────────────────────────────────────────────────────────────────────────
# SELETORES — se algum campo não for encontrado, ative modo_debug=True,
# abra os screenshots gerados na pasta 'screenshots/' e ajuste os seletores abaixo.
# ──────────────────────────────────────────────────────────────────────────────
SEL = {
    "login": {
        "usuario": [
            'input[name="Login"]',
            'input[id="Login"]',
            'input[name="login"]',
            'input[placeholder*="CPF"]',
            'input[placeholder*="login"]',
            'input[type="text"]:first-of-type',
        ],
        "senha": [
            'input[name="Senha"]',
            'input[id="Senha"]',
            'input[type="password"]',
        ],
        "btn_entrar": [
            'button[type="submit"]',
            'input[type="submit"]',
            'button:has-text("Entrar")',
            'button:has-text("Acessar")',
            'button:has-text("Login")',
        ],
    },
    "nav": {
        "btn_emitir": [
            'a:has-text("Emitir NFS-e")',
            'button:has-text("Emitir NFS-e")',
            'a:has-text("Nova NFS-e")',
            'a:has-text("Emitir")',
            '[routerlink*="emitir"]',
            'a[href*="emitir"]',
        ],
    },
    "form": {
        "competencia": [
            'input[name="competencia"]',
            'input[id="competencia"]',
            'input[placeholder*="MM/AAAA"]',
            'input[placeholder*="Competência"]',
            'input[placeholder*="competência"]',
        ],
        "simples_s": [
            'input[value="S"][name*="imples"]',
            'input[id*="SimplesS"]',
            'label:has-text("Sim") input',
        ],
        "simples_n": [
            'input[value="N"][name*="imples"]',
            'input[id*="SimplesN"]',
            'label:has-text("Não") input',
        ],
        "cnpj_tomador": [
            'input[name="cnpjTomador"]',
            'input[id="cnpjTomador"]',
            'input[name="CnpjTomador"]',
            'input[placeholder*="CNPJ do Tomador"]',
            'input[placeholder*="CNPJ"]',
        ],
        "nome_tomador": [
            'input[name="razaoSocialTomador"]',
            'input[name="RazaoSocialTomador"]',
            'input[name="nomeTomador"]',
            'input[placeholder*="Razão Social"]',
            'input[placeholder*="Nome"]',
        ],
        "descricao": [
            'textarea[name="discriminacao"]',
            'textarea[name="Discriminacao"]',
            'textarea[name="descricao"]',
            'textarea[placeholder*="Discriminação"]',
            'textarea[placeholder*="Descrição"]',
            'textarea',
        ],
        "valor": [
            'input[name="valorServicos"]',
            'input[name="ValorServicos"]',
            'input[name="valor"]',
            'input[placeholder*="Valor do Serviço"]',
            'input[placeholder*="Valor"]',
        ],
        "pis": [
            'input[name="valorPis"]',
            'input[name="ValorPis"]',
            'input[name="pis"]',
            'input[placeholder*="PIS"]',
        ],
        "cofins": [
            'input[name="valorCofins"]',
            'input[name="ValorCofins"]',
            'input[name="cofins"]',
            'input[placeholder*="COFINS"]',
        ],
        "csll": [
            'input[name="valorCsll"]',
            'input[name="ValorCsll"]',
            'input[name="csll"]',
            'input[placeholder*="CSLL"]',
        ],
        "btn_emitir": [
            'button:has-text("Emitir NFS-e")',
            'button:has-text("Emitir")',
            'button:has-text("Gerar")',
            'button:has-text("Confirmar")',
            'button[type="submit"]',
        ],
    },
}


class NfseBot:
    def __init__(self, login: str, senha: str, headless: bool = False):
        self.login   = login
        self.senha   = senha
        self.headless = headless
        self._pw     = None
        self._browser = None
        self.page    = None
        self.shots_dir = Path("screenshots")
        self.shots_dir.mkdir(exist_ok=True)

    # ── Ciclo de vida ──────────────────────────────────────────────────────────

    def _start(self):
        self._pw = sync_playwright().start()
        self._browser = self._pw.chromium.launch(
            headless=self.headless,
            slow_mo=150 if not self.headless else 0,
        )
        self.page = self._browser.new_page(viewport={"width": 1366, "height": 768})

    def _stop(self):
        try:
            if self._browser:
                self._browser.close()
            if self._pw:
                self._pw.stop()
        except Exception:
            pass

    # ── Helpers ────────────────────────────────────────────────────────────────

    def _shot(self, nome: str) -> str:
        path = str(self.shots_dir / f"{nome}_{datetime.now().strftime('%H%M%S')}.png")
        self.page.screenshot(path=path, full_page=True)
        return path

    def _fill(self, seletores: list, valor: str, timeout: int = 6000) -> bool:
        for sel in seletores:
            try:
                el = self.page.wait_for_selector(sel, timeout=timeout)
                if el:
                    el.triple_click()
                    el.fill(valor)
                    return True
            except PWTimeout:
                continue
            except Exception:
                continue
        return False

    def _click(self, seletores: list, timeout: int = 6000) -> bool:
        for sel in seletores:
            try:
                el = self.page.wait_for_selector(sel, timeout=timeout)
                if el:
                    el.click()
                    return True
            except PWTimeout:
                continue
            except Exception:
                continue
        return False

    # ── Etapas de automação ────────────────────────────────────────────────────

    def _fazer_login(self):
        self.page.goto(LOGIN_URL, wait_until="networkidle", timeout=30000)
        self._shot("01_login")

        if not self._fill(SEL["login"]["usuario"], self.login):
            raise Exception(
                "Campo de usuário não encontrado. Verifique o screenshot '01_login' na pasta screenshots/."
            )
        if not self._fill(SEL["login"]["senha"], self.senha):
            raise Exception("Campo de senha não encontrado.")

        self._shot("02_credenciais_preenchidas")

        if not self._click(SEL["login"]["btn_entrar"]):
            raise Exception("Botão Entrar não encontrado.")

        self.page.wait_for_load_state("networkidle", timeout=15000)
        self._shot("03_pos_login")

        if "Login" in self.page.url or "login" in self.page.url:
            raise Exception(
                "Login falhou — credenciais incorretas ou o portal pediu verificação adicional. "
                "Verifique o screenshot '03_pos_login'."
            )

    def _navegar_emissao(self):
        self._shot("04_dashboard")

        if not self._click(SEL["nav"]["btn_emitir"], timeout=8000):
            # Tenta URL direta
            self.page.goto(f"{BASE_URL}/nfse/emitir", wait_until="networkidle", timeout=20000)

        self.page.wait_for_load_state("networkidle", timeout=20000)
        self._shot("05_form_emissao")

    def _preencher_form(self, dados: dict):
        # Competência
        if not self._fill(SEL["form"]["competencia"], dados["competencia"]):
            raise Exception(
                "Campo Competência não encontrado. Veja screenshot '05_form_emissao' "
                "e ajuste SEL['form']['competencia'] em bot/nfse_bot.py."
            )

        # Simples Nacional
        try:
            if dados.get("simples_nacional"):
                self._click(SEL["form"]["simples_s"], timeout=3000)
            else:
                self._click(SEL["form"]["simples_n"], timeout=3000)
        except Exception:
            pass

        # CNPJ do Tomador
        if dados.get("cnpj_tomador"):
            cnpj = dados["cnpj_tomador"]
            self._fill(SEL["form"]["cnpj_tomador"], cnpj)
            self.page.keyboard.press("Tab")
            time.sleep(1.5)  # aguarda auto-preenchimento do nome
            self._shot("06_cnpj_preenchido")

        # Nome/Razão Social do Tomador
        if dados.get("nome_tomador"):
            self._fill(SEL["form"]["nome_tomador"], dados["nome_tomador"])

        # Descrição do serviço
        if not self._fill(SEL["form"]["descricao"], dados["descricao"]):
            raise Exception(
                "Campo Descrição/Discriminação não encontrado. "
                "Veja screenshot '05_form_emissao' e ajuste SEL['form']['descricao']."
            )

        # Valor do serviço (formato brasileiro: vírgula decimal)
        valor_br = f"{dados['valor']:.2f}".replace(".", ",")
        if not self._fill(SEL["form"]["valor"], valor_br):
            raise Exception("Campo Valor do Serviço não encontrado.")

        # Tributos (apenas se > 0)
        if dados.get("pis", 0) > 0:
            self._fill(SEL["form"]["pis"], f"{dados['pis']:.2f}".replace(".", ","))

        if dados.get("cofins", 0) > 0:
            self._fill(SEL["form"]["cofins"], f"{dados['cofins']:.2f}".replace(".", ","))

        if dados.get("csll", 0) > 0:
            self._fill(SEL["form"]["csll"], f"{dados['csll']:.2f}".replace(".", ","))

        self._shot("07_form_preenchido")

    def _emitir_nota(self):
        if not self._click(SEL["form"]["btn_emitir"]):
            raise Exception("Botão Emitir não encontrado. Veja screenshot '07_form_preenchido'.")

        self.page.wait_for_load_state("networkidle", timeout=20000)
        self._shot("08_confirmacao")

    def _capturar_numero(self) -> str:
        try:
            html = self.page.content()
            matches = re.findall(
                r'(?:n[úu]mero|nfs-?e|nota fiscal)\s*[n:º°]?\s*(\d+)',
                html, re.IGNORECASE
            )
            if matches:
                return matches[0]
        except Exception:
            pass
        return "N/A"

    # ── Método principal ───────────────────────────────────────────────────────

    def gerar_nf(self, dados: dict, modo_teste: bool = False) -> dict:
        shot_erro = None
        try:
            self._start()
            self._fazer_login()
            self._navegar_emissao()
            self._preencher_form(dados)

            if modo_teste:
                shot_teste = self._shot("TESTE_form_preenchido")
                import time as _t
                _t.sleep(5)  # mantém navegador aberto 5s para visualização
                return {
                    "sucesso": True,
                    "numero_nf": "TESTE",
                    "screenshot_teste": shot_teste,
                    "modo_teste": True,
                }

            self._emitir_nota()
            numero = self._capturar_numero()
            return {"sucesso": True, "numero_nf": numero}

        except Exception as e:
            if self.page:
                try:
                    shot_erro = self._shot("ERRO")
                except Exception:
                    pass
            return {"sucesso": False, "erro": str(e), "screenshot_erro": shot_erro}

        finally:
            self._stop()
