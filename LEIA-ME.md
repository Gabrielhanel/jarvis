# Jarvis — pasta unificada

Esta é a pasta de trabalho única do Jarvis (versão **0.1.3**). Ela reúne o que antes estava espalhado
em `jarvis_python_etapa8\jarvis` (original) e `jarvis_fase2_trabalho_…` (cópia de trabalho). As duas pastas antigas
**não foram alteradas nem apagadas**; esta é uma cópia consolidada.

## Como rodar

```cmd
cd <pasta onde está o projeto>
.venv\Scripts\python.exe main.py
```

## Como gerar o instalador

```cmd
packaging\build.cmd
```
Sai em `releases\<versão>\Jarvis-Setup.exe` (+ `.sha256`). Detalhes em `packaging\LEIA-ME.md`.
Nada é baixado pelo script; PyInstaller e Inno Setup já estão em `tools\build`.

## O que tem em cada pasta

| Pasta / arquivo | Conteúdo |
|---|---|
| `app\`, `main.py`, `tests\`, `scripts\` | código do aplicativo e testes |
| `assets\models\` | modelos de voz (Whisper medium + Kokoro, ~1,8 GB). **Não vão no instalador** |
| `assets\icon\` | ícone do aplicativo |
| `data\`, `.env` | **seus dados reais** (banco, configurações, chaves). Nunca vão no instalador nem para o Git |
| `.venv\` | ambiente Python (recriável com `requirements.txt`) |
| `releases\0.1.0`, `0.1.1`, `0.1.2`, `0.1.3` | instaladores já gerados + hash |
| `packaging\` | scripts de empacotamento (PyInstaller, Inno Setup, `build.cmd`) |
| `tools\build\` | PyInstaller e Inno Setup isolados |
| `3d\` | fontes e exportações do robô 3D (Blender) |
| `docs\` | decisões, riscos, testes e evidências, roadmap |
| `arquivo\` | histórico: linha de base da Fase 1, protótipo 3D, backup da Fase 3 e evidências/capturas |

## Cuidados

- `data\` e `.env` foram copiados byte a byte do original (hash conferido); o original continua intacto.
- Se mover esta pasta, o `.venv` continua funcionando (testado aqui), mas recriá-lo é o caminho seguro se algo falhar.
- Os instaladores procuram `assets\models` a partir de `releases\<versão>\` e oferecem copiar os modelos na instalação.
