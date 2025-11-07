# Использование
- pip install --upgrade pip
- pip install -r requirements.txt
- pip install semgrep
- В конфиге llm.type указать GIGACHAT
- Указать llm.api-key.GIGACHAT
- Указать semgrep.local-path на директорию, куда будет перекачиваться semgrep.remote-path для анализа
- Запустить main.py

# Полезное
- https://pypi.org/project/semgrep/
- https://semgrep.dev/docs/cli-reference

# TODO
1. Добавить ретраи, в случае неудачи удалять строку/заменять на какое то сообщение
2. По возможности добавить кастомное правило, которое задетектит передачу jwt и password в открытом формате в логировании