; Inno Setup 6. Instala POR USUÁRIO (sem administrador), com atalhos e desinstalador. A versão vem do arquivo VERSION.
; O desinstalador NÃO apaga %APPDATA%\Jarvis (dados, chave e modelos do usuário). Não leva .env, banco, settings, logs nem modelos:
; os modelos de voz podem ser COPIADOS (nunca baixados) de uma pasta que o usuário escolhe, para %APPDATA%\Jarvis\models.
; Para testes silenciosos: /ModelsDir="pasta" e /ModelsTarget="destino".
#define Versao Trim(FileRead(FileOpen("..\VERSION")))
[Setup]
AppId={{6C1F6B7E-3B9A-4E57-9D3A-4A1E0C2F7A11}
AppName=Jarvis
AppVersion={#Versao}
AppVerName=Jarvis {#Versao}
AppPublisher=Jarvis
DefaultDirName={localappdata}\Programs\Jarvis
DefaultGroupName=Jarvis
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputBaseFilename=Jarvis-Setup
SetupIconFile=..\assets\icon\jarvis.ico
UninstallDisplayIcon={app}\Jarvis.exe
Compression=lzma2/fast
SolidCompression=no
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64compatible
; atualizar com o Jarvis aberto (inclusive na bandeja): o instalador pede para fechar o programa e o fecha, em vez de falhar com "arquivo em uso"
CloseApplications=yes
RestartApplications=no
[Languages]
Name: "ptbr"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"
[Files]
Source: "..\dist\Jarvis\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion
; modelos de voz: só o necessário, copiados de uma pasta local (se o usuário pediu) e nunca removidos pelo desinstalador
Source: "{code:ModelsSrc}\faster-whisper-medium\*"; DestDir: "{code:ModelsDst}\faster-whisper-medium"; Excludes: ".cache"; Flags: external recursesubdirs createallsubdirs onlyifdoesntexist uninsneveruninstall; Check: ShouldCopyModels
Source: "{code:ModelsSrc}\kokoro\kokoro-v1.0.onnx"; DestDir: "{code:ModelsDst}\kokoro"; Flags: external onlyifdoesntexist uninsneveruninstall; Check: ShouldCopyModels
Source: "{code:ModelsSrc}\kokoro\voices-v1.0.bin"; DestDir: "{code:ModelsDst}\kokoro"; Flags: external onlyifdoesntexist uninsneveruninstall; Check: ShouldCopyModels
[Icons]
Name: "{autoprograms}\Jarvis"; Filename: "{app}\Jarvis.exe"; IconFilename: "{app}\Jarvis.exe"
Name: "{autodesktop}\Jarvis"; Filename: "{app}\Jarvis.exe"; Tasks: desktopicon
[Tasks]
Name: "desktopicon"; Description: "Criar um atalho na área de trabalho"; GroupDescription: "Atalhos:"; Flags: unchecked
Name: "startup"; Description: "Iniciar o Jarvis com o Windows"; GroupDescription: "Inicialização:"; Flags: unchecked
[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "Jarvis"; ValueData: """{app}\Jarvis.exe"""; Flags: uninsdeletevalue; Tasks: startup
[Run]
Filename: "{app}\Jarvis.exe"; Description: "Abrir o Jarvis"; Flags: nowait postinstall skipifsilent
[Code]
var
  OptionPage: TInputOptionWizardPage;
  DirPage: TInputDirWizardPage;
  InfoText: TNewStaticText;

function ModelsDst(Param: String): String;
begin
  Result := ExpandConstant('{param:ModelsTarget|{userappdata}\Jarvis\models}');
end;

function HasModels(Dir: String): Boolean;
begin
  Result := FileExists(Dir + '\faster-whisper-medium\model.bin') and FileExists(Dir + '\kokoro\kokoro-v1.0.onnx')
        and FileExists(Dir + '\kokoro\voices-v1.0.bin');
end;

function DirSize(Dir: String): Int64;
var
  FR: TFindRec;
begin
  Result := 0;
  if FindFirst(Dir + '\*', FR) then
  try
    repeat
      if (FR.Name <> '.') and (FR.Name <> '..') then
      begin
        if (FR.Attributes and FILE_ATTRIBUTE_DIRECTORY) <> 0 then
          Result := Result + DirSize(Dir + '\' + FR.Name)
        else
          Result := Result + Int64(FR.SizeHigh) * 4294967296 + Int64(FR.SizeLow);
      end;
    until not FindNext(FR);
  finally
    FindClose(FR);
  end;
end;

function NeededSize(Dir: String): Int64;
begin
  Result := DirSize(Dir + '\faster-whisper-medium');
  Result := Result + DirSize(Dir + '\kokoro');
end;

function GBText(Bytes: Int64): String;
begin
  Result := Format('%.1f GB', [Bytes / 1073741824.0]);
end;

function FindModelsNearby(): String;
var
  Profile: String;
begin
  Result := '';
  Profile := GetEnv('USERPROFILE');
  if HasModels(ExpandFileName(ExpandConstant('{src}') + '\..\..\assets\models')) then
    Result := ExpandFileName(ExpandConstant('{src}') + '\..\..\assets\models')
  else if HasModels(ExpandConstant('{src}') + '\models') then
    Result := ExpandConstant('{src}') + '\models'
  else if HasModels(Profile + '\Downloads\Jarvis\assets\models') then
    Result := Profile + '\Downloads\Jarvis\assets\models'
  else if HasModels(Profile + '\Downloads\jarvis_python_etapa8\jarvis\assets\models') then
    Result := Profile + '\Downloads\jarvis_python_etapa8\jarvis\assets\models';
end;

function CopyChosen(): Boolean;
begin
  if ExpandConstant('{param:ModelsDir|}') <> '' then
    Result := True
  else if WizardSilent then
    Result := False  { instalação silenciosa nunca copia sozinha }
  else
    Result := Assigned(OptionPage) and OptionPage.Values[0];
end;

function ModelsSrc(Param: String): String;
begin
  if ExpandConstant('{param:ModelsDir|}') <> '' then
    Result := ExpandConstant('{param:ModelsDir|}')
  else if Assigned(DirPage) then
    Result := DirPage.Values[0]
  else
    Result := '';
end;

function ShouldCopyModels: Boolean;
begin
  Result := CopyChosen() and (ModelsSrc('') <> '') and HasModels(ModelsSrc(''));
end;

procedure InitializeWizard;
var
  Found: String;
begin
  Found := FindModelsNearby();
  OptionPage := CreateInputOptionPage(wpSelectTasks, 'Modelos de voz',
    'O Jarvis usa modelos de voz (cerca de 1,8 GB) que não vêm dentro do instalador.',
    'Escolha o que fazer. Nada é baixado da internet.', True, False);
  OptionPage.Add('Copiar os modelos de uma pasta do meu computador para a pasta do Jarvis');
  OptionPage.Add('Pular e configurar depois (o Jarvis funciona por texto até lá)');
  if Found <> '' then OptionPage.Values[0] := True else OptionPage.Values[1] := True;

  DirPage := CreateInputDirPage(OptionPage.ID, 'Pasta dos modelos de voz',
    'Onde estão os modelos?', 'Escolha a pasta que contém “faster-whisper-medium” e “kokoro”.', False, '');
  DirPage.Add('');
  if Found <> '' then DirPage.Values[0] := Found;
  InfoText := TNewStaticText.Create(DirPage);
  InfoText.Parent := DirPage.Surface;
  InfoText.Top := DirPage.Edits[0].Top + DirPage.Edits[0].Height + 24;
  InfoText.Width := DirPage.SurfaceWidth;
  InfoText.WordWrap := True;
  InfoText.AutoSize := True;
end;

function ShouldSkipPage(PageID: Integer): Boolean;
begin
  Result := False;
  if Assigned(DirPage) and (PageID = DirPage.ID) then
    Result := not OptionPage.Values[0];
end;

procedure CurrentPageChanged(CurPageID: Integer);
begin
  if Assigned(DirPage) and (CurPageID = DirPage.ID) then
    if HasModels(DirPage.Values[0]) then
      InfoText.Caption := 'Modelos encontrados. Tamanho a copiar: ' + GBText(NeededSize(DirPage.Values[0])) + '. Destino: ' + ModelsDst('')
    else
      InfoText.Caption := 'Essa pasta ainda não tem os modelos (precisa de faster-whisper-medium\model.bin e kokoro\kokoro-v1.0.onnx e voices-v1.0.bin).';
end;

function NextButtonClick(CurPageID: Integer): Boolean;
var
  Need, Free, Total: Int64;
begin
  Result := True;
  if Assigned(DirPage) and (CurPageID = DirPage.ID) then
  begin
    if not HasModels(DirPage.Values[0]) then
    begin
      MsgBox('Essa pasta não tem os modelos. Escolha a que contém “faster-whisper-medium” e “kokoro”, ou volte e escolha “Pular”.', mbError, MB_OK);
      Result := False;
      Exit;
    end;
    Need := NeededSize(DirPage.Values[0]);
    ForceDirectories(ModelsDst(''));
    if GetSpaceOnDisk64(ExtractFileDrive(ModelsDst('')) + '\', Free, Total) and (Free < Need + Need div 20) then
    begin
      MsgBox('Espaço insuficiente: são necessários ' + GBText(Need) + ' e há ' + GBText(Free) + ' livres no disco de destino.', mbError, MB_OK);
      Result := False;
    end;
  end;
end;
