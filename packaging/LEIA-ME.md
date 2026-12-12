# Gerar o pacote do Jarvis (executável + instalador)

Tudo acontece dentro da cópia de trabalho; nada é instalado no seu computador e nada é baixado pelos scripts.

## Pré-requisitos (já presentes na cópia de trabalho)
- `tools\build\pylib` com o **PyInstaller** e `tools\build\inno` com o **Inno Setup** (instalados uma vez, por usuário, isolados).
- O `python.exe` do venv do projeto (com PySide6, faster-whisper etc.).
- Se faltar algo, o `build.cmd` para com uma mensagem clara. Ele **não baixa** nada.

## Passo a passo
1. Atualize o número em `VERSION` (única fonte: app, PyInstaller e instalador leem esse arquivo).
2. Rode a suíte de testes: `python -m unittest discover -s tests -t .` (tudo verde).
3. Rode `packaging\build.cmd` (de qualquer pasta). Ele acha sozinho a raiz do projeto, o Python do venv e `tools\build`.
   Opcional: `JARVIS_PY` (caminho do python.exe) e `JARVIS_TOOLS` (pasta de ferramentas) se estiverem em outro lugar.
4. Resultado em `releases\<versão>\`: `Jarvis-Setup.exe`, `Jarvis-Setup.exe.sha256` e `NOTA.txt`. `dist\` e `build_tmp\` são só área de trabalho.
5. O próprio build confere o conteúdo (`packaging\release.py`): falha se houver `.env`, banco, `settings.json`, logs, chave ou modelos de voz no pacote, ou qualquer arquivo com conteúdo idêntico (hash) a um dos seus em `data\`/`.env`.

## Lista de verificação antes de cada versão
- [ ] `VERSION` atualizado e testes verdes.
- [ ] `build.cmd` terminou sem erro e a conferência de conteúdo disse OK.
- [ ] **Instalação limpa em pasta temporária:** `Jarvis-Setup.exe /VERYSILENT /DIR=<pasta temporária>` e abrir o `Jarvis.exe` instalado (com `APPDATA` apontando para uma pasta temporária): abre, mostra o robô 3D e fecha com código 0.
- [ ] **Desinstalação:** `unins000.exe /VERYSILENT`: some a pasta, o atalho do Menu Iniciar e a chave de desinstalação do registro; `%APPDATA%\Jarvis` (dados, chave, modelos) continua.
- [ ] Confirmar que `.env`, `data\`, banco, chave (`api_key.dpapi`), logs e modelos **não** estão em `dist\Jarvis` (o `release.py` faz por nome e por hash).
- [ ] O `.sha256` confere: `certutil -hashfile releases\<versão>\Jarvis-Setup.exe SHA256`.

## Onde o programa instalado guarda e procura as coisas
- Programa: `%LOCALAPPDATA%\Programs\Jarvis` (somente leitura).
- Dados, banco, configurações, logs e chave de API (protegida por DPAPI): `%APPDATA%\Jarvis\`. O `.env`, se existir: `%APPDATA%\Jarvis\.env`.
- **Modelos de voz** (~1,8 GB, fora do instalador). O app procura, nesta ordem, o caminho definido em ⚙ Configurações › Voz, `<programa>\assets\models` e `%APPDATA%\Jarvis\models`.
  - **No instalador (pt-BR), etapa “Modelos de voz”:** (a) *copiar de uma pasta do computador* — ele detecta sozinho `assets\models` ao lado do instalador (`..\..`), `Downloads\Jarvis` e `Downloads\jarvis_python_etapa8\jarvis`, mostra o tamanho a copiar e confere o espaço livre antes de seguir — ou (b) *pular e configurar depois*. Copia **só o necessário** (`faster-whisper-medium` sem `.cache`, mais `kokoro-v1.0.onnx` e `voices-v1.0.bin`) para `%APPDATA%\Jarvis\models`, sem sobrescrever o que já existe, e o desinstalador nunca os apaga. Nada é baixado.
  - **Instalação silenciosa:** nunca copia sozinha. Para testar: `/ModelsDir="pasta"` (origem) e `/ModelsTarget="pasta"` (destino alternativo).
  - **No app**, quando falta o modelo aparece uma faixa com **Escolher pasta dos modelos** (grava o caminho nas configurações, sem copiar), **Copiar para a pasta do Jarvis** (com progresso e cancelamento) e **Depois**; digitar continua funcionando. Depois de qualquer das duas, feche e abra o Jarvis. A paleta (Ctrl+K) também tem “Abrir a pasta dos modelos de voz”.
- **Modo inicial:** o app **instalado** começa no modo **LOCAL** (sem IA externa) numa instalação nova. Trocar para EQUILIBRADO é decisão do usuário (⚙ Configurações). Quem já abriu uma versão anterior mantém o modo que já estava gravado.

## Limitações conhecidas
- Instalador **sem assinatura digital**: o SmartScreen do Windows avisa (“Windows protegeu o computador”); é preciso “Mais informações › Executar assim mesmo”.
- Programas feitos com PyInstaller às vezes recebem **alertas falsos** de antivírus.
- Tamanho: instalador ~248 MB; instalado ~725 MB (medido) (inclui bibliotecas Qt que o app não usa, ex.: WebEngine ~200 MB; dá para reduzir).
- Não testado em máquina limpa, sem Python e sem o ambiente de desenvolvimento.
- A etapa de modelos do assistente (telas com o mouse) não foi exercitada por automação: testei a lógica por instalação silenciosa com pastas simuladas e a compilação do script. A tela deve ser conferida a olho na primeira instalação de cada versão.
