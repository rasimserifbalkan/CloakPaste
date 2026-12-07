; CloakPaste installer (the product was called PasteGuard until 2026-09-29): only this product's identity (proje-baslama-talimatlari.md 8.3.5). Everything
; else - languages, version check, upgrade, closing a running copy, "delete data too?" (default No,
; never in a silent uninstall), the device seat note - comes from the shared template
; gelkansoft.iss next to this file (koruma/kurulum, copied unchanged).
;
; Built by araclar/derle.py after the exe is signed, verified and smoke-tested:
;   ISCC.exe /DSurum=<version> /DKaynak=<CloakPaste.dist> /DCiktiAdi=... /DLisanslar=... araclar\kurulum.iss
;
; Per-user install (8.3.1): nothing in CloakPaste needs admin rights. Never touched by install or
; uninstall: the user's Claude Desktop MCP configuration (%APPDATA%\Claude\claude_desktop_config.json).

#define UrunAdi "CloakPaste"
#define UrunExe "CloakPaste.exe"
; [M] Permanent, exactly as first written (upgrades and uninstall find the installation by it).
#define AppId "{{4CBC59B2-E1C2-4E3E-A172-46D3AA6FF511}"
#define SiteKodu "cloakpaste"
#define KurulumTuru "kullanici"
; HKCU Run value "CloakPaste" = "<app>\CloakPaste.exe": the same value pasteguard/sistem/baslangic.py
; writes, so the Settings switch shows the installer's choice.
#define Baslangic "run"
; 5.16.5 one-click activation: registers gelkansoft-cloakpaste:// (removed on uninstall); the program
; only fills the License page with the key, the user presses Activate.
#define EtkinlestirmeBagi

#include "gelkansoft.iss"
[Code]
// --- CloakPaste's own cleanup (next to the template's events, not instead of them) ---
// The comtypes wrapper cache the program keeps in its data folder (pasteguard/sistem/adres.py) is not
// user data: removed on every uninstall, whatever the answer to "delete my data too?".
<event('CurUninstallStepChanged')>
procedure CloakPasteOnbellekTemizligi(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usPostUninstall then
    DelTree(ExpandConstant('{localappdata}\{#VeriAdi}\comtypes_cache'), True, True, True);
end;
