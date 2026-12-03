"""Gera o executavel do Desenho no Ar com o PyInstaller.

Uso (dentro de desenho_no_ar/, com o venv do projeto ativo):
    pip install pyinstaller
    python distribuicao/empacotar.py

Resultado: dist/desenho-no-ar/ (o executavel e a pasta _internal ao lado) e
dist/desenho-no-ar-<sistema>.zip, pronto para anexar num release.

O PyInstaller nao faz "compilacao cruzada": o executavel de Linux sai de um
Linux, o de Windows de um Windows e o de macOS de um Mac.
"""
import os
import platform
import shutil
import sys

import PyInstaller.__main__

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # desenho_no_ar/
NOME = "desenho-no-ar"
SEP = os.pathsep        # separador do --add-data (";" no Windows, ":" nos outros)


def main():
    os.chdir(RAIZ)
    PyInstaller.__main__.run([
        "main.py",
        "--name", NOME,
        "--onedir",               # inicia rapido; o --onefile descompacta o mediapipe a cada abertura
        "--noconfirm", "--clean",
        "--distpath", "dist", "--workpath", "build",
        "--specpath", "build",
        # arquivos que o codigo abre pelo caminho do proprio modulo
        "--add-data", os.path.join(RAIZ, "visao", "hand_landmarker.task") + SEP + "visao",
        "--add-data", os.path.join(RAIZ, "mouse", "sobreposicao.py") + SEP + "mouse",
        # o mediapipe carrega bibliotecas e modelos internos pelo nome
        "--collect-all", "mediapipe",
        # o pynput escolhe o backend (xorg, win32, darwin) em tempo de execucao
        "--collect-submodules", "pynput",
        # os modos e o jogo sao importados dentro de funcoes
        "--hidden-import", "jogo.main",
    ])
    sistema = {"Linux": "linux", "Windows": "windows", "Darwin": "macos"}.get(platform.system(),
                                                                           platform.system())
    base = os.path.join("dist", "%s-%s-%s" % (NOME, sistema, platform.machine().lower()))
    arquivo = shutil.make_archive(base, "zip", "dist", NOME)
    print("\nPronto: dist/%s/ e %s" % (NOME, os.path.relpath(arquivo, RAIZ)))


if __name__ == "__main__":
    sys.exit(main())
