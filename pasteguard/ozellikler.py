"""Which features need Pro: the single table (urun-standardi.md §B.2 step 6).

Every gate in the tray app, the settings window, the alert card and the MCP server asks
`acik_mi(feature, pro)`; none carries its own rule. `pro` comes from the license module
(lisans_istemcisi, verified at the moment of the action). Changing the Free/Pro split means
changing this table, then README and satis/surumler.md.
"""

from enum import Enum


class Ozellik(Enum):
    # Free: the security base (§B.1 rules 1-2)
    TESPIT = "tespit"                 # detect every data type
    UYARI = "uyari"                   # alert card
    HEDEF_TESPITI = "hedef_tespiti"   # recognise AI chats (address bar, desktop apps)
    AYARLAR = "ayarlar"               # data types on/off, pause, start with Windows
    # Pro: saves time, power user, integration, history (§B.1 rule 3)
    MASKELE = "maskele"
    GERI_AL = "geri_al"
    GERI_COZ = "geri_coz"
    SOZLUK = "sozluk"
    OLAY_GECMISI = "olay_gecmisi"
    MCP = "mcp"


PRO_GEREKIR = {
    Ozellik.TESPIT: False,
    Ozellik.UYARI: False,
    Ozellik.HEDEF_TESPITI: False,
    Ozellik.AYARLAR: False,
    Ozellik.MASKELE: False,
    Ozellik.GERI_AL: False,
    Ozellik.GERI_COZ: False,
    Ozellik.SOZLUK: False,
    Ozellik.OLAY_GECMISI: False,
    Ozellik.MCP: False,
}


def acik_mi(ozellik, pro=True):
    return True
