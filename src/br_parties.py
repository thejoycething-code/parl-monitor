"""Brazil's parties: the short name and a colour for a party tag (29 October
2026, the Brazil Ministers, Elections and Constituencies pages). The names
are the TSE's siglas (SG_PARTIDO in its open-data files) and the Câmara's and
the Senate's (br_members.party), which differ only in a few spellings
('PC do B' / 'PCdoB', 'SOLIDARIEDADE' / 'Solidariedade'). The colours are the
site's own, chosen to tell the larger parties apart, not the parties' brands.
A party not listed is drawn grey with its own sigla.

Parties merged or renamed since 2018 keep their own sigla on the results of
their day (PSL and DEM in 2018, before União Brasil; PR, before PL): a result
is never re-labelled to today's party. FORMER names the full name of each.

    info(sigla) -> (colour, short, full)
"""

from __future__ import annotations

GREY = "#5B6770"
PARTIES = {
    "PT": ("#C4122F", "Partido dos Trabalhadores"),
    "PL": ("#0F2F7A", "Partido Liberal"),
    "UNIÃO": ("#1E88E5", "União Brasil"),
    "PP": ("#64B5F6", "Progressistas"),
    "MDB": ("#2E7D32", "Movimento Democrático Brasileiro"),
    "PSD": ("#F9A825", "Partido Social Democrático"),
    "REPUBLICANOS": ("#00838F", "Republicanos"),
    "PSB": ("#F4511E", "Partido Socialista Brasileiro"),
    "PDT": ("#8E2430", "Partido Democrático Trabalhista"),
    "PSDB": ("#3949AB", "Partido da Social Democracia Brasileira"),
    "PSOL": ("#7B1FA2", "Partido Socialismo e Liberdade"),
    "PODE": ("#26A69A", "Podemos"),
    "AVANTE": ("#FF7043", "Avante"),
    "SOLIDARIEDADE": ("#FF8F00", "Solidariedade"),
    "CIDADANIA": ("#EC407A", "Cidadania"),
    "PCdoB": ("#B71C1C", "Partido Comunista do Brasil"),
    "PV": ("#7CB342", "Partido Verde"),
    "NOVO": ("#E65100", "Partido Novo"),
    "REDE": ("#00A86B", "Rede Sustentabilidade"),
    "PRD": ("#1A237E", "Partido Renovação Democrática"),
    "AGIR": ("#546E7A", "Agir"),
    "DC": ("#4E342E", "Democracia Cristã"),
    "PMB": ("#AD1457", "Partido da Mulher Brasileira"),
    "MOBILIZA": ("#6D4C41", "Mobiliza"),
    "PRTB": ("#33691E", "Partido Renovador Trabalhista Brasileiro"),
    "MISSÃO": ("#8D6E63", "Partido Missão"),
    # Before the mergers and renamings of 2019-2024, on the results of their day.
    "PSL": ("#0D47A1", "Partido Social Liberal"),
    "DEM": ("#4FC3F7", "Democratas"),
    "PR": ("#283593", "Partido da República"),
    "PRB": ("#00838F", "Partido Republicano Brasileiro"),
    "PPS": ("#EC407A", "Partido Popular Socialista"),
    "PTB": ("#5D4037", "Partido Trabalhista Brasileiro"),
    "PSC": ("#00695C", "Partido Social Cristão"),
    "PROS": ("#EF6C00", "Partido Republicano da Ordem Social"),
    "PATRIOTA": ("#1B5E20", "Patriota"),
    "PHS": ("#795548", "Partido Humanista da Solidariedade"),
    "PRP": ("#455A64", "Partido Republicano Progressista"),
    "PTC": ("#546E7A", "Partido Trabalhista Cristão"),
    "PMN": ("#827717", "Partido da Mobilização Nacional"),
    "PPL": ("#6A1B9A", "Partido Pátria Livre"),
    "S/PARTIDO": (GREY, "Sem partido"),
}
# Other spellings of the same parties (the Congress's, older TSE files).
ALIASES = {
    "PC do B": "PCdoB", "PCDOB": "PCdoB", "UNIAO": "UNIÃO", "União": "UNIÃO", "UNIÃO BRASIL": "UNIÃO",
    "Solidariedade": "SOLIDARIEDADE", "SD": "SOLIDARIEDADE", "Republicanos": "REPUBLICANOS",
    "Podemos": "PODE", "PODEMOS": "PODE", "Novo": "NOVO", "Cidadania": "CIDADANIA", "Avante": "AVANTE",
    "PMDB": "MDB", "Patriota": "PATRIOTA", "PATRI": "PATRIOTA", "Rede": "REDE", "Agir": "AGIR", "MISSAO": "MISSÃO",
    "S.PART.": "S/PARTIDO", "S.Part.": "S/PARTIDO", "SEM PARTIDO": "S/PARTIDO",
}
# Merged or renamed since 2018 (for a note on the page; results keep their own sigla).
FORMER = {"PSL": "merged with DEM into União Brasil, 2022", "DEM": "merged with PSL into União Brasil, 2022",
          "PR": "renamed Partido Liberal (PL), 2019", "PRB": "renamed Republicanos, 2019",
          "PPS": "renamed Cidadania, 2019", "PMDB": "renamed MDB, 2017",
          "PTB": "merged with Patriota into PRD, 2023", "PATRIOTA": "merged with PTB into PRD, 2023",
          "PROS": "merged into Solidariedade, 2023", "PSC": "merged into Podemos, 2023",
          "PTC": "renamed Agir, 2022", "PHS": "merged into Podemos, 2019", "PRP": "merged into Patriota, 2019",
          "PPL": "merged into PCdoB, 2019"}


def canonical(sigla):
    sigla = " ".join((sigla or "").split())
    return ALIASES.get(sigla, ALIASES.get(sigla.upper(), sigla))


def info(sigla, full_name=None):
    """(colour, short, full) for a sigla, grey when unknown (with the TSE's
    own full name where the caller has it)."""
    short = canonical(sigla)
    colour, full = PARTIES.get(short, (GREY, full_name or short))
    return colour, short, full
