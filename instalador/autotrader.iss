; Inno Setup: transforma o AutoTrader.exe do PyInstaller num instalador unico.
; O cliente baixa um arquivo so, abre, e o programa fica instalado.

#define Nome "AutoTrader"
#ifndef Versao
  #define Versao "1.0.0"
#endif
#define Publicador "AutoTrader"
#define Exe "AutoTrader.exe"

[Setup]
AppId={{9E8B4C21-7A3D-4C56-9B2E-AT0000000001}
AppName={#Nome}
AppVersion={#Versao}
AppVerName={#Nome} {#Versao}
AppPublisher={#Publicador}
DefaultDirName={autopf}\{#Nome}
DefaultGroupName={#Nome}
DisableProgramGroupPage=yes
OutputDir=..\dist
OutputBaseFilename={#Nome}-{#Versao}-instalador
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesInstallIn64BitMode=x64compatible
UninstallDisplayName={#Nome} {#Versao}
; Nao apagar dado do cliente ao desinstalar: os robos dele ficam em %APPDATA%\AutoTrader
UsePreviousAppDir=yes

[Languages]
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "desktopicon"; Description: "Criar atalho na area de trabalho"; GroupDescription: "Atalhos:"

[Files]
Source: "..\dist\{#Exe}"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\LEIAME-INSTALACAO.txt"; DestDir: "{app}"; Flags: ignoreversion isreadme

[Icons]
Name: "{group}\{#Nome}"; Filename: "{app}\{#Exe}"
Name: "{group}\Desinstalar o {#Nome}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#Nome}"; Filename: "{app}\{#Exe}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#Exe}"; Description: "Abrir o {#Nome} agora"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
; so o que o programa instalou; os robos e estrategias do cliente ficam
Type: filesandordirs; Name: "{app}\_internal"
