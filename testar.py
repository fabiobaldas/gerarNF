"""
Teste de conexão e login — NFS-e
Roda via: python testar.py
Não gera nem envia nenhuma nota.
"""
from pathlib import Path
from dotenv import load_dotenv
import os
import sys

ENV_PATH = Path(__file__).parent / ".env"

if not ENV_PATH.exists():
    print("\n[ERRO] Arquivo .env não encontrado.")
    print("Abra o sistema (iniciar.bat), vá em Configurações e salve o login e senha.\n")
    input("Pressione Enter para fechar...")
    sys.exit(1)

load_dotenv(ENV_PATH)
login = os.getenv("NFSE_LOGIN", "")
senha = os.getenv("NFSE_SENHA", "")

if not login or not senha:
    print("\n[ERRO] Login ou senha não configurados.")
    print("Abra o sistema (iniciar.bat), vá em Configurações e salve o login e senha.\n")
    input("Pressione Enter para fechar...")
    sys.exit(1)

print(f"\nLogin configurado: {login}")
print("Senha: ***")
print("\nAbrindo navegador para testar o login...\n")

from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout
from datetime import datetime

SHOTS = Path(__file__).parent / "screenshots"
SHOTS.mkdir(exist_ok=True)

LOGIN_URL = "https://www.nfse.gov.br/EmissorNacional/Login"

SELS_USUARIO = [
    'input[name="Login"]', 'input[id="Login"]', 'input[name="login"]',
    'input[placeholder*="CPF"]', 'input[placeholder*="login"]',
    'input[type="text"]:first-of-type',
]
SELS_SENHA = [
    'input[name="Senha"]', 'input[id="Senha"]', 'input[type="password"]',
]
SELS_BOTAO = [
    'button[type="submit"]', 'input[type="submit"]',
    'button:has-text("Entrar")', 'button:has-text("Acessar")',
]


def tentar(seletores, page, timeout=6000):
    for sel in seletores:
        try:
            el = page.wait_for_selector(sel, timeout=timeout)
            if el:
                return el
        except PWTimeout:
            continue
    return None


with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=False, slow_mo=200)
    page = browser.new_page(viewport={"width": 1366, "height": 768})

    print("1. Abrindo página de login...")
    page.goto(LOGIN_URL, wait_until="networkidle", timeout=30000)
    shot1 = str(SHOTS / f"teste_01_login_{datetime.now().strftime('%H%M%S')}.png")
    page.screenshot(path=shot1, full_page=True)
    print(f"   Screenshot salvo: {shot1}")

    print("2. Preenchendo usuário...")
    el_user = tentar(SELS_USUARIO, page)
    if not el_user:
        print("\n[FALHA] Campo de usuário não encontrado.")
        print(f"Veja o screenshot acima e me mande para ajustar.\n")
        input("Pressione Enter para fechar o navegador...")
        browser.close()
        sys.exit(1)
    el_user.fill(login)

    print("3. Preenchendo senha...")
    el_senha = tentar(SELS_SENHA, page)
    if not el_senha:
        print("\n[FALHA] Campo de senha não encontrado.")
        input("Pressione Enter para fechar o navegador...")
        browser.close()
        sys.exit(1)
    el_senha.fill(senha)

    shot2 = str(SHOTS / f"teste_02_credenciais_{datetime.now().strftime('%H%M%S')}.png")
    page.screenshot(path=shot2, full_page=True)
    print(f"   Screenshot salvo: {shot2}")

    print("4. Clicando em Entrar...")
    el_btn = tentar(SELS_BOTAO, page)
    if not el_btn:
        print("\n[FALHA] Botão Entrar não encontrado.")
        input("Pressione Enter para fechar o navegador...")
        browser.close()
        sys.exit(1)
    el_btn.click()

    page.wait_for_load_state("networkidle", timeout=15000)
    shot3 = str(SHOTS / f"teste_03_resultado_{datetime.now().strftime('%H%M%S')}.png")
    page.screenshot(path=shot3, full_page=True)
    print(f"   Screenshot salvo: {shot3}")

    url_atual = page.url
    if "Login" in url_atual or "login" in url_atual:
        print("\n[FALHA] Login não funcionou — credenciais incorretas ou verificação adicional.")
        print(f"Veja o screenshot: {shot3}")
    else:
        print(f"\n[OK] Login realizado com sucesso!")
        print(f"URL atual: {url_atual}")

    print("\nNavegador permanecerá aberto por 10 segundos para você visualizar...")
    import time
    time.sleep(10)
    browser.close()

print("\nTeste concluído. Verifique as mensagens acima.")
input("Pressione Enter para fechar...")
