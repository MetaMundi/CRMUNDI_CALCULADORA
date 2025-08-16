# CRMundi • Calculadora de Parcelas (Streamlit)

Pré-visualização pública da aba **Calculadora** do módulo financeiro do CRMundi.

## Rodar localmente
```bash
pip install -r requirements.txt
export CRMUNDI_ROLE=Admin  # ou User
streamlit run calculadora.py
```

## Deploy grátis (duas opções)

### 1) Streamlit Community Cloud
1. Suba estes arquivos para um repositório no GitHub.
2. Acesse https://share.streamlit.io, conecte seu GitHub e crie um novo app.
3. Informe o caminho do arquivo principal: `calculadora.py` e a branch.
4. Em **Advanced settings** > **Secrets** ou **Environment variables**, crie `CRMUNDI_ROLE=Admin` para habilitar a área de configuração.
5. Deploy.

### 2) Hugging Face Spaces (SDK: Streamlit)
1. Crie um Space novo (Streamlit).
2. Faça upload de `calculadora.py` e `requirements.txt`.
3. Em **Settings** > **Variables**, adicione `CRMUNDI_ROLE=Admin`.
4. Salve e aguarde o build.

> Observação: o arquivo `rates_config.json` é gravado no filesystem do app e pode ser reiniciado pela plataforma. Para uso persistente, troque por banco de dados (ex.: PostgreSQL) quando integrar ao CRMundi.
