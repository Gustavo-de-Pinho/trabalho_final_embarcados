# Alarme de Luminosidade

Projeto final de sistemas embarcados. O app Expo configura o limite de luminosidade e exibe a última leitura e o histórico. A API FastAPI recebe as leituras, compara cada uma com o limite vigente e guarda os dados no SQLite.

| Caminho | Conteúdo |
| --- | --- |
| [`mobile/`](mobile/) | App Expo para navegador e celular. |
| [`backend/`](backend/) | API FastAPI e ponte serial opcional para o Arduino. |
| [`arduino/`](arduino/) | Firmware do Uno com ESP8266 e sketch de exemplo para teste por USB. |
| [`rodar_app.py`](rodar_app.py) | Script que inicia a API e o Expo juntos. |

## Instalação

Os comandos abaixo são para Linux e macOS. Instale **Python 3.11 ou superior** e **Node.js 22.13 ou superior**, com npm. Para testar no celular, instale o [Expo Go](https://expo.dev/go) compatível com o **Expo SDK 58**.

Na raiz do repositório, instale as dependências:

```bash
python3 -m venv backend/.venv
backend/.venv/bin/python -m pip install -r backend/requirements.txt
npm --prefix mobile ci
```

## Rodar no computador

Na raiz do repositório, execute:

```bash
python3 rodar_app.py
```

- **App no navegador** em [http://127.0.0.1:8081](http://127.0.0.1:8081).
- **Documentação interativa da API** em [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

Mantenha o terminal aberto durante o uso. Pressione `Ctrl+C` para encerrar os dois serviços. O banco `backend/alarme.sqlite3` é criado na primeira execução e mantém os dados entre reinícios. Para fazer testes com outro banco, defina `ALARME_DB_PATH` antes de iniciar o script.

## Rodar no celular

Conecte o computador e o celular à mesma rede. Encerre a execução anterior com `Ctrl+C` e rode o comando abaixo, substituindo `192.168.1.10` pelo IPv4 do computador:

```bash
python3 rodar_app.py --lan 192.168.1.10
```

Abra no celular o endereço `http://IP_DO_COMPUTADOR:8081` ou escaneie o QR code do terminal para abrir no Expo Go. No iPhone, permita o acesso à **Rede Local** se o Expo Go solicitar. A API fica em `http://IP_DO_COMPUTADOR:8000`.

Se o celular não conectar, confira o IP e se o firewall do computador permite que o celular acesse as portas TCP `8081` do Expo e `8000` da API na rede local.

### Demonstração com Arduino no Windows

Conecte a placa por USB, feche o Monitor Serial e conecte computador e celular à mesma rede Wi-Fi. Em um PowerShell na raiz do projeto, rode:

```powershell
.\backend\.venv\Scripts\python.exe .\rodar_app.py --lan 192.168.15.15 --serial COM3
```

Use o IPv4 do Wi-Fi mostrado por `ipconfig` e a porta mostrada por `.\backend\.venv\Scripts\python.exe -m serial.tools.list_ports`. O comando inicia a API, o Expo e a ponte serial. Aguarde a primeira linha `Leitura ...`, abra o endereço mostrado no terminal ou escaneie o QR com o Expo Go. Encerre os três serviços com `Ctrl+C` nesse mesmo PowerShell.

## Testar sem Arduino

1. Abra o app, escolha `400` e toque em **Salvar limite**.
2. Em outro terminal, rode o primeiro comando abaixo. Aguarde a tela mostrar **Luminosidade normal**.
3. Rode o segundo comando. A próxima atualização deve exibir **Atenção! Luminosidade baixa** e incluir o registro no histórico. A tela consulta as leituras a cada cinco segundos.

```bash
API_URL=http://127.0.0.1:8000

curl -X POST "$API_URL/logging" \
  -H 'Content-Type: application/json' -d '{"luminosidade":600}'

curl -X POST "$API_URL/logging" \
  -H 'Content-Type: application/json' -d '{"luminosidade":250}'
```

Se iniciou com `--lan`, use o endereço da API que aparece no terminal no lugar de `http://127.0.0.1:8000`. Também é possível enviar as leituras pela rota `POST /logging` na página `/docs`.

## Arduino Uno

O [firmware do Uno com ESP8266](arduino/codigo_arduino.ino) lê o fotosensor no `A0`, controla o LED e o buzzer e tenta conectar ao Wi‑Fi. A comunicação com o app usa a ponte USB no computador. A ponte publica as leituras na API e envia à placa o limite salvo no app quando ele difere do limite que a placa informa. Grave a versão atual do firmware principal para aplicar o limite do app ao LED e ao buzzer.

Com a API rodando, feche o Monitor Serial e inicie a ponte. No Linux ou macOS, use a porta serial encontrada no primeiro comando.

```bash
backend/.venv/bin/python -m serial.tools.list_ports
backend/.venv/bin/python backend/arduino_serial.py /dev/ttyACM0
```

No Windows, use o PowerShell. Substitua `COM3` pela porta encontrada e `192.168.1.10` pelo IPv4 usado ao iniciar a API com `--lan`.

```powershell
.\backend\.venv\Scripts\python.exe -m serial.tools.list_ports
.\backend\.venv\Scripts\python.exe .\backend\arduino_serial.py COM3 --api http://192.168.1.10:8000
```

Em modo local, a ponte usa `http://127.0.0.1:8000` por padrão. Em modo `--lan`, indique o endereço da API com `--api`. Se o número bruto subir quando escurece, acrescente `--inverter` para que o valor enviado à API cresça com a iluminação. Com essa opção, confira também a polaridade da leitura usada pelo alarme físico para que os dois alarmes concordem.

A ponte aceita também o [sketch de teste por USB](arduino/leitura_luminosidade/leitura_luminosidade.ino), que lê o `A0` e transmite um número de `0` a `1023` por linha a `9600` baud. Para sincronizar o limite com o alarme físico, use o firmware principal atualizado.

## Rotas da API

| Método e rota | O que faz |
| --- | --- |
| `GET /controle` | Retorna o limite salvo. O valor inicial de um banco novo é `400`. |
| `PUT /controle` | Salva um limite inteiro de `0` a `1023`. Exemplo de JSON `{"limite":400}`. |
| `POST /logging` | Registra uma leitura inteira de `0` a `1023`. Exemplo de JSON `{"luminosidade":250}`. |
| `GET /logging` | Retorna as leituras da mais recente para a mais antiga. O padrão é 100 registros. Ajuste com `?quantidade=50`, até 1000. |

Cada registro contém `id`, `luminosidade`, `limite`, `alarmeAtivo` e `data` em UTC. A API ativa o alarme quando `luminosidade < limite`. Alterar o limite afeta as próximas leituras. Os registros anteriores preservam o limite usado na hora da medição.
