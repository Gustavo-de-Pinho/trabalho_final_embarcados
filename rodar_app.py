import argparse
import os
import shutil
import socket
import subprocess
import sys
import time
from ipaddress import IPv4Address
from pathlib import Path
from urllib.error import URLError
from urllib.request import build_opener, ProxyHandler


def proteger_processos_windows():
    # O Windows encerra os descendentes quando o inicializador fecha, inclusive
    # quando um executável intermediário da venv já saiu.
    import ctypes
    from ctypes import wintypes

    class LimitesBasicos(ctypes.Structure):
        _fields_ = [
            ("tempo_processo", ctypes.c_int64), ("tempo_job", ctypes.c_int64),
            ("flags", wintypes.DWORD), ("memoria_minima", ctypes.c_size_t),
            ("memoria_maxima", ctypes.c_size_t), ("processos", wintypes.DWORD),
            ("afinidade", ctypes.c_size_t), ("prioridade", wintypes.DWORD),
            ("agendamento", wintypes.DWORD),
        ]

    class LimitesEstendidos(ctypes.Structure):
        _fields_ = [
            ("basicos", LimitesBasicos), ("contadores_io", ctypes.c_uint64 * 6),
            ("limites_memoria", ctypes.c_size_t * 4),
        ]

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
    kernel.CreateJobObjectW.restype = wintypes.HANDLE
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    kernel.SetInformationJobObject.argtypes = [
        wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD,
    ]
    kernel.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    job = kernel.CreateJobObjectW(None, None)
    if not job:
        raise ctypes.WinError(ctypes.get_last_error())
    limites = LimitesEstendidos()
    limites.basicos.flags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    if not kernel.SetInformationJobObject(job, 9, ctypes.byref(limites), ctypes.sizeof(limites)) or not kernel.AssignProcessToJobObject(job, kernel.GetCurrentProcess()):
        erro = ctypes.WinError(ctypes.get_last_error())
        kernel.CloseHandle(job)
        raise erro
    # O handle fica aberto neste processo até o Windows encerrar o inicializador.


def aguardar_http(url, processos, segundos=45):
    http = build_opener(ProxyHandler({}))
    prazo = time.monotonic() + segundos
    while time.monotonic() < prazo:
        if any(processo.poll() is not None for processo in processos):
            raise RuntimeError(f"Um serviço encerrou durante a inicialização de {url}.")
        try:
            with http.open(url, timeout=1):
                return
        except (URLError, TimeoutError):
            time.sleep(0.25)
    raise RuntimeError(f"O serviço não respondeu em {url} dentro de {segundos} segundos.")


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
    parser.add_argument("--serial", metavar="PORTA", help="Inicia também a ponte USB do Arduino")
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
    for porta in (8000, 8081):
        for endereco in dict.fromkeys((host, "127.0.0.1")):
            with socket.socket() as teste:
                teste.settimeout(0.5)
                if teste.connect_ex((endereco, porta)) == 0:
                    parser.error(f"A porta {porta} já está em uso em {endereco}. Encerre a sessão anterior antes de iniciar outra.")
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
        if os.name == "nt":
            proteger_processos_windows()
        processos.append(subprocess.Popen(comando_api, cwd=projeto, env=ambiente))
        aguardar_http(f"{api_url}/controle", processos)
        processos.append(subprocess.Popen(comando_expo, cwd=mobile, env=ambiente))
        if opcoes.serial:
            aguardar_http(f"{web_url}/status", processos)
            comando_serial = [
                str(python_backend), "backend/arduino_serial.py", opcoes.serial, "--api", api_url,
            ]
            processos.append(subprocess.Popen(comando_serial, cwd=projeto, env=ambiente))
        while True:
            for processo in processos:
                status = processo.poll()
                if status is not None:
                    return status
            time.sleep(0.25)
    except KeyboardInterrupt:
        return 0
    except (OSError, RuntimeError) as erro:
        print(f"Falha ao iniciar o projeto: {erro}", file=sys.stderr)
        return 1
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
