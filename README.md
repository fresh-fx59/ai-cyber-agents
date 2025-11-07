# Multi-Agent Threat Detection System
## Overview
This system uses 3 agents and a coordinator agent to analyze Windows/Linux VM for network threats using LangChain and OpenAI.
Agents:
- **Port Scan Analyzer**: Checks for suspicious open ports.
- **Log File Monitor**: Looks for suspicious activity in logs.
- **Process & Malware Analyzer**: Detects malicious processes.

The **Summariser Agent** used to summarize the results and determine the severity of threats.

## How to Run
0. Upgrade pip
```bash
pip install --upgrade pip
```

1. Install dependencies:
```bash
# Create virtual environment if you don't have one
python -m venv venv

# Activate it (macOS/Linux)
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```
2. Define a GIGACHAT_TOKEN env variable. For local tests can be obtained [here](https://api.together.xyz/settings/api-keys)

2.1 If using Gemini define GEMINI_API_KEY and comment out GIGACHAT_TOKEN

3. Install government certificates
```bash
# 1. Скачиваем сертификат
Invoke-WebRequest -Uri "https://gu-st.ru/content/lending/russian_trusted_root_ca_pem.crt" -OutFile "russian_trusted_root_ca_pem.crt"

# 2. Находим путь к cacert.pem из пакета certifi
$certifiPath = python -c "import certifi; print(certifi.where())"

# 3. Добавляем сертификат к списку доверенных
Get-Content "russian_trusted_root_ca_pem.crt" | Add-Content $certifiPath
```


4. Run

```bash
python -m src.track2_network_security.main
```

## Free LLM
- GigaChat (no)
  - Гигачат поддерживат langchain_openai [лишь частично](https://developers.sber.ru/docs/ru/gigachat/guides/compatible-openai)
- Together.ai https://docs.together.ai/docs/rate-limits (60 RPM)

## LangChain vs LangGraph
[LangGraph](https://langchain-ai.github.io/langgraph/concepts/multi_agent/#multi-agent-architectures) 
basically like langchain, but:
- Simplifies to run AI-agents asynchronously
  - Allows merge results from step before
- Supports conditional node

All this can be obtained using langchain, but with more code complexity n requires higher
threshold for new developers to entry into project.

### Update requirements.txt
```bash
pipreqs . --force --encoding=UTF8 --ignore ".venv"
```

## Useful commands
```bash
scp admin@10.62.7.10:/home/admin/'наполнение БД по сертификатам для 5 задачи.xlsx' C:/users/novik/Custom/repos/SberCyberHack
```