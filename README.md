# GLPI Bot

Automacao em Python com Selenium para criar chamados no GLPI a partir de uma planilha Excel.

## Requisitos

- Windows
- Python 3.10 ou superior
- Google Chrome
- ChromeDriver compativel com a versao instalada do Chrome
- Conta com acesso ao GLPI

## Instalacao

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## Configuracao

Copie o arquivo de exemplo:

```powershell
Copy-Item .env.example .env
```

Edite o `.env` e informe os dados da sua instancia:

```dotenv
GLPI_URL=https://glpi.exemplo.com
GLPI_LOGIN=seu_usuario
GLPI_PASSWORD=sua_senha
GLPI_EXCEL_FILE=chamados_bot.xlsx
GLPI_WAIT_SECONDS=10
```

O arquivo `.env` e ignorado pelo Git e nao deve ser enviado ao GitHub.

## Planilha

A planilha configurada em `GLPI_EXCEL_FILE` deve conter estas colunas:

- `tipo`
- `categoria`
- `requerente`
- `tecnico_atribuido`
- `localizacao`
- `titulo`
- `descricao`

## Execucao

```powershell
python glpi_bot_gpt.py
```

O programa abre o Chrome, realiza o login no GLPI e processa uma linha da planilha por chamado.

## Seguranca

- Nunca publique o arquivo `.env`.
- Nunca publique planilhas com dados reais.
- Substitua senhas que tenham sido compartilhadas ou versionadas anteriormente.
