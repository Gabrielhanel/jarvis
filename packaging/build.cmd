@echo off
chcp 65001 >nul
setlocal EnableDelayedExpansion
rem Gera dist\Jarvis (programa), dist\Jarvis-Setup.exe e releases\<versao>\ (instalador + SHA256 + nota). Não baixa nada.
rem Uso:  packaging\build.cmd        (de qualquer pasta). Variáveis opcionais: JARVIS_PY (python.exe do venv do projeto) e JARVIS_TOOLS (pasta das ferramentas de build).
set "ROOT=%~dp0.."
for %%I in ("%ROOT%") do set "ROOT=%%~fI"

rem --- Python do venv do projeto ---
set "PY=%JARVIS_PY%"
if not defined PY for %%P in ("%ROOT%\.venv\Scripts\python.exe" "%ROOT%\..\.venv\Scripts\python.exe" "%ROOT%\..\..\jarvis_python_etapa8\jarvis\.venv\Scripts\python.exe") do if not defined PY if exist "%%~P" set "PY=%%~fP"
if not defined PY (
  echo [ERRO] Não achei o python.exe do venv do projeto. Procurei em: %ROOT%\.venv, %ROOT%\..\.venv e ..\..\jarvis_python_etapa8\jarvis\.venv
  echo        Defina JARVIS_PY=caminho\do\python.exe e rode de novo.
  exit /b 1
)

rem --- ferramentas de build (PyInstaller em pylib\, Inno Setup em inno\) ---
set "TOOLS=%JARVIS_TOOLS%"
if not defined TOOLS for %%T in ("%ROOT%\tools\build" "%ROOT%\ferramentas_build" "%ROOT%\..\ferramentas_build") do if not defined TOOLS if exist "%%~T\pylib\PyInstaller" set "TOOLS=%%~fT"
if not defined TOOLS (
  echo [ERRO] Não achei a pasta ferramentas_build com PyInstaller ^(pylib\PyInstaller^) e Inno Setup ^(inno\ISCC.exe^).
  echo        Nada é baixado por este script. Defina JARVIS_TOOLS ou peça ao responsável para instalar as ferramentas.
  exit /b 1
)
if not exist "%TOOLS%\pylib\PyInstaller" ( echo [ERRO] Falta o PyInstaller em %TOOLS%\pylib & exit /b 1 )
if not exist "%TOOLS%\inno\ISCC.exe" ( echo [ERRO] Falta o Inno Setup em %TOOLS%\inno\ISCC.exe & exit /b 1 )
set /p VER=<"%ROOT%\VERSION"
echo Jarvis %VER%  ^|  raiz: %ROOT%  ^|  python: %PY%  ^|  ferramentas: %TOOLS%

cd /d "%ROOT%"
set PYTHONDONTWRITEBYTECODE=1
set "PYTHONPATH=%TOOLS%\pylib"
if exist dist rmdir /s /q dist
if exist build_tmp rmdir /s /q build_tmp
"%PY%" -m PyInstaller packaging\jarvis.spec --noconfirm --distpath dist --workpath build_tmp || ( echo [ERRO] PyInstaller falhou & exit /b 1 )
"%TOOLS%\inno\ISCC.exe" /Odist packaging\jarvis.iss || ( echo [ERRO] Inno Setup falhou & exit /b 1 )
set "PYTHONPATH="
"%PY%" packaging\release.py || ( echo [ERRO] A conferência da versão falhou & exit /b 1 )
echo Pronto: releases\%VER%\
