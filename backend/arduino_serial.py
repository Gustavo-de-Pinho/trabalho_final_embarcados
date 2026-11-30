import argparse
import json
import sys
from urllib.error import URLError
from urllib.request import Request, urlopen

import serial


def main():
    parser = argparse.ArgumentParser(description="Envia leituras do Arduino ao FastAPI.")
    parser.add_argument("porta", help="Porta serial, como /dev/ttyACM0")
    parser.add_argument("--baud", type=int, default=9600)
    parser.add_argument("--api", default="http://127.0.0.1:8000", help="URL base do FastAPI")
    parser.add_argument("--inverter", action="store_true", help="Use quando o ADC aumenta no escuro")
    opcoes = parser.parse_args()
    rota = opcoes.api.rstrip("/") + "/logging"

    try:
        with serial.Serial(opcoes.porta, opcoes.baud) as placa:
            print(f"Lendo {opcoes.porta} a {opcoes.baud} baud e enviando para {rota}", flush=True)
            descartando = False
            while True:
                trecho = placa.read_until(b"\n", size=32)
                if not trecho.endswith(b"\n"):
                    descartando = True
                    continue
                if descartando:
                    descartando = False
                    continue

                linha = trecho.strip()
                if not linha.isdigit() or not 1 <= len(linha) <= 4:
                    continue
                luminosidade = int(linha)
                if luminosidade > 1023:
                    continue
                if opcoes.inverter:
                    luminosidade = 1023 - luminosidade

                requisicao = Request(
                    rota,
                    data=json.dumps({"luminosidade": luminosidade}).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                try:
                    with urlopen(requisicao, timeout=3) as resposta:
                        registro = json.load(resposta)
                except (URLError, TimeoutError, ConnectionError, ValueError) as erro:
                    print(f"Falha ao enviar a leitura {luminosidade}: {erro}", file=sys.stderr)
                    continue

                alarme = "ativo" if registro["alarmeAtivo"] else "inativo"
                print(f"Leitura {luminosidade} | limite {registro['limite']} | alarme {alarme}", flush=True)
    except serial.SerialException as erro:
        print(f"Erro na porta serial: {erro}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    sys.exit(main())
