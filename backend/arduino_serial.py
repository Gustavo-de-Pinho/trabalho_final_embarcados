import argparse
import json
import re
import sys
from urllib.error import URLError
from urllib.request import Request, urlopen

import serial


LINHA_FIRMWARE = re.compile(rb"Luminosidade: ([0-9]{1,4}) \| Limite: ([0-9]{1,4}) \| .+")


def main():
    parser = argparse.ArgumentParser(description="Envia leituras do Arduino ao FastAPI.")
    parser.add_argument("porta", help="Porta serial, como COM3 ou /dev/ttyACM0")
    parser.add_argument("--baud", type=int, default=9600)
    parser.add_argument("--api", default="http://127.0.0.1:8000", help="URL base do FastAPI")
    parser.add_argument("--inverter", action="store_true", help="Use quando o ADC aumenta no escuro")
    opcoes = parser.parse_args()
    rota = opcoes.api.rstrip("/") + "/logging"

    try:
        with serial.Serial(opcoes.porta, opcoes.baud, write_timeout=1) as placa:
            print(f"Lendo {opcoes.porta} a {opcoes.baud} baud e enviando para {rota}", flush=True)
            descartando = False
            while True:
                trecho = placa.read_until(b"\n", size=128)
                if not trecho.endswith(b"\n"):
                    descartando = True
                    continue
                if descartando:
                    descartando = False
                    continue

                linha = trecho.strip()
                leitura_firmware = LINHA_FIRMWARE.fullmatch(linha)
                limite_placa = None
                if leitura_firmware:
                    luminosidade = int(leitura_firmware[1])
                    limite_placa = int(leitura_firmware[2])
                elif linha.isdigit() and len(linha) <= 4:
                    luminosidade = int(linha)
                else:
                    continue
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

                limite_api = registro["limite"]
                if limite_placa is not None and limite_placa != limite_api:
                    placa.write(f"LIMITE:{limite_api}\n".encode("ascii"))

                alarme = "ativo" if registro["alarmeAtivo"] else "inativo"
                print(f"Leitura {luminosidade} | limite {limite_api} | alarme {alarme}", flush=True)
    except serial.SerialException as erro:
        print(f"Erro na porta serial: {erro}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    sys.exit(main())
