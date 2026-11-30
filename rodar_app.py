import argparse
import os
import shutil
import subprocess
import sys
import time
from ipaddress import IPv4Address
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description="Inicia o backend FastAPI e o app Expo.")
    pasta = Path(__file__).resolve().parent
    projeto_ao_lado = pasta.parent / "trabalho_final_embarcados"
    padrao = Path.cwd()
    for candidata in (pasta, projeto_ao_lado):
        if (candidata / "backend/main.py").is_file():
            padrao = candidata
            break
    parser.add_argument("projeto", nargs="?", type=Path, default=padrao)
    parser.add_argument("--lan", type=IPv4Address, metavar="IP", help="IPv4 do computador na rede local")
    opcoes = parser.parse_args()
    projeto = opcoes.projeto.expanduser().resolve()
    if opcoes.lan and (opcoes.lan.is_loopback or opcoes.lan.is_unspecified or opcoes.lan.is_multicast):
        parser.error("Use o IPv4 da interface de rede que o celular consegue acessar.")

    mobile = projeto / "mobile"
    if not (mobile / "package.json").is_file():
        mobile = projeto
    if not (projeto / "backend/main.py").is_file() or not (mobile / "package.json").is_file():
        parser.error("Informe a raiz do projeto, com o backend FastAPI e o app Expo.")

    python_backend = projeto / "backend/.venv" / (
        "Scripts/python.exe" if os.name == "nt" else "bin/python"
    )
    node = shutil.which("node")
    expo = mobile / "node_modules/expo/bin/cli"
    if not python_backend.is_file() or not node or not expo.is_file():
        parser.error("Instale as dependências do backend e do Expo seguindo o README do projeto.")

    host = str(opcoes.lan or "127.0.0.1")
    api_url = f"http://{host}:8000"
    web_url = f"http://{host}:8081"
    ambiente = {**os.environ, "EXPO_PUBLIC_API_URL": api_url}
    comando_expo = [node, str(expo), "start", "--port", "8081"]
    if opcoes.lan:
        origens = ambiente.get("ALARME_WEB_ORIGINS", "http://localhost:8081,http://127.0.0.1:8081")
        ambiente["ALARME_WEB_ORIGINS"] = f"{origens},{web_url}"
        ambiente["REACT_NATIVE_PACKAGER_HOSTNAME"] = host
        comando_expo.extend(["--lan", "--go"])
    else:
        comando_expo.append("--web")

    comando_api = [
        str(python_backend), "-m", "uvicorn", "main:app", "--app-dir", "backend", "--host", host, "--port", "8000",
    ]
    processos = []
    print(f"App: {web_url} | API: {api_url}/docs", flush=True)

    try:
        processos.append(subprocess.Popen(comando_api, cwd=projeto, env=ambiente))
        processos.append(subprocess.Popen(comando_expo, cwd=mobile, env=ambiente))
        while True:
            for processo in processos:
                status = processo.poll()
                if status is not None:
                    return status
            time.sleep(0.25)
    except KeyboardInterrupt:
        return 0
    finally:
        for processo in processos:
            if processo.poll() is None:
                processo.terminate()
        for processo in processos:
            try:
                processo.wait(timeout=5)
            except subprocess.TimeoutExpired:
                processo.kill()
                processo.wait()


if __name__ == "__main__":
    sys.exit(main())
