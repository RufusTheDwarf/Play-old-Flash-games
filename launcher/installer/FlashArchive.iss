; SPDX-License-Identifier: GPL-3.0-or-later
#ifndef AppVersion
  #define AppVersion "0.1.0"
#endif
#ifndef Payload
  #define Payload "..\dist\FlashArchive"
#endif
#define AppPublisher "Onlyrutsuu"

[Setup]
AppId={{3DD94C25-AD7E-44FA-8B13-EF0B615D1B5D}
AppName=Flash Archive
AppVersion={#AppVersion}
AppVerName=Flash Archive {#AppVersion}
AppPublisher={#AppPublisher}
AppCopyright=Copyright (C) 2026 Onlyrutsuu (RufusTheDwarf)
AppPublisherURL=https://github.com/RufusTheDwarf
AppSupportURL=https://github.com/RufusTheDwarf/Play-old-Flash-games/issues
AppUpdatesURL=https://github.com/RufusTheDwarf/Play-old-Flash-games/releases
DefaultDirName={localappdata}\Programs\FlashArchive
DefaultGroupName=Flash Archive
DisableProgramGroupPage=yes
DisableWelcomePage=no
DisableDirPage=no
PrivilegesRequired=lowest
ArchitecturesAllowed=x64os
ArchitecturesInstallIn64BitMode=x64os
MinVersion=10.0.17763
WizardStyle=classic light
WizardImageFile=wizard.bmp
WizardSmallImageFile=wizard-small.bmp
SetupIconFile=..\flasharchive\assets\flasharchive.ico
UninstallDisplayIcon={app}\FlashArchive.exe
LicenseFile=..\..\LICENSE
OutputDir=..\dist
OutputBaseFilename=FlashArchive-Setup
Compression=lzma2
SolidCompression=yes
VersionInfoVersion={#AppVersion}
VersionInfoCompany={#AppPublisher}
VersionInfoDescription=Flash Archive Setup
VersionInfoCopyright=Copyright (C) 2026 Onlyrutsuu (RufusTheDwarf)
VersionInfoProductName=Flash Archive
CloseApplications=yes
RestartApplications=no

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "french"; MessagesFile: "compiler:Languages\French.isl"

[CustomMessages]
english.Preparing=Preparing installation...
english.PathTooLong=Choose a shorter installation folder (172 characters or fewer).
english.Copying=Copying application files...
english.Runtime=Installing Ruffle runtime...
english.Shortcuts=Registering shortcuts...
english.Finalizing=Finalizing installation...
english.Payload=Installed components%n    Flash Archive Launcher and Ruffle Desktop%n%nStart menu%n    Flash Archive
english.NoDesktop=Desktop shortcut: none
english.Repo=Visit the Flash Archive project on GitHub
french.Preparing=Préparation de l’installation...
french.PathTooLong=Choisissez un dossier d’installation plus court (172 caractères maximum).
french.Copying=Copie des fichiers du programme...
french.Runtime=Installation du moteur Ruffle...
french.Shortcuts=Création des raccourcis...
french.Finalizing=Finalisation de l’installation...
french.Payload=Composants installés%n    Flash Archive Launcher et Ruffle Desktop%n%nMenu Démarrer%n    Flash Archive
french.NoDesktop=Raccourci Bureau : aucun
french.Repo=Voir le projet Flash Archive sur GitHub

[Messages]
english.WelcomeLabel1=Welcome to Flash Archive
english.WelcomeLabel2=Desktop Edition {#AppVersion}.%n%nBrowse the Flash Archive catalog and play compatible games with the included Ruffle player.%n%nThe golden age of browser gaming.
english.FinishedLabel=Flash Archive is ready. Open the library and choose Download to get your first game.%n%nThank you for installing Flash Archive.
french.WelcomeLabel1=Bienvenue dans Flash Archive
french.WelcomeLabel2=Desktop Edition {#AppVersion}.%n%nParcourez le catalogue Flash Archive et jouez aux titres compatibles avec le lecteur Ruffle inclus.%n%nThe golden age of browser gaming.
french.FinishedLabel=Flash Archive est prêt. Ouvrez la bibliothèque et cliquez sur Download pour télécharger votre premier jeu.%n%nMerci d'avoir installé Flash Archive.

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "wizard-banner.bmp"; Flags: dontcopy
Source: "wizard-finish.bmp"; Flags: dontcopy
Source: "{#Payload}\*"; Excludes: "runtime\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs; BeforeInstall: SetPhase('Copying')
Source: "{#Payload}\runtime\*"; DestDir: "{app}\runtime"; Flags: ignoreversion recursesubdirs createallsubdirs; BeforeInstall: SetPhase('Runtime')

[Icons]
Name: "{group}\Flash Archive"; Filename: "{app}\FlashArchive.exe"; BeforeInstall: SetPhase('Shortcuts')
Name: "{group}\{cm:UninstallProgram,Flash Archive}"; Filename: "{uninstallexe}"
Name: "{userdesktop}\Flash Archive"; Filename: "{app}\FlashArchive.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\FlashArchive.exe"; Description: "{cm:LaunchProgram,Flash Archive}"; Flags: nowait postinstall skipifsilent
Filename: "https://github.com/RufusTheDwarf/Play-old-Flash-games"; Description: "{cm:Repo}"; Flags: shellexec nowait postinstall skipifsilent unchecked

[Code]
var
  Banner: TBitmapImage;
  Phase: TNewStaticText;
  LastPhase: String;

procedure SetPhase(Key: String);
begin
  if LastPhase <> Key then begin
    LastPhase := Key;
    Phase.Caption := CustomMessage(Key);
    Log(Phase.Caption);
  end;
end;

procedure InitializeWizard;
begin
  ExtractTemporaryFile('wizard-banner.bmp');
  ExtractTemporaryFile('wizard-finish.bmp');
  WizardForm.WizardBitmapImage2.Bitmap.LoadFromFile(ExpandConstant('{tmp}\wizard-finish.bmp'));
  WizardForm.WizardBitmapImage2.Stretch := True;
  Banner := TBitmapImage.Create(WizardForm);
  Banner.Parent := WizardForm.MainPanel;
  Banner.Bitmap.LoadFromFile(ExpandConstant('{tmp}\wizard-banner.bmp'));
  Banner.Width := ScaleX(144);
  Banner.Height := ScaleY(38);
  Banner.Left := WizardForm.MainPanel.ClientWidth - Banner.Width - ScaleX(10);
  Banner.Top := ScaleY(7);
  Banner.Anchors := [akTop, akRight];
  Banner.Stretch := True;
  WizardForm.WizardSmallBitmapImage.Visible := False;
  WizardForm.PageNameLabel.Width := Banner.Left - WizardForm.PageNameLabel.Left - ScaleX(10);
  WizardForm.PageDescriptionLabel.Width := Banner.Left - WizardForm.PageDescriptionLabel.Left - ScaleX(10);

  Phase := TNewStaticText.Create(WizardForm);
  Phase.Parent := WizardForm.InstallingPage;
  Phase.Left := WizardForm.ProgressGauge.Left;
  Phase.Top := WizardForm.ProgressGauge.Top + WizardForm.ProgressGauge.Height + ScaleY(10);
  Phase.Font.Style := [fsBold];
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  Result := '';
  { Test-AppPackage enforces a maximum suffix of 87 UTF-16 units. }
  if Length(ExpandConstant('{app}')) > 172 then
    Result := CustomMessage('PathTooLong');
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssInstall then SetPhase('Preparing');
  if CurStep = ssPostInstall then SetPhase('Finalizing');
end;

function UpdateReadyMemo(Space, NewLine, MemoUserInfoInfo, MemoDirInfo,
  MemoTypeInfo, MemoComponentsInfo, MemoGroupInfo, MemoTasksInfo: String): String;
begin
  Result := CustomMessage('Payload');
  StringChangeEx(Result, '%n', NewLine, True);
  Result := MemoDirInfo + NewLine + NewLine + Result;
  if MemoTasksInfo <> '' then
    Result := Result + NewLine + NewLine + MemoTasksInfo
  else
    Result := Result + NewLine + NewLine + CustomMessage('NoDesktop');
end;
