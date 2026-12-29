import time
import sys
import os
from pathlib import Path

import pandas as pd

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException


# =========================
# CONFIGURAÇÕES
# =========================
PASTA_SCRIPT = Path(__file__).resolve().parent


def carregar_env(caminho):
    if not caminho.is_file():
        return

    for linha in caminho.read_text(encoding="utf-8").splitlines():
        linha = linha.strip()
        if not linha or linha.startswith("#") or "=" not in linha:
            continue

        chave, valor = linha.split("=", 1)
        chave = chave.strip()
        valor = valor.strip().strip("\"").strip("'")

        os.environ.setdefault(chave, valor)


carregar_env(PASTA_SCRIPT / ".env")

URL_LOGIN = os.getenv("GLPI_URL", "").rstrip("/")
URL_TICKET = f"{URL_LOGIN}/front/ticket.form.php" if URL_LOGIN else ""
LOGIN = os.getenv("GLPI_LOGIN", "")
PASSWORD = os.getenv("GLPI_PASSWORD", "")
ARQUIVO_EXCEL = Path(os.getenv("GLPI_EXCEL_FILE", PASTA_SCRIPT / "chamados_bot.xlsx")).expanduser()
TEMPO_ESPERA = int(os.getenv("GLPI_WAIT_SECONDS", "10"))


# =========================
# FUNÇÕES AUXILIARES
# =========================
def iniciar_driver():
    driver = webdriver.Chrome()
    driver.maximize_window()
    wait = WebDriverWait(driver, TEMPO_ESPERA)
    return driver, wait


def fazer_login(driver, wait):
    driver.get(URL_LOGIN)

    campo_login = wait.until(EC.presence_of_element_located((By.ID, "login_name")))
    campo_password = wait.until(EC.presence_of_element_located((By.ID, "login_password")))

    campo_login.clear()
    campo_login.send_keys(LOGIN)

    campo_password.clear()
    campo_password.send_keys(PASSWORD)
    campo_password.send_keys(Keys.ENTER)

    wait.until(EC.title_is("GLPI - Interface padrão"))
    print("Login realizado com sucesso!")


def abrir_formulario_ticket(driver, wait):
    driver.get(URL_TICKET)
    wait.until(EC.title_is("GLPI - Novo chamado"))
    print("Formulário acessado com sucesso!")


def selecionar_select_comum(wait, name, texto):
    select_element = wait.until(EC.presence_of_element_located((By.NAME, name)))
    select_obj = Select(select_element)
    select_obj.select_by_visible_text(str(texto))
    print(f"Tipo: {texto}")


def obter_input_select2_visivel(driver, timeout=10):
    return WebDriverWait(driver, timeout).until(
        EC.visibility_of_element_located((By.CSS_SELECTOR, ".select2-container--open .select2-search__field"))
    )


def selecionar_select2_por_name(driver, wait, campo_name, valor):
    """
    Seleciona um campo Select2 baseado no select nativo pelo atributo name.
    Ex.: _users_id_requester, _users_id_assign, locations_id
    """
    select_nativo = wait.until(
        EC.presence_of_element_located((By.CSS_SELECTOR, f"[name='{campo_name}']"))
    )

    span_select2 = select_nativo.find_element(
        By.XPATH, "following-sibling::span[contains(@class, 'select2')]"
    )

    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", span_select2)
    time.sleep(0.5)

    span_select2.click()
    input_busca = obter_input_select2_visivel(driver)

    input_busca.clear()
    input_busca.send_keys(str(valor))
    time.sleep(1)
    input_busca.send_keys(Keys.ENTER)
    time.sleep(1)

    if campo_name == "_users_id_requester":
        print(f"Requerente: {valor}")
    elif campo_name == "_users_id_assign":
        print(f"Técnico atribuído: {valor}")
    elif campo_name == "locations_id":
        print(f"Localização: {valor}")


def selecionar_categoria(driver, wait, categoria):
    """
    Categoria no seu código original usa o container show_category_by_type.
    """
    span_show_category = wait.until(
        EC.presence_of_element_located((By.ID, "show_category_by_type"))
    )

    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", span_show_category)
    time.sleep(0.5)

    span_show_category.click()
    time.sleep(1)

    input_busca = obter_input_select2_visivel(driver)
    input_busca.clear()
    input_busca.send_keys(str(categoria))
    time.sleep(1)
    input_busca.send_keys(Keys.ENTER)
    time.sleep(1)

    print(f"Categoria: {categoria}")


def preencher_input_texto(wait, name, valor):
    campo = wait.until(EC.presence_of_element_located((By.NAME, name)))
    campo.clear()
    campo.send_keys(str(valor))
    print(f"Título: {valor}.")


def preencher_descricao(driver, wait, descricao):
    """
    Tenta preencher TinyMCE, depois JS, depois textarea.
    """
    descricao = str(descricao)

    # Tentativa 1: iframe TinyMCE
    try:
        iframe = wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, ".tox-edit-area__iframe, iframe.tox-edit-area__iframe")
            )
        )
        driver.switch_to.frame(iframe)

        body = wait.until(EC.presence_of_element_located((By.TAG_NAME, "body")))
        body.click()

        # limpa conteúdo via JS dentro do iframe
        driver.execute_script("document.body.innerHTML = '';")
        body.send_keys(descricao)

        driver.switch_to.default_content()
        print(f"Descrição: {descricao}")
        return
    except Exception:
        driver.switch_to.default_content()

    # Tentativa 2: JavaScript no TinyMCE
    try:
        texto_escaped = (
            descricao
            .replace("\\", "\\\\")
            .replace("'", "\\'")
            .replace("\n", "\\n")
        )

        driver.execute_script(f"""
            if (typeof tinymce !== 'undefined' && tinymce.activeEditor) {{
                tinymce.activeEditor.setContent('{texto_escaped}');
            }}
        """)
        print(f"Descrição: {descricao}")
        return
    except Exception:
        pass

    # Tentativa 3: textarea simples
    try:
        textarea = driver.find_element(By.NAME, "content")
        textarea.clear()
        textarea.send_keys(descricao)
        print(f"Descrição: {descricao}")
        return
    except Exception as e:
        raise Exception(f"Não foi possível preencher a descrição: {e}")


def submeter_formulario(driver, wait):
    # sincronizar TinyMCE com textarea antes de enviar
    driver.execute_script("""
        if (typeof tinymce !== 'undefined' && tinymce.activeEditor) {
            tinymce.activeEditor.save();
        }
    """)

    botao = wait.until(
        EC.element_to_be_clickable((By.CSS_SELECTOR, "button[type='submit'][name='add']"))
    )

    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", botao)
    time.sleep(0.5)

    botao.click()
    time.sleep(3)

    url_atual = driver.current_url

    if "id=" in url_atual and "ticket.form" in url_atual:
        ticket_id = url_atual.split("id=")[-1].split("&")[0]
        print(f"CHAMADO CRIADO COM SUCESSO! ID: #{ticket_id}")
        return ticket_id

    print("Chamado cadastrado com sucesso!")
    return None


def tratar_valor(valor):
    """
    Evita problemas com NaN do pandas.
    """
    if pd.isna(valor):
        return ""
    return str(valor).strip()


def criar_chamado(driver, wait, dados):
    abrir_formulario_ticket(driver, wait)

    tipo = tratar_valor(dados.get("tipo"))
    categoria = tratar_valor(dados.get("categoria"))
    requerente = tratar_valor(dados.get("requerente"))
    tecnico_atribuido = tratar_valor(dados.get("tecnico_atribuido"))
    localizacao = tratar_valor(dados.get("localizacao"))
    titulo = tratar_valor(dados.get("titulo"))
    descricao = tratar_valor(dados.get("descricao"))

    if tipo:
        selecionar_select_comum(wait, "type", tipo)

    if categoria:
        selecionar_categoria(driver, wait, categoria)

    if requerente:
        selecionar_select2_por_name(driver, wait, "_users_id_requester", requerente)

    if tecnico_atribuido:
        selecionar_select2_por_name(driver, wait, "_users_id_assign", tecnico_atribuido)

    if localizacao:
        try:
            selecionar_select2_por_name(driver, wait, "locations_id", localizacao)
        except Exception as e:
            print(f"Localização não preenchida: {localizacao} - {e.__class__.__name__}")
            pass

    if titulo:
        preencher_input_texto(wait, "name", titulo)

    if descricao:
        preencher_descricao(driver, wait, descricao)

    ticket_id = submeter_formulario(driver, wait)
    return ticket_id


def ler_planilha(caminho_arquivo):
    df = pd.read_excel(caminho_arquivo)

    colunas_obrigatorias = [
        "tipo",
        "categoria",
        "requerente",
        "tecnico_atribuido",
        "localizacao",
        "titulo",
        "descricao"
    ]

    colunas_faltando = [col for col in colunas_obrigatorias if col not in df.columns]
    if colunas_faltando:
        raise Exception(f"Colunas faltando no Excel: {colunas_faltando}")

    return df


# =========================
# EXECUÇÃO PRINCIPAL
# =========================
def main():
    ausentes = [
        nome
        for nome, valor in (
            ("GLPI_URL", URL_LOGIN),
            ("GLPI_LOGIN", LOGIN),
            ("GLPI_PASSWORD", PASSWORD),
        )
        if not valor
    ]

    if ausentes:
        print("Variáveis ausentes no arquivo .env: " + ", ".join(ausentes))
        sys.exit(2)

    if not ARQUIVO_EXCEL.is_file():
        print(f"Arquivo Excel não encontrado: {ARQUIVO_EXCEL}")
        sys.exit(2)

    driver, wait = iniciar_driver()

    try:
        df = ler_planilha(ARQUIVO_EXCEL)
        print(f"Total de linhas encontradas no Excel: {len(df)}")

        fazer_login(driver, wait)

        resultados = []

        for index, linha in df.iterrows():
            print("\n" + "=" * 60)
            print(f"Processando linha {index + 1} de {len(df)}...")

            try:
                ticket_id = criar_chamado(driver, wait, linha)
                resultados.append({
                    "linha_excel": index + 2,
                    "status": "SUCESSO",
                    "ticket_id": ticket_id
                })
            except Exception as e:
                print(f"Erro ao criar chamado da linha {index + 1}: {e}")
                resultados.append({
                    "linha_excel": index + 2,
                    "status": f"ERRO: {e}",
                    "ticket_id": None
                })

        print("\n" + "=" * 60)
        print("RESUMO FINAL")
        for r in resultados:
            print(r)

    except Exception as e:
        print(f"Erro geral: {e}")

    finally:
        driver.quit()


if __name__ == "__main__":
    main()
