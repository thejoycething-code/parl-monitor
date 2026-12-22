"""Spanish chambers whose sittings James Bot takes from the chamber's own YouTube channel, 4 December 2026.

Chris, 4 December 2026 (12:48): "If they're live on YouTube we can go for those". The chambers' own sites
turn our requests away or give no speech times, so for the chambers whose OWN channel carries their sittings
the speech is found and fetched there:

    Asamblea Regional de Murcia       UCGWt3Hunyq2i8Qso_de8x5g   "20261111 SESIÓN PLENARIA"
    Parlament de les Illes Balears    UCpLm25L3R1VVOQDFiSCCmDA   "PLE DEL PARLAMENT de dia 17/11/2026 ..."
    Parlament de Catalunya            UCeaOTM-Usz7hp4t43t6Kt2A   "Plens 03/12/26 09:00"
    Cortes de Castilla-La Mancha      UCnv_UB9qXkE8YWpDOp6_p2g   "Sesión Plenaria - 3/12/2026"

(The Senado's channel UCvux6CMNQuTBRZn3aaoTH7w carries only its institutional acts, the Parlamento de
Navarra's only old television programmes, and no channel of the Parlamento de Galicia was found: those three
stay on the attached file.)

A speech is found by the chair: the sitting's automatic captions (yt-dlp, json3) carry every "tiene la
palabra" / "té la paraula", and a turn is the member's when their surname comes just before it with no
president or minister named after it; it runs to the next one. Only that stretch is fetched: the two
renditions' own URLs (yt-dlp -g) are read by ffmpeg from the second asked for, both re-encoded, so the sound
stays on the picture (not --download-sections, whose copied sound ran late: src/hlsfetch.cut_window).
"""

import datetime
import difflib
import glob
import json
import os
import re
import shutil
import subprocess
import tempfile
import time

from src import es_video as ev

CHANNELS = {
    "es-mu": ("UCGWt3Hunyq2i8Qso_de8x5g", "Asamblea Regional de Murcia", "es"),
    "es-ib": ("UCpLm25L3R1VVOQDFiSCCmDA", "Parlament de les Illes Balears", "es"),
    "es-ct": ("UCeaOTM-Usz7hp4t43t6Kt2A", "Parlament de Catalunya", "ca"),
    "es-cm": ("UCnv_UB9qXkE8YWpDOp6_p2g", "Cortes de Castilla-La Mancha", "es"),
    # 8 December 2026: "2026_12_03 Sesión Plenaria nº 22", captioned; "... del grupo Unidas por Extremadura.
    # Tiene usted la palabra."
    "es-ex": ("UCDRei0Imqv9iV8mHQdYwGdQ", "Asamblea de Extremadura", "es"),
    # 8 December 2026: "Sesión Plenaria,  jueves 10 de diciembre de 2026", captioned; the Mediateca link route
    # (es_video.LINKED) still works for a sitting sent by link
    "es-md": ("UCqACQgeFG_-PmQCn3tdAFpg", "Asamblea de Madrid", "es"),
    "au-nsw": ("UClgsVwcaQKkD9zikJKVH42g", "Parliament of New South Wales", "en"),
    "au-wa": ("UCky_PN1fexRYv7pKlMOO5Xg", "Parliament of Western Australia", "en"),
    "au-sa": ("UCs2P4izFb3Ue8yKK-TTwcCA", "Parliament of South Australia", "en"),
    # Argentina, 5 December 2026 (Chris: "Can we add Argentina and its provinces too"): each chamber's own
    # channel, keyed ar-<ISO 3166-2:AR letter>[-dip|-sen]; the chair names the member after "tiene la palabra"
    "ar-dip": ("UC5KfW9_wv4tqbIPgY8tMG-w", "Cámara de Diputados de la Nación", "es"),
    "ar-sen": ("UCStm2uvQKowSXrnCzTWAn6Q", "Senado de la Nación", "es"),
    "ar-c": ("UC6AHvTa7a-iAeZmcjnagPVQ", "Legislatura de la Ciudad de Buenos Aires", "es"),
    "ar-b-dip": ("UCQ75bCTMGKHlnGCJre2VDxQ", "Cámara de Diputados de la Provincia de Buenos Aires", "es"),
    "ar-b-sen": ("UC3uOQCIWR-nPgdzv-ZIdGdw", "Senado de la Provincia de Buenos Aires", "es"),
    "ar-k-dip": ("UCZFcNG6O6VeHBAL3PaIwp0Q", "Cámara de Diputados de Catamarca", "es"),
    "ar-h": ("UCQ0qn9ILr5BXj5Pw0x32bLA", "Cámara de Diputados del Chaco", "es"),
    "ar-u": ("UCZ8NnJma59nCU9Ijcw2p3pg", "Legislatura del Chubut", "es"),
    "ar-x": ("UCuBF5oa2wSvwj7EYHK2EOKQ", "Legislatura de Córdoba", "es"),
    "ar-w-dip": ("UCaKzoDdrgujAXRX83vAukqw", "Cámara de Diputados de Corrientes", "es"),
    "ar-w-sen": ("UCG53mcv5LYAOzJrLGnGTy-A", "Senado de Corrientes", "es"),
    "ar-e-sen": ("UCj0dNRrNFOyz5g-LoUEG8Mg", "Senado de Entre Ríos", "es"),
    "ar-p": ("UCFNa_SeBIdWqBlwJLN_XHbg", "Legislatura de Formosa", "es"),
    "ar-f": ("UCdVmZM0qL7qBF_n9Xr94ztA", "Legislatura de La Rioja", "es"),
    "ar-m-sen": ("UCCOUNrdFWrKAEWvHnCAPDcA", "Senado de Mendoza", "es"),
    "ar-n": ("UC3p0Vbh8o3rvK6GF9R-EoUA", "Cámara de Representantes de Misiones", "es"),
    "ar-q": ("UCe9zoG87bDXXNpd_7dRVWtg", "Legislatura del Neuquén", "es"),
    "ar-r": ("UCVpVCcU35rfgAb4etaDOqQg", "Legislatura de Río Negro", "es"),
    "ar-a-dip": ("UCsnG0KeevsvKUdMqZmoqs9A", "Cámara de Diputados de Salta", "es"),
    "ar-a-sen": ("UCtAVTuWAKFw8tUrcjHz57Yw", "Senado de Salta", "es"),
    "ar-j": ("UCdaBPf51idsbBbJ4yPmlucQ", "Cámara de Diputados de San Juan", "es"),
    "ar-d-dip": ("UCm2Wryf2GiBXWEjUHUJhEqw", "Cámara de Diputados de San Luis", "es"),
    "ar-z": ("UCNfsNMoyLSpczRgGbWyCTmA", "Legislatura de Santa Cruz", "es"),
    "ar-s-sen": ("UCg0Jjl-JBsFE8O2jwmDz6kA", "Senado de Santa Fe", "es"),
    "ar-v": ("UCUqi2Dzv3qPliJQsRw8al2w", "Legislatura de Tierra del Fuego", "es"),
    "ar-t": ("UCpg4_5EjXCt10wpqZZJEJZQ", "Legislatura de Tucumán", "es"),
    # the provinces found on 6 December 2026 (Chris: "Try and solve for all these now")
    "ar-y": ("UC4DBq_mP12clM1yNG6dseAQ", "Legislatura de Jujuy", "es"),
    "ar-l": ("UC1lFJeCgKA5m5fxgmk29ukw", "Cámara de Diputados de La Pampa", "es"),
    "ar-k-sen": ("UC2HnM2bfuyDnqg1BTeBd8Eg", "Senado de Catamarca", "es"),
    "ar-s-dip": ("UCucnisxBQzhz8J2xDDmHT8g", "Cámara de Diputados de Santa Fe", "es"),
    "ar-e-dip": ("UC_oaQGOSpuSk8huuosmQ_pQ", "Cámara de Diputados de Entre Ríos", "es"),
    "ar-m-dip": ("UCH6zl59pJxMTS_yTu3QDTOw", "Cámara de Diputados de Mendoza", "es"),
}
# The United States, 5 December 2026 (Chris: "I want US congress and all local legislatures too"): each state
# or territorial chamber whose own channel posts its floor sessions (docs/clip-options.md, the US states table).
# The chair recognises the member by name ("the chair recognizes Senator Smith", "Representative Lee, you are
# recognized"); Puerto Rico's chairs say "tiene la palabra" like Spain's.
US_CHANNELS = {
    "us-ga-house": ("UCv17R5VZDLw8m4QRWUjeP_g", "Georgia House of Representatives", "en"),
    "us-ga-sen": ("UCDLbb1s6XgLi1uB3z6NKL2w", "Georgia State Senate", "en"),
    "us-hi-house": ("UCvoLAX1ww3e63K8qQ5of0bw", "Hawaii House of Representatives", "en"),
    "us-hi-sen": ("UCekvvdL_uyq2DUyj1GjlrOA", "Hawaii State Senate", "en"),
    "us-ks-house": ("UC_0NO-Pb96CFABvxDwXAq8A", "Kansas House of Representatives", "en"),
    "us-ks-sen": ("UC_0NO-Pb96CFABvxDwXAq8A", "Kansas Senate", "en"),
    "us-md-house": ("UCqELNxEkj2ZNATl4eXWouRw", "Maryland House of Delegates", "en"),
    "us-md-sen": ("UC965i3n0wndwj90muUZlyFQ", "Maryland Senate", "en"),
    "us-mi-house": ("UCVum0HokJ_mBA7Wdl4bggIg", "Michigan House of Representatives", "en"),
    "us-mn-house": ("UCfR6kiQaeJLkxUyPaeouZTw", "Minnesota House of Representatives", "en"),
    "us-mn-sen": ("UCWzzi_90dqxz5pB-FJVSpIg", "Minnesota Senate", "en"),
    "us-ms-house": ("UCaLmAgbQMuI7kLvDNV6LluA", "Mississippi House of Representatives", "en"),
    "us-ms-sen": ("UCaLmAgbQMuI7kLvDNV6LluA", "Mississippi Senate", "en"),
    "us-mo-sen": ("UCAVVWIzSIjg5UkVjfqboVQA", "Missouri Senate", "en"),
    "us-nv-asm": ("UC-k1jpdoDwTC475c1CX9cEA", "Nevada Assembly", "en"),
    "us-nv-sen": ("UC-k1jpdoDwTC475c1CX9cEA", "Nevada Senate", "en"),
    "us-nh-house": ("UCxqjz56akoWRL_5vyaQDtvQ", "New Hampshire House of Representatives", "en"),
    "us-nh-sen": ("UCjBZdtrjRnQdmg-2MPMiWrA", "New Hampshire Senate", "en"),
    "us-ny-sen": ("UCVJzgJ1u9YANbvHDHryZO2g", "New York State Senate", "en"),
    "us-nc-house": ("UC-MHnEY6_Ha-PrivtOcofaw", "North Carolina House of Representatives", "en"),
    # 8 December 2026, the remaining state chambers: the North Carolina General Assembly's own channel
    # ("Senate: Session", undated), the Tennessee House's ("House Floor Session- 54th Legislative Day- April 6,
    # 2026"; 108 recognitions heard on 7 May), the Alabama Channel's Senate sessions ("Alabama Senate Special
    # Session 2026", undated) and SDPB, South Dakota's public broadcaster of the Legislature ("SD House of
    # Representatives | 2026-03-12")
    "us-nc-sen": ("UC-MHnEY6_Ha-PrivtOcofaw", "North Carolina Senate", "en"),
    "us-tn-house": ("UC2K2XG1Ebrh_9Yn0EGbgpxQ", "Tennessee House of Representatives", "en"),
    "us-al-sen": ("UC0VOE-rCgecWQbbn8xsMwQQ", "Alabama Senate", "en"),
    "us-al-house": ("UC0VOE-rCgecWQbbn8xsMwQQ", "Alabama House of Representatives", "en"),
    "us-sd-house": ("UCUpJ4ls00kQY2vKx7PsCtdw", "South Dakota House of Representatives", "en"),
    "us-sd-sen": ("UCUpJ4ls00kQY2vKx7PsCtdw", "South Dakota Senate", "en"),
    "us-ok-house": ("UCcCoB6IesaSZbFDKX4XBFaA", "Oklahoma House of Representatives", "en"),
    "us-ok-sen": ("UCKWsX-cI9McY45XmlXRChdg", "Oklahoma Senate", "en"),
    "us-vt-house": ("UCC1w34Iyg1vB_HT6dt_4eMA", "Vermont House of Representatives", "en"),
    "us-vt-sen": ("UCzLp8k98JCMi2GQSfEhUv2g", "Vermont Senate", "en"),
    "us-va-house": ("UCN10eq8DjstsfvE269q9Guw", "Virginia House of Delegates", "en"),
    "us-va-sen": ("UC9r1OpPhTY1VmL05bemQD0w", "Senate of Virginia", "en"),
    "us-wv-house": ("UCyawg6i7FZaV8hH-e3c8zlQ", "West Virginia House of Delegates", "en"),
    "us-wy-house": ("UCZNA0zn1VU1ATv3XugYmFGw", "Wyoming House of Representatives", "en"),
    "us-wy-sen": ("UCZNA0zn1VU1ATv3XugYmFGw", "Wyoming Senate", "en"),
    "us-dc": ("UCXTTGvPOwbn3QSov4FaQU-w", "Council of the District of Columbia", "en"),
    "us-pr-house": ("UCm0SWjunIA5PDT9l4qW59Kw", "Cámara de Representantes de Puerto Rico", "es"),
    "us-pr-sen": ("UC4B_LPWngCxJS9bUzFVf0gA", "Senado de Puerto Rico", "es"),
    "us-gu": ("UCWGC3ELFeriK7HtSuf70tyg", "Guam Legislature", "en"),
    "us-vi": ("UCyXCXXn1yQlsBtckDFkalYA", "Legislature of the Virgin Islands", "en"),
    "us-as-sen": ("UCeSMSVIwVJqdd1Bwm7qDUPg", "American Samoa Senate", "en"),
    "us-mp-house": ("UCfgf4PtzxS4SN6y-hDI3lrg", "Northern Mariana Islands House of Representatives", "en"),
    "us-mp-sen": ("UCsFKOUFN4eaFSRmV5isbh5A", "Northern Mariana Islands Senate", "en"),
    # Kentucky's Legislative Research Commission (6 December 2026): both chambers on one channel ("House
    # Legislative Session Day 35 (2-26-26)"), the chair's "Chair recognizes ..." in the captions
    "us-ky-house": ("UCmnoJBrwFmd7JK0HA9KcPaw", "Kentucky House of Representatives", "en"),
    "us-ky-sen": ("UCmnoJBrwFmd7JK0HA9KcPaw", "Kentucky Senate", "en"),
}
CHANNELS.update(US_CHANNELS)
# The United Kingdom's chambers on their own channels, 5 December 2026 ("all legislatures in all countries we
# operate"): the Northern Ireland Assembly posts every plenary ("Plenary Session - Tuesday 01 December 2026").
# Its Speaker calls the member by name ("I call Cara Hunter to move the motion"): the name follows the call.
UK_CHANNELS = {
    "gb-nir": ("UCS9L9LsgGfUkXLVv2uIatzg", "Northern Ireland Assembly", "en"),
    # Chris, 5 December 2026: "London Assembly Hall may make sense". Plenaries and Mayor's Question Time,
    # titled without a date ("London Assembly (Plenary)"): the video's own date places them
    "gb-lon": ("UC_69sDBJmKpRYupEQoqQorg", "London Assembly", "en"),
}
CHANNELS.update(UK_CHANNELS)
# Second chambers and the Bundestag on their own channels, 5 December 2026: each posts the whole sitting as its
# livestream ("113. Sitzung des Bundestages – LIVE", "Livestream der 1070. Plenarsitzung des Bundesrates",
# "69. posiedzenie Senatu XI kadencji. Dzień 1", "Sessão para discursos de senadores – 7/12/26").
SECOND_CHANNELS = {
    "de": ("UCbh5D3EdIHP4YQA5X-eK1ug", "Bundestag", "de"),
    "de-br": ("UCXC2CtPZ7PB0fD2UyxoSslQ", "Bundesrat", "de"),
    "pl-senat": ("UCQN_0-_3vSySNyF4uDa4Zbw", "Senat RP", "pl"),
    "br-senado": ("UCLgti7NuK0RuW9wty-fxPjQ", "Senado Federal", "pt"),
}
CHANNELS.update(SECOND_CHANNELS)
# Latin American chambers on their own channels (5 December 2026), whose chairs speak like Argentina's: "tiene
# la palabra el diputado Wandy Batista" (the name after)
LATAM_CHANNELS = {
    "do": ("UCG3gW8j5ILGpBN0EoO0yOJg", "Cámara de Diputados de la República Dominicana", "es"),
    "gt": ("UCg27KalFYqF2nRpR129L4Nw", "Congreso de la República de Guatemala", "es"),
    # the rest of Latin America (5 December 2026)
    "cl": ("UCYd5k2TyOyOmUJNx0SH17KA", "Cámara de Diputadas y Diputados de Chile", "es"),
    "cl-sen": ("UC4GJ43VNn4AYfiYa0RBCHQg", "Senado de Chile", "es"),
    "co": ("UCzescUFTh2jiZkYIx9uZtqA", "Cámara de Representantes de Colombia", "es"),
    "co-sen": ("UCJfKMFp7dtO8mpHT56X0kJQ", "Senado de la República de Colombia", "es"),
    "pe": ("UC9HLcODpEZuBRLSKXZx5igw", "Congreso de la República del Perú", "es"),
    "ec": ("UCtNaMr4K4bZgpvz2bzcyjjw", "Asamblea Nacional del Ecuador", "es"),
    "hn": ("UCguBXb_wIEfgOh5R3lHCSJw", "Congreso Nacional de Honduras", "es"),
    "pa": ("UCt2lW_EYkj8swSLv6-Ec8Qg", "Asamblea Nacional de Panamá", "es"),
    "sv": ("UC-2FS9wRyGWheaIxYuC19Iw", "Asamblea Legislativa de El Salvador", "es"),
    "uy": ("UCUxioxgZ7obrP3wVJApAK1w", "Cámara de Representantes del Uruguay", "es"),
    "bo": ("UCqdy6912wyJdrBjUx77PHhA", "Cámara de Diputados de Bolivia", "es"),
    "py-sen": ("UCMXLvWR4z1Z4P4JvubxMQtg", "Cámara de Senadores del Paraguay", "es"),
    # its own TV Cámara (15 December 2026; SenadoTV, used before, carries the Diputados only now and then)
    "py-dip": ("UCRVeQhiqhUAxRRUod7F-K3A", "Cámara de Diputados del Paraguay", "es"),
    # and the rest (5 December 2026): Costa Rica ("Plenario Legislativo, Sesión Ordinaria #104, 03 Diciembre
    # 2026"), the Uruguayan and Bolivian senates ("Sesión de la Cámara de Senadores | 2/12/2026", "16ª sesion
    # ordinaria"), Nicaragua ("SESIÓN PLENARIA MIÉRCOLES 20 DE MAYO 2026") and Venezuela ("Sesión Ordinaria de
    # la Asamblea Nacional de Venezuela - Jueves 03 de diciembre de 2026")
    "cr": ("UCWN0rIWneMdqRmZ4yHs5GuA", "Asamblea Legislativa de Costa Rica", "es"),
    "uy-sen": ("UCyM7oro5NhR5oPyMEFB_rUA", "Cámara de Senadores del Uruguay", "es"),
    "bo-sen": ("UCLPWAY7_UfAmQu1FbJhBh_Q", "Cámara de Senadores de Bolivia", "es"),
    "ni": ("UC-HfoNoaBRBYKTnPaNsncYA", "Asamblea Nacional de Nicaragua", "es"),
    "ve": ("UCpqNgxhtBcCk4mVIqz26W2w", "Asamblea Nacional de Venezuela", "es"),
}
CHANNELS.update(LATAM_CHANNELS)
# National chambers on their own channels, 6 December 2026 (Chris: "Try and solve for all these now"), whose
# automatic captions carry the chair's handover (checked on the Mini that day): the Senado ("Sesión Plenaria -
# 30/09/2026 - 9 h - castellano", the floor sound in Spanish, not its "sonido sala"; 14 handovers heard in one
# afternoon: "tiene la palabra el senador Hernando García", "senador Gaseni Blanch. Tiene la palabra."), the
# Câmara dos Deputados ("Plenário - 3/12/26", or named by its business; 23 heard: "concedo a palavra à eminente
# deputada Soraia Santos") and the Sénat (undated titles; 43 heard: "la parole est à monsieur Xavier Iacovelli")
# Two chambers carried by a third party's channel, not their own (credited, and flagged to Chris): the Tweede
# Kamer by Debat Indirect ("2026-11-24 - Begroting Buitenlandse Handel ...", one video per debate; the chair:
# "het woord geven aan mevrouw Kreuger") and the Parlamento de Galicia ("DIRECTO pleno parlamento de galicia
# 2-12-2026"; "ten a palabra o señor Fidalgo", in Galician)
RELAY_CHANNELS = {
    "nl": ("UCECxCBCfDJkutjatYK3dIXQ", "Tweede Kamer", "nl"),
    "es-ga": ("UCv_HqaMNADVSi7A3jLrVPsA", "Parlamento de Galicia", "gl"),
}
NATIONAL_CHANNELS = {
    "es-senado": ("UCvux6CMNQuTBRZn3aaoTH7w", "Senado de España", "es"),
    "br": ("UC-ZkSRh-7UEuwXJQ9UMCFJA", "Câmara dos Deputados", "pt"),
    "fr-senat": ("UCK5wDULXMDasfob_yHPI2rQ", "Sénat", "fr"),
}
CHANNELS.update(NATIONAL_CHANNELS)
CHANNELS.update(RELAY_CHANNELS)
# Regional parliaments, 6 December 2026 (Chris: "Try and solve for all these now", the regional parliaments of
# Germany, Belgium, Italy, Brazil and Mexico): each one's own channel, whose sittings stream whole with the
# chair's handover in the captions (checked on the Mini that day: the handovers counted in one sitting each).
REGIONAL_CHANNELS = {
    "de-by": ("UCg1puBbgpt6gTFEQNlifwZA", "Bayerischer Landtag", "de"),       # e.g. "94. Plenarsitzung der 19. Wahlperiode | Bayerischer Landtag"; 51 handovers heard
    "de-be": ("UCxQc6GwaiSanFM7v5DypbTA", "Abgeordnetenhaus von Berlin", "de"),       # e.g. "3. Plenarsitzung im Abgeordnetenhaus von Berlin, 26.11.2026"; 22 handovers heard
    "de-bb": ("UCCPttRaDpZZ2Rg14A4R9BGg", "Landtag Brandenburg", "de"),       # e.g. "41. Sitzung des Landtags Brandenburg vom 26.11.26"; 44 handovers heard
    "de-mv": ("UCF486pXlF6uvhDE1JAYGxpg", "Landtag Mecklenburg-Vorpommern", "de"),       # e.g. "2. Sitzung des Landtages am 16.11.2026"; 9 handovers heard
    "de-rp": ("UCYyuA9UB-Q3A8hVmkC2Rwzw", "Landtag Rheinland-Pfalz", "de"),       # e.g. "11. Plenarsitzung der 19. Wahlperiode am Donnerstag, 26. Nov"; 51 handovers heard
    "de-sl": ("UC6jprv6etIRFhVhyExnWavA", "Landtag des Saarlandes", "de"),       # e.g. "Christina Baltes (SPD) TOP31 | 53. Landtagssitzung | 17. Wah"; 99 handovers heard
    "de-th": ("UCCAO9JctC_kraxU_vFb-Ibw", "Thüringer Landtag", "de"),       # e.g. "62. Sitzung des 8. Thüringer Landtags"; 10 handovers heard
    "be-dg": ("UCXmJRBzwseW35z2uARTGP_g", "Parlament der Deutschsprachigen Gemeinschaft", "de"),       # e.g. "10.12.2026 Plenarsitzung des Parlaments vom 10. Dezember 202"; 6 handovers heard
    "be-vl": ("UCigqCZwb36Mv-ivZjQQdybg", "Vlaams Parlement", "nl"),       # e.g. "18-11-2026 - middagvergadering"; 28 handovers heard
    "be-wal": ("UCUuYqgfbrMsn2Qx4TLXb_9A", "Parlement de Wallonie", "fr"),       # e.g. "Séance plénière du 02/12/2026 à 14:00"; 33 handovers heard
    "it-cm": ("UC9lEB256a-l0bFj98W4tRUA", "Consiglio regionale della Campania", "it"),       # e.g. "Seduta Consiliare del 18 novembre 2026"; 31 handovers heard
    "it-um": ("UCPDMep0aleov5DpTwArHIBA", "Assemblea legislativa dell'Umbria", "it"),       # e.g. "Seduta dell'Assemblea legislativa dell'Umbria 3 Dicembre 202"; 55 handovers heard
    "it-bs": ("UC5zorEE9SezfD3kqsxo-nlA", "Consiglio regionale della Basilicata", "it"),       # e.g. "Seduta Consiglio Regionale della Basilicata"; 13 handovers heard
    "br-ms": ("UCEdaprsWfgfUDh5joar1hCA", "Assembleia Legislativa de Mato Grosso do Sul", "pt"),       # e.g. "Sessão Plenária - 03/12/2026"; 6 handovers heard
    "br-es": ("UCWooZZntqkVthzzjdHq0VRg", "Assembleia Legislativa do Espírito Santo", "pt"),       # e.g. "SESSÃO ORDINÁRIA INICIO AS 15 - 30/11/2026"; 31 handovers heard
    "br-mt": ("UCIxlLEYzjWPLb_CXpc-e74w", "Assembleia Legislativa de Mato Grosso", "pt"),       # e.g. "Sessão Ordinária - 03/12/2026"; 17 handovers heard
    "mx-hid": ("UCaQJkOtJ-zsWMp2N8nlIoKw", "Congreso del Estado de Hidalgo", "es"),       # e.g. "Sesión Ordinaria número 247"; 13 handovers heard
    "mx-cmx": ("UCeHl2Kt98TzVx5EKDkoVzMQ", "Congreso de la Ciudad de México", "es"),       # e.g. "🔴 #EnVivo | Sesión Ordinaria | 03 de Diciembre de 2026"; 9 handovers heard
    "mx-jal": ("UCDD75VAtofeUecAadTrmicA", "Congreso del Estado de Jalisco", "es"),       # e.g. "📍EN VIVO: Sesión Extraordinaria No. 113 | 04.12.26."; 5 handovers heard
    "mx-que": ("UCh0LaTgeBvOl5tznVFS_JJg", "Legislatura del Estado de Querétaro", "es"),       # e.g. "🏛️ / Sesión Ordinaria del Pleno de la LXI Legislatura."; 12 handovers heard
    "mx-oax": ("UCQqFv1hvsB9JNV4EZzMJvmA", "Congreso del Estado de Oaxaca", "es"),       # e.g. "🔺#EnVivo l Sesión Ordinaria de la #LXVILegislatura del Congr"; 50 handovers heard
    "mx-gua": ("UC9pBq1RfWyJUfQw1HuqjzIA", "Congreso del Estado de Guanajuato", "es"),       # e.g. "Sesión Ordinaria 03/12/26"; 56 handovers heard
    "mx-mic": ("UCbHagpecZow3mB0qsvb3i7g", "Congreso del Estado de Michoacán", "es"),       # e.g. "Sigue en vivo la Sesión Ordinaria del miércoles 02 de diciem"; 45 handovers heard
    "mx-ver": ("UCdDeVZvOFdb7rIb3-7vCpNw", "Congreso del Estado de Veracruz", "es"),       # e.g. "Decimocuarta Sesión Ordinaria, 3 de diciembre de 2026"; 47 handovers heard
    "mx-chh": ("UCvrY2Vs-6xoRmiXPoxkg0bw", "Congreso del Estado de Chihuahua", "es"),       # e.g. "🟡 229 Sesión Ordinaria del I Periodo Ordinario de Sesiones d"; 10 handovers heard
    "it-ab": ("UCQmTZBbC3RuSy0aichxblIQ", "Consiglio regionale dell'Abruzzo", "it"),       # e.g. "Consiglio regionale del 30 novembre 2026"; the chair's 'prego' heard
    "it-mh": ("UCsClfIR-YrxazgrAQkLBzQg", "Consiglio regionale delle Marche", "it"),       # e.g. "Seduta n.40 - 1 Dicembre 2026 - XII Legislatura"; the chair's 'prego' heard
    "br-ce": ("UCs_2ckLAU6VOwkC-LJugWbQ", "Assembleia Legislativa do Ceará", "pt"),       # e.g. "98ª Sessão Ordinária da 4ª Sessão Legislativa da 31ª Legisla"; the chair's call to the tribune heard
    "br-pa": ("UCro1jS-XicmxKQ-_YpPQpNA", "Assembleia Legislativa do Pará", "pt"),       # e.g. "Sessão Ordinária na Alepa 01/12/2026"; the chair's 'próximo orador inscrito' heard
    "de-he": ("UCXSXIdD3uUFCfU3Eb1ZxLQA", "Hessischer Landtag", "de"),       # e.g. "Deutscher Pass nur bei echter Migration - 12.11.2026 - 81. P"; each agenda item its own video
    "mx-sin": ("UCKR4i3Dfmplj7pguAjFbxyg", "Congreso del Estado de Sinaloa", "es"),       # e.g. "Sesión Pública Ordinaria 199. Congreso de Sinaloa. LXV Legis"; the chair's 'uso de la voz' heard
    "mx-tam": ("UCWPwEP6CrxA2_IkJfgDfq7Q", "Congreso del Estado de Tamaulipas", "es"),       # e.g. "🔴#SesiónPúblicaOrdinaria | lunes, 30 de noviembre de 2026 12"; the chair's 'uso de la tribuna' heard
    "be-fwb": ("UCSBM3MV5XxHxG96_85POSaw", "Parlement de la Fédération Wallonie-Bruxelles", "fr"),       # e.g. "Séance Plénière du 27/05/2026 à 09:00"; no captions, heard on request
    "it-tc": ("UCnjSQbEDDhs0ThfO1bZJ78w", "Consiglio regionale della Toscana", "it"),       # e.g. "Seduta del Consiglio regionale della Toscana n.47"; long sittings uncaptioned, heard on request
    "br-to": ("UCazFH1qIylYxjBNQhXpPamg", "Assembleia Legislativa do Tocantins", "pt"),       # e.g. "291ª Sessão Ordinária da 10ª Legislatura - 02/12/2026"; no captions, heard on request
    "mx-nle": ("UCilaIVnQ5M_4xUISqG8WN9Q", "Congreso del Estado de Nuevo León", "es"),       # e.g. "SESIÓN ORDINARIA DEL PLENO. 01 DE DICIEMBRE 2026"; no captions, heard on request
    "br-ba": ("UCSv_XzKsyDzIsOOHRpme_Ow", "Assembleia Legislativa da Bahia", "pt"),       # found 6 December 2026; captions refused (429) to the Mini, heard on request
    "br-rs": ("UC9G3uMUKV9iMveYzX2pce1w", "Assembleia Legislativa do Rio Grande do Sul", "pt"),       # found 6 December 2026; captions refused (429) to the Mini, heard on request
    "br-df": ("UCq1lyhE02Q9I0x8gBDM9lOQ", "Câmara Legislativa do Distrito Federal", "pt"),       # found 6 December 2026; captions refused (429) to the Mini, heard on request
    "br-pr": ("UCjUXQxdkK3l8UZdPykeLixA", "Assembleia Legislativa do Paraná", "pt"),       # found 6 December 2026; captions refused (429) to the Mini, heard on request
    "br-mg": ("UCLyH0n2yMR9mmkYvXkwJTTw", "Assembleia Legislativa de Minas Gerais", "pt"),       # found 6 December 2026; captions refused (429) to the Mini, heard on request
    "br-am": ("UCbFN-xDJJJzbBqDhAZDH6Yg", "Assembleia Legislativa do Amazonas", "pt"),       # found 6 December 2026; captions refused (429) to the Mini, heard on request
    "br-sp": ("UCYnRWbd-tDDYf9zgCUlwxFw", "Assembleia Legislativa do Estado de São Paulo", "pt"),       # found 6 December 2026; captions refused (429) to the Mini, heard on request
    "br-pi": ("UCcVeBJf9jm5xgZbs7rrLUPQ", "Assembleia Legislativa do Piauí", "pt"),       # found 6 December 2026; captions refused (429) to the Mini, heard on request
    "be-bru": ("UCCTfsXVLt62S0pU9Lzrwc2A", "Parlement bruxellois", "fr"),       # e.g. "04/12/2026 - Séance plénière - Plenaire vergadering"; found 7 December 2026, heard on request
    "it-cl": ("UCl4y7kJwFf38PnlJG9nYMPA", "Consiglio regionale della Calabria", "it"),       # e.g. "Consiglio regionale del 30/11/2026"; 27 handovers heard (8 December 2026)
    "it-ve": ("UCFHslvPxEQPsnBgbKvn4_kA", "Consiglio regionale del Veneto", "it"),       # e.g. "Consiglio Regionale 03/11/26"; captioned, "diamo la parola a Ceronico" (8 December 2026)
    "it-lz": ("UC-QbSH0Jlh-M7BudHt9Q2nw", "Consiglio regionale del Lazio", "it"),       # e.g. "CONSIGLIO REGIONALE - SEDUTA DEL 24 NOVEMBRE 2026"; no captions, heard on request (8 December 2026)
    "it-ml": ("UCb33n3wzcLMwihlXe0LugzQ", "Consiglio regionale del Molise", "it"),       # e.g. "SEDUTA N° 27 DEL 30.11.2026 DEL CONSIGLIO REGIONALE"; no captions, heard on request (8 December 2026)
    "br-go": ("UC62tBsh6awMUD5cyBrjvr8Q", "Assembleia Legislativa de Goiás", "pt"),       # e.g. "Sessão ordinária - 15/12/2026"; no captions, heard on request (15 December 2026)
    "br-pb": ("UCAS064DsBXJTdK8kt0CuAKA", "Assembleia Legislativa da Paraíba", "pt"),       # e.g. "09/12/2026 – SESSÃO ORDINÁRIA"; 30 handovers heard (15 December 2026)
    "br-ro": ("UCpKkTsjXZsqvbB18sKyutfQ", "Assembleia Legislativa de Rondônia", "pt"),       # e.g. "SESSÃO ORDINÁRIA | Deliberações de matérias e projetos 1/12/2026"; 4 handovers heard (15 December 2026)
    "br-pe": ("UCkyG4rLP-0_83lgIS38LXiQ", "Assembleia Legislativa de Pernambuco", "pt"),       # e.g. "REUNIÃO PLENÁRIA | 09/12/2026"; 23 handovers heard (15 December 2026)
    "mx-yuc": ("UCgDj28qosiWZUiQZFPJ31HQ", "Congreso del Estado de Yucatán", "es"),       # e.g. "10/12/2026 Sesión del Pleno"; 13 handovers heard (15 December 2026)
    "mx-gro": ("UCtHos1M2Vv6jToM4m1Uu_SQ", "Congreso del Estado de Guerrero", "es"),       # e.g. "Sesión 09 diciembre 2026."; 14 handovers heard (15 December 2026)
    "br-ma": ("UCQTEYscjlvwG_1j0a0Wky0w", "Assembleia Legislativa do Maranhão", "pt"),       # e.g. "Sessão Plenária - 15/12/2026"; 13 handovers heard (16 December 2026)
    "br-al": ("UCsUlC3bMIHtmEmaVt9E5G3g", "Assembleia Legislativa de Alagoas", "pt"),       # e.g. "SESSÃO ORDINÁRIA 15/12/2026"; no captions on the newest, so heard on request (16 December 2026)
    "br-ac": ("UCPCdacddyXivYklExiGjrqQ", "Assembleia Legislativa do Acre", "pt"),       # e.g. "15.12.2026 - SESSÃO ORDINÁRIA"; 6 handovers heard (16 December 2026)
    "br-ap": ("UCHakhE3KpoMFlsjy05lGhHA", "Assembleia Legislativa do Amapá", "pt"),       # e.g. "53ª SESSÃO ORDINÁRIA - 4ª SESSÃO LEGISLATIVA DA IX LEGISLATURA"; 6 handovers heard; undated: the video's date (16 December 2026)
    "br-rn": ("UC5-iXbFxfrauDImM7kMw_Gg", "Assembleia Legislativa do Rio Grande do Norte", "pt"),       # e.g. "TV AL RN - SESSÃO ORDINÁRIA - 08 12 26"; 7 handovers heard (16 December 2026)
    "br-sc": ("UCeBR3fhWb-Jyt8i7Hy6_mjA", "Assembleia Legislativa de Santa Catarina", "pt"),       # e.g. "Sessão Ordinária - Parte 1 -  15/12/26"; 27 handovers heard (16 December 2026)
    "br-se": ("UCs__JVCJx6mWnnf1kKl7tYA", "Assembleia Legislativa de Sergipe", "pt"),       # e.g. "Sessão Plenária (15/12/2026)"; 3 handovers heard (16 December 2026)
    "mx-agu": ("UCR2eBo113VxeGW9yjxShiPw", "Congreso del Estado de Aguascalientes", "es"),       # e.g. "DÉCIMA SEGUNDA SESIÓN ORDINARIA  10 DE DICIEMBRE  DEL 2026"; 14 handovers heard (16 December 2026)
    "mx-bcs": ("UCovBbyUzO4Es_IaPouopvlA", "Congreso del Estado de Baja California Sur", "es"),       # e.g. "Sesión Pública Extraordinaria del lunes 14 de diciembre de 2026"; 6 handovers heard (16 December 2026)
    "mx-cam": ("UC6GIbyRZ3I-m44CNnm5V1DQ", "Congreso del Estado de Campeche", "es"),       # e.g. "Vigésima segunda sesión ordinaria del primer período ordinario del tercer año de ejercicio legislativo"; 4 handovers heard; undated: the video's date (16 December 2026)
    "mx-chp": ("UCqHIqGiyHkYAXBNa3zOBQ5Q", "Congreso del Estado de Chiapas", "es"),       # e.g. "Transmisión en Vivo:  SESIÓN ORDINARIA.  09 de Diciembre de 2026"; 13 handovers heard (16 December 2026)
    "mx-coa": ("UCyGEGOPvzt7FmAUdYwyea9w", "Congreso del Estado de Coahuila de Zaragoza", "es"),       # e.g. "15/Diciembre/2026 Décima Sexta Sesión del Segundo Período Ordinario"; 20 handovers heard (16 December 2026)
    "mx-col": ("UCXGa0aO7E1n7BFqXbbuQyow", "Congreso del Estado de Colima", "es"),       # e.g. "Sesión Permanente1 Primer Periodo Ordinario de Sesiones del Tercer Año de Ejercicio Constitucional."; 20 handovers heard; undated: the video's date (16 December 2026)
    "mx-mex": ("UC9kqSF0ZBUhSRp4cyWL_oAA", "Congreso del Estado de México", "es"),       # e.g. "9/12/2026: Sesión Deliberante"; 3 handovers heard (16 December 2026)
    "mx-pue": ("UC_3biGcNq8hEPq_n8zG2OKg", "Congreso del Estado de Puebla", "es"),       # e.g. "Sesión Pública Ordinaria 11 de Diciembre 2026"; 24 handovers heard (16 December 2026)
    "mx-roo": ("UCzLUwd61TfbSsYu9rNU16dQ", "Congreso del Estado de Quintana Roo", "es"),       # e.g. "Sesión número 31 del Primer Periodo de Sesiones Ordinarias del Tercer Año de ... (15/Diciembre/2026)"; 5 handovers heard; its Maya-language version left out (16 December 2026)
    "mx-slp": ("UCgBQc5BjTJWnHs4VfeYE8MQ", "Congreso del Estado de San Luis Potosí", "es"),       # e.g. "20261208 Sesión Ordinaria 093"; 5 handovers heard (16 December 2026)
    "mx-son": ("UCqyctA-OkJPMtI3WfrUrtUQ", "Congreso del Estado de Sonora", "es"),       # e.g. "10 de Diciembre 2026 - Sesión Ordinaria"; 6 handovers heard (16 December 2026)
    "mx-tla": ("UCu47bqpCsaZOGHj4JhSQTAQ", "Congreso del Estado de Tlaxcala", "es"),       # e.g. "Trigésima Sesión Ordinaria, LXV Legislatura, 10 de diciembre de 2026"; 5 handovers heard (16 December 2026)
    "br-rr": ("UCRdhKdx8sCyx6KTwGmMb78g", "Assembleia Legislativa de Roraima", "pt"),       # e.g. "AO VIVO - SESSÃO EXTRAORDINÁRIA - 17/12/2026"; read from YouTube's captions it failed (16 December), so heard on the Mini on request (20 December 2026)
    "mx-dur": ("UCBg9jumHVM-LYnNrpHCQMNA", "Congreso del Estado de Durango", "es"),       # e.g. "🔴EnVivo #SesiónOrdinaria del 15 de diciembre del 2026,"; read from YouTube's captions it failed (16 December), so heard on the Mini on request (20 December 2026)
    "mx-mor": ("UCPJUARLkGDwWu95UeQzl44w", "Congreso del Estado de Morelos", "es"),       # e.g. "Sesión Ordinaria | Salon de Plenos | 15/12/26"; read from YouTube's captions it failed (16 December), so heard on the Mini on request (20 December 2026)
    "mx-nay": ("UCVIBHtnSmS7xgenf2fw5bRQ", "Congreso del Estado de Nayarit", "es"),       # e.g. "🌐 SESIÓN PÚBLICA - Jueves, 17 de diciembre de 2026"; read from YouTube's captions it failed (16 December), so heard on the Mini on request (20 December 2026)
    "mx-zac": ("UCj_n4Lk_XrVkCCkimcgV0LA", "Legislatura del Estado de Zacatecas", "es"),       # every sitting "Sesión Ordinaria" (YouTube shows some as "Ordinary Session"), undated: the video's date; its captions gave two handovers in four hours (16 December), so heard on the Mini on request (20 December 2026)
    "mx-tab": ("UC-ZYlVOcES9bFvJdu9ZSQgw", "Congreso del Estado de Tabasco", "es"),       # e.g. "#EnVivo | Sesión Ordinaria | 12 de Diciembre de 2026 | LXV Legislatura Congreso de Tabasco"; read from YouTube's captions it failed (16 December), so heard on the Mini on request (20 December 2026)
    "mx-bc": ("UCIS57Yr5az3TVOZkLH0n_cw", "Congreso del Estado de Baja California", "es"),       # e.g. "Sesión Ordinaria Nov 26 2026"; 32 handovers heard (15 December 2026)
}
CHANNELS.update(REGIONAL_CHANNELS)
# The European Parliament's own channel streams its main plenary and committee debates whole, one debate a
# stream, in English (5 December 2026, the coordinator's relay of Chris's "the UN and EU's various debates and
# chambers"). Undated titles ("MEPs address rising security threats ..."): the stream's own date places them.
# Its chairs call each speaker in many ways ("The next speaker is Mr Tonin.", "I give the floor to Mr Mincev.",
# "Thank you. Susanna Ceccardi."): the captions' change of speaker (">>") just after the name is the handover.
EU_CHANNELS = {
    "eu": ("UCvU4p_w08osQsrNi_I4ZtDA", "European Parliament", "en"),
}
CHANNELS.update(EU_CHANNELS)
# The Council of Europe's and the OSCE's assemblies of national parliamentarians (15 December 2026): their own sites
# answer with a Cloudflare challenge and aren't fetched; both put every sitting on their own YouTube channel, with
# English captions ("PACE autumn 2026 – 36th sitting – 2 October"; "33rd Annual Session, The Hague, Plenary Session,
# 09:00 – 12:00, 8 July 2026", and its general committees). Their chairs are read by src/assembly_turns.py.
ASSEMBLY_CHANNELS = {
    "pace": ("UCwDH2OWHMWX1ARsxg-YTGgg", "Parliamentary Assembly of the Council of Europe", "en"),
    "oscepa": ("UCThKCTu7zkfJn0KgaYufK9g", "OSCE Parliamentary Assembly", "en"),
}
CHANNELS.update(ASSEMBLY_CHANNELS)
# the Bundestag's public committee meetings, on the plenary's channel under their subject ("Anhörung zur
# BAföG-Novelle"), put up that day or in the days after; read by src/de_hearings.py
HEARINGS = "de-aus"
CHANNELS[HEARINGS] = (CHANNELS["de"][0], "Bundestag's committees", "de")
PUT_UP_WITHIN = 3                   # days
# Slovakia's National Council (5 December 2026; Chris, 17:36: "Try and solve ways around Slovakia (its
# robots.txt names Claude directly)"). nrsr.sk is never fetched, and STVR's NR SR live channel reads its stream
# from /json/, which stvr.sk's robots.txt disallows. "Skrátená politika" streams every sitting day whole from
# the Council's own broadcast ("Záznam: Národná rada Slovenskej republiky NRSR", ten hours, undated: the
# stream's own date places it), with Slovak captions. Its chairs: "Pán poslanec Vančo, nech sa páči."
SK_CHANNELS = {
    "sk": ("UCQyZflelMIrwYVshNa-dUAw", "National Council of the Slovak Republic", "sk"),
}
CHANNELS.update(SK_CHANNELS)
# Portugal's Assembleia da República (5 December 2026). av.parlamento.pt's robots.txt lets only Google and Bing
# in, and ARTV's own YouTube streams ("Plenário | DIRETO") list but don't play outside Portugal ("This video is
# not available"; no proxy). "Parlapier Político", a third party, posts each plenary whole the next day
# ("2026 12 04 - Reunião Plenária"), with Portuguese captions. Its chairs: "Senhor deputado Rui Rocha, faz
# favor", "Dou a palavra à senhora deputada Paula Santos".
# the Sabor's own channel: each sitting day whole, no captions; heard overnight (src/hr_sabor.py) and searched
# in those words, by the chair's "... kolega Ivo Zelić. Izvolite."
HR_CHANNELS = {"hr": ("UCZPtjvmbCqm2Wbl2FCsXb4Q", "Hrvatski sabor", "hr")}
HEARD_OVERNIGHT = set(HR_CHANNELS)
# channels whose sittings carry no captions (6 December 2026: none on the Fédération Wallonie-Bruxelles', Nuevo
# León's or Tocantins's plenaries, nor on Toscana's sittings over two hours): a requested sitting is heard on
# the Mini first (src/heard.py), and the request answered when it has been
# their chairs are read by src/latam_turns.py, as the national ones' are (the states added on 15 December 2026)
READ_AS_LATAM = {"br", "br-senado", "br-go", "br-pb", "br-ro", "br-pe", "mx-yuc", "mx-gro", "mx-bc",
                 "br-ma", "br-al", "br-ac", "br-ap", "br-rn", "br-sc", "br-se", "mx-agu", "mx-bcs", "mx-cam", "mx-chp", "mx-coa", "mx-col", "mx-mex", "mx-pue", "mx-roo", "mx-slp", "mx-son", "mx-tla",
                 "br-rr", "mx-dur", "mx-mor", "mx-nay", "mx-tab", "mx-zac"}
HEAR_ON_REQUEST = {"au-vic", "be-fwb", "it-tc", "br-to", "mx-nle", "br-ba", "br-rs", "br-df", "br-pr", "br-mg", "br-am", "br-sp", "br-pi", "be-bru",
                   "de-he", "it-lz", "it-ml", "br-go", "br-al",
                   "br-rr", "mx-dur", "mx-mor", "mx-nay", "mx-tab", "mx-zac"}
# channels whose captions exist but miss the chair's handovers (20 December 2026): a requested sitting is heard on the Mini
# instead of read from YouTube's captions, as a sitting without captions is
HEAR_INSTEAD = {"br-rr", "mx-dur", "mx-mor", "mx-nay", "mx-tab", "mx-zac"}
# channels that post a sitting as one video per agenda item, uncaptioned (8 December 2026: the Hessischer
# Landtag, "Änderung der Hessischen Bauordnung - 12.11.2026 - 81. Plenarsitzung"): a request queues every item
# of the day at once, so one wait hears the whole sitting
HEAR_ALL = {"de-he"}
PT_CHANNELS = {
    "pt": ("UCXJcA8ut8j4ynO2f5lDOFgQ", "Assembleia da República", "pt"),
}
CHANNELS.update(PT_CHANNELS)
CHANNELS.update(HR_CHANNELS)
# Canadian provinces whose terms allow clips and who post every sitting on their own channel (5 December 2026):
# Ontario ("2026-12-03 Question Period"), Alberta ("December 2nd, 2026 - Afternoon Session") and Manitoba
# ("House Broadcast - November 23, 2026"). Their Speakers call a member by riding, not name ("I recognize the
# member for Parkdale-High Park", "The hon. Member for Calgary-Varsity"): the riding is the provincial roster's.
RIDING_CHANNELS = {
    "ca-on": ("UCTj8uOe-T0TQmbe6Y3LuAXw", "Legislative Assembly of Ontario", "en"),
    "ca-ab": ("UCJI0dlZn0CiOjnS8MuKLFVA", "Legislative Assembly of Alberta", "en"),
    "ca-mb": ("UCHMLIqXccBvj2zH2g3WwXpw", "Legislative Assembly of Manitoba", "en"),
    # Newfoundland and Labrador (6 December 2026): "NL HoA Live Stream - 11/17/2026" (and "-AM", "-PM"), served
    # to the Android client only; the Speaker: "The honourable member for Humber - Bay of Islands."
    "ca-nl": ("UCKy9boN7t3PTtWuZ7f5Uh1A", "House of Assembly of Newfoundland and Labrador", "en"),
    # The territories (8 December 2026): Yukon's "Yukon Legislative Assembly Coverage of Proceedings - November
    # 25, 2026" (">> Member for Riverdale South. >>") and the Northwest Territories' undated "20th Assembly, 1st
    # Session, Day 109" (the stream's own date places it; "Member for Frame Lake."), both captioned
    "ca-yt": ("UCkfXmEH90uJkCTGMa0wlK5A", "Yukon Legislative Assembly", "en"),
    "ca-nt": ("UCIq8Byxm2nyaAjTZ_-8ovrA", "Legislative Assembly of the Northwest Territories", "en"),
    # 9 December 2026 (Chris: "Clip Quebec, BC, Nova Scotia and PEI under fair dealing"), each captioned on its
    # own channel: Quebec's "Question Period | December 8, 2026" (in French: "En question principale, le député
    # de Gouin. Monsieur le Président, ..."); BC's "May 28 2026 Question Period" (">> Member for North
    # Island"); Nova Scotia's "Sep. 17, 2026 - House of Assembly Proceedings (Part 2)" ("I recognize the
    # honourable member for Halifax-Citadel-Sable Island"); PEI's "December 4th, 2026" ("Next, the member from
    # Morell-Donagh")
    "ca-qc": ("UC3FW22U-kHcu6z8GjmBynJQ", "Assemblée nationale du Québec", "fr"),
    "ca-ns": ("UC7uGg4Vl72PojfywgKz8gmA", "Nova Scotia House of Assembly", "en"),
    "ca-pe": ("UCdjcb2yJDV-Xmb3nzmCNnmw", "Legislative Assembly of Prince Edward Island", "en"),
    # "Queensland Parliament Live", the Parliament's own channel: each sitting whole, in parts ("Legislative
    # Assembly Live - Thursday 3rd December 2026 - Morning Sitting"); the Speaker calls members by seat
    # (src/au_qld.py)
    "au-qld": ("UC5trk-kQZAcl_Jj-7U7OzIQ", "Queensland Legislative Assembly", "en"),
    # The Northern Territory (Chris, 9 December 2026: "Yes use it"): the Assembly posts no sitting, and its site
    # is behind a firewall; "Ulimaroa", a third party, re-posts each Question Time whole from the Assembly's
    # broadcast ("Question Time 26/11/2026 - NT Legislative Assembly"), captioned. Only those videos are read
    # (its other uploads carry its own titles). The Speaker: ">> Member for Nightcliff, what is your question?"
    "au-nt": ("UC7aUAcQ_FXu40vVeRQrkc4A", "Legislative Assembly of the Northern Territory", "en"),
    # Victoria (10 December 2026): the Parliament's own channel posts each Question Time whole, uncaptioned
    # ("Question Time: Legislative Assembly - 24 September 2026"): heard on request. The Speaker: "Member for
    # Brighton, on a question." / "The member for Ringwood on a supplementary question." Seats: Wikipedia's
    # list of the 2022 to 2026 Assembly, whose Question Times these are (src/au_qld.py).
    "au-vic": ("UCbt8SycZej80mabDtc-wuEQ", "Legislative Assembly of Victoria", "en"),
    # The Parliament of Australia's own channel (6 December 2026, Chris: "Try and solve for all these now"):
    # each sitting day of each chamber whole ("House of Representatives | 25/11/2026", "Senate | 25/11/2026"),
    # with the broadcast's captions; the Speaker calls the member by electorate (">> The member for Kooyong.
    # >>"; 298 heard on 25 November), the Senate's chair by name (">> Senator Hume. >>"; 188)
    "au-hor": ("UCzx6ti0rql6Q2Dc2zSAPmuA", "House of Representatives", "en"),
}
AU_SENATE = {"au-sen": ("UCzx6ti0rql6Q2Dc2zSAPmuA", "Australian Senate", "en")}
ASKED_LONGEST = 75.0                # seconds: a question, heard without captions, runs no longer
ASKED_ONLY = {"au-nt", "au-vic"}              # the NT Speaker gives the floor with "Member for X, what is your question?"
CHANGE_ONLY = {"au-hor", "au-nt"}          # a call is the Speaker's only where the captions change speaker after it
SEARCH_ALL = {"au-qld"}             # a day's sitting is posted in parts: each is searched
CHANNELS.update(RIDING_CHANNELS)
CHANNELS.update(AU_SENATE)
# the whole sitting's video, where a channel also posts its parts (the Bundestag's agenda items) or other
# events: only these are searched, by the date in the title or else the video's own date
SITTING = {"gb-lon": r"plenary|mayor's question time", "de": r"Sitzung des Bundestages", "de-br": r"Plenarsitzung des Bundesrates",
           "pl-senat": r"posiedzenie senatu",
           # TV Senado names a plenary by its business ("Senado analisa Fundo Constitucional do DF e outras
           # medidas – 2/12/26"); its committees go by their initials ("CAS analisa ...")
           "br-senado": r"\bsess[aã]o\b|\bplen[aá]rio\b|^(senado|congresso) (analisa|vota|aprova|debate)\b",
           "do": r"sesi[oó]n|intervenci[oó]n|discurso", "gt": r"sesi[oó]n",
           "cl": r"sesi[oó]n de sala|emisi[oó]n en directo", "cl-sen": r"sesi[oó]n de sala",
           "co": r"\bplenaria\b", "co-sen": r"plenaria\s+del\s+senado", "pe": r"\bpleno\b",
           "ec": r"\bdel pleno\b|plenary session", "hn": r"transmisi[oó]n congreso|national congress broadcast",
           "pa": r"pleno de la asamblea", "sv": r"sesi[oó]n plenaria|plenary session", "uy": r"\bsesi[oó]n\b",
           "bo": r"\bsesi[oó]n\b", "py-sen": r"sesi[oó]n.*(senadores|sala del congreso)",
           "py-dip": r"sesi[oó]n|tv c[aá]mara",
           "cr": r"plenario legislativo", "uy-sen": r"sesi[oó]n de la c[aá]mara (de )?senadores|asamblea general",
           "bo-sen": r"sesi[oó]n (ordinaria|extraordinaria)", "ni": r"sesi[oó]n (plenaria|ordinaria)|plenary session",
           "ve": r"sesi[oó]n (ordinaria|especial|extraordinaria) de la asamblea nacional",
           "eu": r".", "sk": r"N[aá]rodn[aá] rada Slovenskej republiky",
           "pt": r"Reuni[aã]o Plen[aá]ria", "au-qld": r"Legislative Assembly Live", "au-nt": r"^question time \d{1,2}/\d{1,2}/\d{4} - nt legislative assembly$", "au-vic": r"^question time: legislative assembly - |^legislative assembly question time: ", "hr": r"sjednica Hrvatskoga sabora"}       # every stream is a debate; the channel's videos (explainers) come after them
# one channel for both chambers: a sitting's title says whose it is ("MS House Floor", "MS Senate Floor")
SITTING.update({
    "de-aus": r"\banhörung\b|\bausschuss|\bausschusses\b",
    "pace": r"\bsitting\b|standing committee meeting(?!.*original)",
    "oscepa": r"session|committee|forum|conference",
    "be-fwb": r"s[ée]ance pl[ée]ni[èe]re",
    "it-tc": r"seduta del consiglio regionale della toscana n",
    "br-to": r"sess[aã]o ordin",
    "br-ba": r"sess[aã]o ordin",
    "br-rs": r"sess[aã]o plen[aá]ria",
    "br-df": r"sess[aã]o ordin",
    "br-pr": r"\| plen[aá]rio|sess[aã]o plen[aá]ria",
    "br-mg": r"reuni[aã]o (ordin|extraordin|especial)",
    "br-am": r"sess[aã]o ordin",
    "br-sp": r"sess[aã]o (ordin|extraordin)",
    "br-pi": r"sess[aã]o plen[aá]ria",
    "be-bru": r"s[ée]ance pl[ée]ni[èe]re",
    "mx-nle": r"^(?!.*comisi[oó]n)(?!.*comparecencia).*sesi[oó]n (p[uú]blica )?(ordinaria|extraordinaria)",
    "au-hor": r"^House of Representatives \|",
    "au-sen": r"^Senate \|",
    "ca-nl": r"NL HoA Live Stream",
    "ca-yt": r"coverage of proceedings",
    "ca-nt": r"assembly, \d+\w* session, day \d+",
    "ca-qc": r"question period|p[ée]riode de questions",
    "ca-ns": r"house of assembly proceedings",
    "ca-pe": r"^[a-z]+ \d{1,2}(st|nd|rd|th), \d{4}$",
    "us-ky-house": r"House Legislative Session",
    "us-ky-sen": r"Senate Legislative Session",
    "us-nc-house": r"^House: Session",
    "us-nc-sen": r"^Senate: Session",
    "us-tn-house": r"House Floor Session",
    "us-al-sen": r"^Alabama Senate(?: (?:special|regular))? session",
    "us-al-house": r"^Alabama House(?: of Representatives)?(?: (?:special|regular) session| part \d|$)",
    "us-sd-house": r"^SD House of Representatives \|",
    "us-sd-sen": r"^SD Senate \|",
    "nl": r"^\d{4}-\d\d-\d\d - (?!.*(procedurevergadering|mededelingen|opening|regeling van werkzaamheden|stemmingen))",
    "es-ga": r"pleno|parlamento de galicia",
    "es-senado": r"sesi[oó]n plenaria(?!.*sonido sala)",
    # not the radio bulletin or the day's digest, whose titles say the plenary too
    "br": r"^(?!.*(?:voz do brasil|resumo do dia)).*(?:plen[aá]rio|sess[aã]o (deliberativa|solene|ordin|extraordin)|\bc[aâ]mara (aprova|vota|analisa|debate)|\bdeputados (aprovam|votam|analisam|debatem)|\baprovad[ao]s?\b)",
    "fr-senat": r"^(?!.*(audition|hearing|press|conf[ée]rence|interview|entretien)).*(questions|discussion|s[ée]ance|projet de loi|proposition de loi|d[ée]bat|debate|\bbill\b|budget)",
    "de-he": r"Plenarsitzung",
    "mx-sin": r"^(?!.*comisi[oó]n)(?!.*comparecencia).*sesi[oó]n (p[uú]blica )?(ordinaria|extraordinaria)",
    "mx-tam": r"sesi[oó]np[uú]blicaordinaria|sesi[oó]n p[uú]blica ordinaria",
    "br-pa": r"sess[aã]o ordin",
    "it-ab": r"^consiglio regionale",
    "it-mh": r"^seduta n",
    "br-ce": r"sess[aã]o ordin",
    "de-by": r"Plenarsitzung der \d+\. Wahlperiode",
    "de-be": r"Plenarsitzung im Abgeordnetenhaus",
    "de-bb": r"Sitzung des Landtags Brandenburg",
    "de-mv": r"Sitzung des Landtages",
    "de-rp": r"Plenarsitzung der \d+\. Wahlperiode",
    "de-sl": r"Landtagssitzung",
    "de-th": r"Sitzung des \d+\. Th[üu]ringer Landtags",
    "be-dg": r"Plenarsitzung des Parlaments",
    "be-vl": r"vergadering$",
    "be-wal": r"s[ée]ance pl[ée]ni[èe]re",
    "it-cm": r"seduta consiliare",
    "it-cl": r"^consiglio regionale del \d",
    "it-ve": r"^consiglio regionale \d",
    "it-lz": r"consiglio regionale - sedut",
    "it-ml": r"seduta\s+n",
    "es-ex": r"sesi[oó]n plenaria",
    "es-md": r"^sesi[oó]n plenaria",
    "it-um": r"seduta dell'assemblea legislativa",
    "it-bs": r"seduta consiglio regionale",
    "br-ms": r"sess[aã]o plen[aá]ria",
    "br-es": r"sess[aã]o ordin",
    "br-mt": r"sess[aã]o ordin",
    "mx-hid": r"^(?!.*comisi[oó]n)(?!.*comparecencia).*sesi[oó]n (p[uú]blica )?(ordinaria|extraordinaria)",
    "mx-cmx": r"^(?!.*comisi[oó]n)(?!.*comparecencia).*sesi[oó]n (p[uú]blica )?(ordinaria|extraordinaria)",
    "mx-jal": r"^(?!.*comisi[oó]n)(?!.*comparecencia).*sesi[oó]n (p[uú]blica )?(ordinaria|extraordinaria)",
    "mx-que": r"^(?!.*comisi[oó]n)(?!.*comparecencia).*sesi[oó]n (p[uú]blica )?(ordinaria|extraordinaria)",
    "mx-oax": r"^(?!.*comisi[oó]n)(?!.*comparecencia).*sesi[oó]n (p[uú]blica )?(ordinaria|extraordinaria)",
    "mx-gua": r"^(?!.*comisi[oó]n)(?!.*comparecencia).*sesi[oó]n (p[uú]blica )?(ordinaria|extraordinaria)",
    "mx-mic": r"^(?!.*comisi[oó]n)(?!.*comparecencia).*sesi[oó]n (p[uú]blica )?(ordinaria|extraordinaria)",
    "mx-ver": r"^(?!.*comisi[oó]n)(?!.*comparecencia).*sesi[oó]n (p[uú]blica )?(ordinaria|extraordinaria)",
    "br-go": r"^sess[aã]o (ordin|extraordin)",
    "br-pb": r"sess[aã]o (ordin|extraordin)",
    "br-ro": r"sess[aã]o (ordin|extraordin)",
    "br-pe": r"reuni[aã]o plen[aá]ria",
    "mx-yuc": r"^(?!.*comisi[oó]n).*sesi[oó]n (del pleno|ordinaria|extraordinaria)",
    "mx-gro": r"^(?:\w+ )?sesi[oó]n \d",
    "br-ma": r"^sess[aã]o plen[aá]ria",
    "br-al": r"^sess[aã]o (ordin|extraordin)",
    "br-ac": r"sess[aã]o (ordin|extraordin)",
    "br-ap": r"^\d+ª sess[aã]o (ordin|extraordin)",
    "br-rn": r"sess[aã]o (ordin|extraordin)[^-]* - \d\d \d\d \d\d",
    "br-sc": r"^sess[aã]o (ordin|extraordin)",
    "br-se": r"^sess[aã]o plen[aá]ria",
    "mx-agu": r"^(?!.*(comisi[oó]n|solemne|comparecencia|resumen|en breve|entrevista)).*sesi[oó]n (p[uú]blica )?(ordinaria|extraordinaria)",
    "mx-bcs": r"^(?!.*(comisi[oó]n|solemne|comparecencia|resumen|en breve|entrevista)).*sesi[oó]n (p[uú]blica )?(ordinaria|extraordinaria)",
    "mx-cam": r"^(?!.*(comisi[oó]n|solemne|comparecencia|resumen|en breve|entrevista)).*sesi[oó]n (p[uú]blica )?(ordinaria|extraordinaria)",
    "mx-chp": r"^(?!.*(comisi[oó]n|solemne|comparecencia|resumen|en breve|entrevista)).*sesi[oó]n (p[uú]blica )?(ordinaria|extraordinaria)",
    "mx-coa": r"^(?!.*(comisi[oó]n|solemne|comparecencia|resumen|en breve|entrevista)).*sesi[oó]n del (primer|segundo|tercer) per[ií]odo",
    "mx-col": r"^(?!.*(comisi[oó]n|solemne|comparecencia|resumen|en breve|entrevista)).*sesi[oó]n (p[uú]blica |permanente|ordinaria|extraordinaria)",
    "mx-mex": r"^\d+/\d+/\d+: sesi[oó]n deliberante",
    "mx-pue": r"^(?!.*(comisi[oó]n|solemne|comparecencia|resumen|en breve|entrevista)).*sesi[oó]n (p[uú]blica )?(ordinaria|extraordinaria)",
    "mx-roo": r"^sesi[oó]n n[uú]mero \d",
    "mx-slp": r"^\d{8} sesi[oó]n (ordinaria|extraordinaria)",
    "mx-son": r"^(?!.*(comisi[oó]n|solemne|comparecencia|resumen|en breve|entrevista)).*sesi[oó]n (p[uú]blica )?(ordinaria|extraordinaria)",
    "mx-tla": r"^(?!.*(comisi[oó]n|solemne|comparecencia|resumen|en breve|entrevista)).*sesi[oó]n (p[uú]blica )?(ordinaria|extraordinaria)",
    "br-rr": r"^(ao vivo - )?sess[aã]o (plen[aá]ria|ordin[aá]ria|extraordin[aá]ria)",
    "mx-dur": r"^(?!.*(comisi[oó]n|solemne|comparecencia|resumen)).*#?\w*sesi[oó]n ?(ordin|ordian|extraordin)",
    "mx-mor": r"^sesi[oó]n (ordinaria|extraordinaria)",
    "mx-nay": r"^\W*(\w+ )?sesi[oó]n p[uú]blica",
    "mx-tab": r"^(?!.*(solemne|solmne|comisi[oó]n)).*sesi[oó]n (ordinaria|extraordinaria)",
    "mx-zac": r"^(sesi[oó]n (ordinaria|extraordinaria)|(ordinary|regular|extraordinary) session)$",
    "mx-bc": r"^(?!.*comisi[oó]n).*sesi[oó]n (ordinaria|extraordinaria|de (clausura|instalaci[oó]n))",
    "mx-chh": r"^(?!.*comisi[oó]n)(?!.*comparecencia).*sesi[oó]n (p[uú]blica )?(ordinaria|extraordinaria)",
})
SHARED = {cc: (r"\bsenate\b" if cc.endswith("-sen") else r"\b(house|assembly)\b")
          for cc, v in US_CHANNELS.items() if sum(1 for w in US_CHANNELS.values() if w[0] == v[0]) > 1}
SHARED.update({"au-hor": r"^House of Representatives \|", "au-sen": r"^Senate \|"})
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December")
RECOGNISED = re.compile(r"recogni[sz](e|ed|es|ing)$")
# channels whose sitting titles carry no date ("19ª Sesión Ordinaria"): the day is the video's own date
UNDATED = {"pace", "oscepa", "ca-nt", "us-nc-house", "us-nc-sen", "us-al-sen", "us-al-house", "ar-k-dip", "ar-h", "ar-w-dip", "ar-w-sen", "ar-e-sen", "ar-f", "ar-z", "ar-s-sen", "ar-a-dip", "ar-a-sen",
           "ar-c", "ar-b-sen", "bo-sen", "ar-l", "ar-k-sen", "ar-e-dip",
            "de-by", "de-th", "it-bs", "mx-hid", "mx-que", "mx-oax", "fr-senat", "br", "es-ga", "br-ap", "mx-cam", "mx-col", "mx-zac"}
UNDATED_LOOKS = 8                   # newest sitting videos whose own date is asked for
NOT_THEM = {"presidente", "presidenta", "president", "consejero", "consejera", "conseller", "consellera",
            "vicepresidente", "vicepresidenta", "vicepresident", "vicepresidenta", "ministro", "ministra"}
LOOK_BACK = 25                      # words before "la palabra" in which the member is named
OPEN_END = 600                      # seconds given to the sitting's last turn, which no next handover ends
LONGEST_TURN = 900                  # a turn the chair's next call is long in coming is held to fifteen minutes
LOOK_AHEAD = 10                     # words after it, where Argentina's chairs name them ("... el señor diputado Pérez")
LISTED = 80                         # newest videos looked through on each of the channel's tabs


def yt_dlp():
    for path in (shutil.which("yt-dlp"), os.path.expanduser("~/.local/bin/yt-dlp")):
        if path and os.path.exists(path):
            return path
    raise ValueError("yt-dlp isn't installed on the Mini (tools/macmini_setup.sh step 3).")


def _base():
    cmd = [yt_dlp(), "--no-warnings", "--no-progress"]
    node = shutil.which("node") or ("/opt/homebrew/bin/node" if os.path.exists("/opt/homebrew/bin/node") else None)
    if node:
        cmd += ["--js-runtimes", "node:%s" % node]
    return cmd


# in the channel's own language too, as titles are asked for in it (15 December 2026: Honduras's sittings answered
# "Este vídeo no está disponible", so the Android client was never tried)
REFUSED_WEB = r"This video is not available|page needs to be reloaded|v[ií]deo no est[aá] disponible|" \
              r"v[ií]deo n[aã]o est[aá] dispon[ií]vel|evento en directo ha terminado"


def _run(args, timeout=300, lang=None):
    got = _proc(args, timeout, lang)
    if got.returncode != 0:
        raise OSError((got.stderr or "yt-dlp failed").strip().splitlines()[-1][:200])
    return got.stdout


def _proc(args, timeout=300, lang=None):
    """yt-dlp's finished process (stdout, stderr, returncode), asked once more as the Android client when the
    web client calls the video unavailable."""
    # the channel's own language for titles: without it YouTube may hand back machine-translated English ones
    # ("ORDINARY SESSION - NOVEMBER 25, 2026"), whose dates the title match cannot read
    extra = ["--extractor-args", "youtube:lang=%s" % lang] if lang else []
    got = subprocess.run(_base() + extra + args, capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL)
    if got.returncode != 0 and re.search(REFUSED_WEB, got.stderr or ""):
        # 6 December 2026: YouTube's web client answers "This video is not available" for some chambers'
        # sittings (Newfoundland and Labrador, Lazio, Molise, Puebla) that its Android client serves whole,
        # automatic captions included: asked once more as that client
        android = ["--extractor-args", "youtube:%splayer_client=android" % ("lang=%s;" % lang if lang else "")]
        if "--skip-download" in args:
            android.append("--ignore-no-formats-error")
        got = subprocess.run(_base() + android + args, capture_output=True, text=True, timeout=timeout,
                             stdin=subprocess.DEVNULL)
    return got


MONATE = ("Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober",
          "November", "Dezember")
MOIS = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre",
        "novembre", "décembre")
MESI = ("gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre",
        "novembre", "dicembre")
MESES_PT = ("janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro",
            "novembro", "dezembro")
MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
         "noviembre", "diciembre")


def us_date_forms(day):
    """An American channel's ways: month first ("December 3, 2026", "12/3/2026", "2026-12-03", "4 December, 2026")."""
    month = MONTHS[day.month - 1]
    return {"%s %d, %d" % (month, day.day, day.year), "%s %d %d" % (month, day.day, day.year),
            "%s %d, %d" % (month[:3], day.day, day.year), "%s. %d, %d" % (month[:3], day.day, day.year),
            "%d %s, %d" % (day.day, month, day.year), "%d %s %d" % (day.day, month, day.year),
            "%d/%d/%d" % (day.month, day.day, day.year), "%02d/%02d/%d" % (day.month, day.day, day.year),
            "%d/%d/%02d" % (day.month, day.day, day.year % 100), "%02d/%02d/%02d" % (day.month, day.day, day.year % 100),
            "%d-%d-%d" % (day.month, day.day, day.year), "%02d-%02d-%d" % (day.month, day.day, day.year),
            "%d-%d-%02d" % (day.month, day.day, day.year % 100),              # Kentucky's "(2-26-26)"
            "%02d.%02d.%02d" % (day.month, day.day, day.year % 100), day.isoformat(), day.strftime("%Y%m%d"),
            "%d.%d.%02d" % (day.month, day.day, day.year % 100), "%s %02d, %d" % (month[:3], day.day, day.year)}


def uk_date_forms(day):
    """A British channel's ways: day first ("01 December 2026", "1 December 2026", "01/12/2026")."""
    month = MONTHS[day.month - 1]
    return {"%d %s %d" % (day.day, month, day.year), "%02d %s %d" % (day.day, month, day.year),
            "%d %s %d" % (day.day, month[:3], day.year), "%02d %s %d" % (day.day, month[:3], day.year),
            day.strftime("%d/%m/%Y"), day.strftime("%d.%m.%Y"), day.isoformat()}


def date_forms(day, cc=""):
    """The ways the channels write a sitting's day in its title ("3 de diciembre de 2026": Argentina's)."""
    if str(cc).startswith("us-") and CHANNELS.get(cc, ("", "", "en"))[2] == "en":
        return us_date_forms(day)
    if str(cc).startswith("gb-"):
        return uk_date_forms(day)
    nth = {1: "st", 2: "nd", 3: "rd", 21: "st", 22: "nd", 23: "rd", 31: "st"}.get(day.day, "th")
    if cc in ("au-hor", "au-sen", "au-nt"):   # "Senate | 25/11/2026", "Question Time 26/11/2026 - NT ..."
        return {day.strftime("%d/%m/%Y"), "%d/%d/%d" % (day.day, day.month, day.year)}
    if cc == "au-vic":               # "Question Time: Legislative Assembly - 24 September 2026"
        return {"%d %s %d" % (day.day, MONTHS[day.month - 1], day.year)}
    if str(cc).startswith("au-"):    # "Thursday 3rd December 2026", "Thursday 19th Nov 2026"
        return {"%d%s %s %d" % (day.day, nth, m, day.year) for m in (MONTHS[day.month - 1], MONTHS[day.month - 1][:3])}
    if cc in RIDING_CHANNELS:        # "December 2nd, 2026" too, and Quebec's "18 février 2026", "1er décembre 2026"
        own = {"%s %d%s, %d" % (MONTHS[day.month - 1], day.day, nth, day.year)}
        if cc == "ca-qc":
            mois = MOIS[day.month - 1]
            own |= {"%d %s %d" % (day.day, mois, day.year), "%s %s %d" % ("1er" if day.day == 1 else day.day, mois, day.year)}
        return us_date_forms(day) | own
    if cc == "es-ex":                # "2026_12_03 Sesión Plenaria nº 22"
        return {day.strftime("%Y_%m_%d")}
    if cc == "nl":                   # Debat Indirect's "2026-11-24 - Begroting ..."
        return {day.isoformat()}
    if cc == "hr":                   # "4 12 2026 - 13. sjednica Hrvatskoga sabora, 11. saziv"
        return {"%d %d %d" % (day.day, day.month, day.year)}
    if cc == "pt":                   # "2026 12 04 - Reunião Plenária"
        return {day.strftime("%Y %m %d")}
    if cc in ("br-com", "br-senado-com"):
        cc = cc[:-4]                 # Brazil's committees are dated as its plenary: "– 16/12/26"
    if str(cc).endswith("-com") and cc in COMMITTEE_OF.values():   # "COMISIÓN DE ACUERDOS 18-12-26", "- 2-12-26 -"
        mes = MESES[day.month - 1]           # and Colombia's Senate's "DICIEMBRE 10 de 2026", "DICIEMBRE 11 DE 2026"
        plen = next((p for p, c in COMMITTEE_OF.items()
                     if c == cc and (p in LIKE_PLENARY or p in REGIONAL_COM or c in MLA_CALLED)), None)
        return {"%d-%d-%02d" % (day.day, day.month, day.year % 100), day.strftime("%d-%m-%y"),
                "%s %d de %d" % (mes, day.day, day.year), "%s %02d de %d" % (mes, day.day, day.year)} | date_forms(day) | (
                    date_forms(day, plen) if plen else set())    # and as its plenary's: Costa Rica's "16 diciembre 2026"
    if cc in ("br-senado", "br"):    # "7/12/26", "07/12/2026"
        return {"%d/%d/%02d" % (day.day, day.month, day.year % 100), day.strftime("%d/%m/%y"),
                day.strftime("%d/%m/%Y"), "%d/%d/%d" % (day.day, day.month, day.year)}
    if cc in REGIONAL_CHANNELS and CHANNELS[cc][2] in ("de", "it", "pt"):
        # the regional parliaments' own titles (6 December 2026): "26. November 2026", "26.11.26",
        # "24 NOVEMBRE 2026", "03 de Dezembro de 2026", and Paraná's yearless "AO VIVO – 01/12 |"
        month = {"de": MONATE, "it": MESI, "pt": MESES_PT}[CHANNELS[cc][2]][day.month - 1]
        own = {"%d. %s %d" % (day.day, month, day.year), "%02d. %s %d" % (day.day, month, day.year),
               "%d %s %d" % (day.day, month, day.year), "%02d %s %d" % (day.day, month, day.year),
               "%d de %s de %d" % (day.day, month, day.year), "%02d de %s de %d" % (day.day, month, day.year),
               "%02d.%02d.%02d" % (day.day, day.month, day.year % 100), "%02d.%02d.%d" % (day.day, day.month, day.year)}
        if cc == "br-pr":
            own.add("– %02d/%02d" % (day.day, day.month))
        if cc == "br-rn":            # "TV AL RN - SESSÃO ORDINÁRIA - 08 12 26"
            own.add(day.strftime("%d %m %y"))
        return own | date_forms(day)
    mes = MESES[day.month - 1]
    if cc == "cr":                   # "03 Diciembre 2026", and Costa Rica's "Setiembre"
        forms = set()
        for m in {mes, mes.replace("septiembre", "setiembre")}:
            forms |= {"%02d %s %d" % (day.day, m, day.year), "%d %s %d" % (day.day, m, day.year),
                      "%02d de %s %d" % (day.day, m, day.year), "%d de %s de %d" % (day.day, m, day.year)}
        return forms | date_forms(day)
    if str(cc).startswith("mx-") and cc not in ("mx-gro", "mx-bc"):     # "10 DE DICIEMBRE DEL 2026", "15/Diciembre/2026", "20261117"
        return {"%d de %s del %d" % (day.day, mes, day.year), "%02d de %s del %d" % (day.day, mes, day.year),
                "%d/%s/%d" % (day.day, mes, day.year), "%02d/%s/%d" % (day.day, mes, day.year)} | date_forms(day) | (
                    {day.strftime("%d.%m.%y")} if cc == "mx-jal" else set())   # Jalisco's "| 18.12.26." (22 December 2026)
    if cc == "mx-gro":               # "Sesión 09 diciembre 2026."
        return {"%02d %s %d" % (day.day, mes, day.year)} | date_forms(day)
    if cc == "mx-bc":                # "Sesión Ordinaria Nov 26 2026", "Sesión Ordinaria 2da Parte Nov 06 26"
        return {"%s %02d %d" % (mes[:3], day.day, y) for y in (day.year, day.year % 100)} | date_forms(day)
    if cc in ("pe", "uy", "ar-m-dip"):  # "04 DE DICIEMBRE", "Miércoles de Sesión - 25 de Noviembre": no year
        return date_forms(day) | {"%02d de %s" % (day.day, mes), "%d de %s" % (day.day, mes)}
    return {"%d %s %d" % (day.day, mes, day.year),           # Chile's "Miércoles 4 noviembre 2026"
            "%d de %s de %d" % (day.day, mes, day.year), "%02d de %s de %d" % (day.day, mes, day.year),
            "%d de %s %d" % (day.day, mes, day.year), "%02d de %s %d" % (day.day, mes, day.year), "%02d.%02d.%d" % (day.day, day.month, day.year),
            "%02d-%02d-%02d" % (day.day, day.month, day.year % 100), "%d-%d-%d" % (day.day, day.month, day.year),
            "%02d_%02d_%d" % (day.day, day.month, day.year),
            day.strftime("%Y%m%d"), day.strftime("%d/%m/%Y"), "%d/%d/%d" % (day.day, day.month, day.year),
            "%d/%02d/%d" % (day.day, day.month, day.year), day.strftime("%d/%m/%y"), day.strftime("%d-%m-%Y")}


def _english_day(title, day):
    """Does "PACE autumn 2026 – 36th sitting – 2 October" or "Standing Committee Meeting, Andorra, 7 Oct. 2026" carry
    this day? The year may stand anywhere in the title."""
    month = day.strftime("%B")
    if not re.search(r"(?<!\d)0?%d\s+%s(?:%s)?\b" % (day.day, month[:3], month[3:] or "x"), title, re.I):
        return False
    years = re.findall(r"\b(20\d\d)\b", title)
    return not years or str(day.year) in years


def on_day(listing, day, cc=""):
    """[(id, title)] -> those whose title carries the day, sittings (pleno, ple, plenaria) first."""
    if cc in ASSEMBLY_CHANNELS:
        return [(i, t) for i, t in listing if _english_day(t, day)]
    forms = date_forms(day, cc)
    if cc in SHARED:
        listing = [(i, t) for i, t in listing if re.search(SHARED[cc], t, re.I)]
    listing = [(i, " ".join(t.split())) for i, t in listing]
    got = [(i, t) for i, t in listing
           if any(re.search(r"(?<![\d/.-])%s(?![\d]|[/.-]\d)" % re.escape(f), t, re.I) for f in forms)]
    return sorted(got, key=lambda it: 0 if re.search(r"\b(ple(no|ns|naria)?|sesi[oó]n|session|floor|hemiciclo)\b",
                                                     it[1], re.I) else 1)


DEEP = 600                          # newest videos looked through for a day further back than LISTED reaches


def listing(channel, lang=None, depth=None, tabs=("streams", "videos")):
    out = []
    for tab in tabs:
        try:
            text = _run(["--flat-playlist", "-I", "1:%d" % (depth or LISTED), "--print", "%(id)s\t%(title)s",
                         "https://www.youtube.com/channel/%s/%s" % (channel, tab)], lang=lang)
        except OSError:
            continue
        out += [tuple(line.split("\t", 1)) for line in text.splitlines() if "\t" in line]
    return out


def words_of(json3):
    """A json3 caption file -> [(seconds, word)]."""
    out = []
    for e in json3.get("events") or []:
        t0 = e.get("tStartMs", 0)
        for s in e.get("segs") or []:
            for w in (s.get("utf8") or "").split():
                out.append(((t0 + s.get("tOffsetMs", 0)) / 1000.0, w))
    return out


def name_after(cc):
    """Argentina's chairs name the member after "tiene la palabra"; Spain's before it, except Galicia's and
    Madrid's ("Tiene la palabra ahora el señor Fernández Lara en representación del Grupo ...")."""
    return str(cc).startswith("ar-") or cc in LATAM_CHANNELS or cc in ("es-ga", "es-md") or cc in CATALAN_COM


# The Balearic and Catalan committee chairs (heard on the Mini, 22 December 2026) name the member after "té la
# paraula" ("Per part del grup parlamentari Més per Mallorca, té la paraula la senyora Carrió") and thank the one
# before it ("Moltes gràcies, senyora Gomila. Té la paraula, senyor Boades"), so they are read one way only. Whisper
# hears the Mallorcan article too: "té sa paraula", "té a paraula".
CATALAN_COM = {"es-ib-com", "es-ct-com"}
# Every committee stream of the day is queued at once and one already heard is read meanwhile (22 December 2026):
# the Parliament of Catalonia titles each "Comissions 21/12/26 10:00", so the one asked for can't be told by its title,
# and one still unheard raised "Queued" before the heard one holding the turn was read.
HEAR_ALL.update(CATALAN_COM)


THANKS_OPEN = {"muchas", "moltes", "moitas", "gracias", "gracies", "grazas", "gracia"}   # a speech's first word
BOTH_WAYS = {"es-senado"}           # "tiene la palabra el senador García" and "senador Blanch. Tiene la palabra."


def turns(words, name, after=False, galician=False):
    """The member's turns [(from, to)] in seconds: from each "tiene la palabra" given to them to the next.
    Every surname word asked for named just before it ("Martínez Alpañez", not "Martínez Nieto"), or the last
    one alone ("Gracias, señor Antelo"); the first surname alone only when neither is ever heard."""
    marks = [i for i in range(1, len(words) - 1)
             if ((ev.fold(words[i][1]) == "la" or ev.fold(words[i][1]) == "sa" and ev.fold(words[i + 1][1]) == "paraula"
                  or ev.fold(words[i][1]) == "a" and ev.fold(words[i + 1][1]) == "paraula"
                  and ev.fold(words[i - 1][1]) in ("te", "tens")) and ev.fold(words[i + 1][1]) in ("palabra", "paraula")
                 and (after or ev.fold(words[i - 1][1]) in ("tiene", "tienen", "te", "ten", "tens")
                      or ev.fold(words[i - 1][1]) == "usted" and ev.fold(words[i - 2][1]) == "tiene"))
             or (galician and ev.fold(words[i][1]) == "a" and ev.fold(words[i + 1][1]) == "palabra"
                 and ev.fold(words[i - 1][1]) in ("ten", "tes", "tenen"))]
    if after:     # "Tiene la palabra. La palabra, diputada Huanque": one handover, the later mark
        marks = [m for k, m in enumerate(marks) if k + 1 == len(marks) or marks[k + 1] - m > 3]
    names = [w for w in ev.fold(name).split() if len(w) > 2]
    surnames = names[1:] or names
    found = set()
    for k, need in enumerate((surnames, surnames[-1:], surnames[:1])):
        if k == 2 and found:
            break
        for n, i in enumerate(marks):
            if after:
                stop = min(i + 2 + LOOK_AHEAD, marks[n + 1] if n + 1 < len(marks) else len(words))
                ahead = [ev.fold(w) for _t, w in words[i + 2:stop]]
                hits = [k for k, w in enumerate(ahead) if w in need]
                if not hits or not all(w in ahead for w in need) or set(ahead[:hits[0]]) & NOT_THEM:
                    continue
                last = i + 2 + hits[-1]
                start = words[min(last + 1, len(words) - 1)][0] + 0.5
                m = n + 1                 # "... la senyora Carrió quan vulgui, 5 minuts. Té sa paraula. Moltes
                while m < len(marks) and marks[m] - i < 40 and _w(words, marks[m] + 2) in THANKS_OPEN:
                    m += 1                # gràcies, presidenta": the floor given again, bare, to the same member
                end = words[marks[m]][0] if m < len(marks) else start + OPEN_END
                found.add((start, end))
                continue
            since = marks[n - 1] + 2 if n else 0          # never back past the floor given before
            before = [ev.fold(w) for _t, w in words[max(since, i - LOOK_BACK):i]]
            hits = [k for k, w in enumerate(before) if w in need]
            if not hits or not all(w in before for w in need) or set(before[hits[-1]:]) & NOT_THEM:
                continue
            start = words[i + 1][0] + 1.0
            end = words[marks[n + 1]][0] if n + 1 < len(marks) else start + OPEN_END
            found.add((start, end))
    return sorted(found)


GROUP_CALLED = {"es-mu-com"}         # Murcia's committee chair names the group, then its member, no "la palabra"
GROUP_WORDS = {"grupo", "parlamentario", "socialista", "popular", "vox", "mixto", "podemos", "izquierda"}
MEMBER_TITLES = {"don", "dona", "senor", "senora"}


def turns_group(words, name):
    """Murcia's committee chair (22 December 2026) gives the floor once ("tiene la palabra por el Grupo Socialista
    doña ...") and then calls each group's member without it: "Por el grupo parlamentario Vox, doña María José
    Ruiz. Muchas gracias, presidente." A title just after a group's name, every surname asked for heard after it
    before the sentence ends, and the member's thanks opening the next: the turn runs from the thanks to the
    next such call or "la palabra", held to LONGEST_TURN."""
    names = [w for w in ev.fold(name).split() if len(w) > 2]
    surnames = names[1:] or names
    calls, ends = [], []
    for i in range(1, len(words) - 2):
        if _w(words, i) not in MEMBER_TITLES or not ({_w(words, k) for k in range(max(0, i - 4), i)} & GROUP_WORDS):
            continue
        j = i + 1
        while j < min(len(words), i + 7) and words[j - 1][1][-1:] not in ".?!":
            j += 1
        if words[j - 1][1][-1:] not in ".?!" or not any(_w(words, k) in ("gracias", "gracies") for k in (j, j + 1)):
            continue
        calls.append(i)
        said = [_w(words, k) for k in range(i + 1, j)]
        if all(n in said for n in surnames) or (len(surnames) > 1 and surnames[0] in said):
            ends.append((i, j))
    palabra = [i for i in range(1, len(words) - 1) if _w(words, i) == "la" and _w(words, i + 1) == "palabra"]
    out = []
    for i, j in ends:
        start = words[j][0]
        after = [k for k in calls + palabra if k > j]
        end = words[min(after)][0] if after else start + OPEN_END
        out.append((start, min(end, start + LONGEST_TURN)))
    return out


def _w(words, k):
    return ev.fold(words[k][1]).strip(".,;:!?'\"»«") if 0 <= k < len(words) else ""


def mark_recognised(words, i):
    """An American chair: "the chair recognizes Senator Smith", "Representative Smith, you are recognized"."""
    return (8, 10) if RECOGNISED.match(_w(words, i)) else None


def mark_bare_title(words, i):
    """Connecticut's chair calls a member by title and surname alone, and the member thanks the chair: "Thank you,
    Senator Wong. Senator Cohen. Thank you, Madam President" (8 December 2026). The title opens its own sentence
    and the surname closes it; the member thanked before it is never the one called. Rhode Island's Speaker adds
    "please" ("Representative Knight, please. Thank you, Mr. Speaker"), and "please vote" is no handover."""
    raw = lambda k: words[k][1] if 0 <= k < len(words) else ""
    if _w(words, i) not in ("senator", "representative", "rep") or not (i == 0 or raw(i - 1)[-1:] in ".?!"):
        return None
    for n in (1, 2):                    # "Senator Cohen." or "Senator Maher Cohen."
        if raw(i + n)[-1:] in ".?!":
            return (0, n) if _w(words, i + n + 1) == "thank" else None
        if raw(i + n)[-1:] == "," and raw(i + n + 1).lower() == "please.":   # Rhode Island's "Representative
            return (0, n) if _w(words, i + n + 2) == "thank" else None      # Knight, please. Thank you, Mr. Speaker"
    return None


def mark_recognised_or_bare(words, i):
    return mark_bare_title(words, i) or mark_recognised(words, i)


def mark_called(words, i):
    """The Northern Ireland Speaker: "I call Cara Hunter" (the name after the call, never the member thanked
    before it: "Thank you, Deborah. I call Connie Egan")."""
    return (0, 10) if _w(words, i) == "call" and _w(words, i - 1) == "i" else None


def mark_wort(words, i):
    """A German chair: "Das Wort hat jetzt Frau Ministerin Prien" (the name after) or "erteile ich der
    Abgeordneten Gerit Huy das Wort." (the name before)."""
    if _w(words, i) != "wort" or _w(words, i - 1) != "das":
        return None
    if _w(words, i + 1) in ("hat", "erteile", "erteilt", "nun", "jetzt"):
        return (0, 12)
    return (8, 0) if words[i][1].rstrip()[-1:] in ".,;:!?" else (8, 10)


PL_TITLES = {"pan", "pani", "pana", "pania", "senator", "senatora", "senatorowi", "senatorka", "minister",
             "ministra", "ministrze"}


def mark_prosze(words, i):
    """A Polish chair: "Bardzo proszę, pan senator Brejza", "senator Tomasz Lenz, bardzo proszę" ("proszę
    państwa", in a speech, is no handover)."""
    if _w(words, i) != "prosze":
        return None
    return (6, 6) if any(_w(words, k) in PL_TITLES for k in range(i - 3, i + 4) if k != i) else None


def _to_change(words, i, reach):
    """`reach`, or fewer words where the captions change speaker first: "Com a palavra, o meu amigo deputado Diogo Moraes.
    >> Deputada Simone Santana, primeiro, lhe parabenizar" gives Moraes the floor, not Santana (Pernambuco, 9 December 2026)."""
    return next((k - 1 for k in range(1, reach + 1) if i + k < len(words) and words[i + k][1] == ">>"), reach)


def mark_palavra(words, i):
    """A Brazilian chair: "Concedo a palavra ao senador Paulo Paim" (the name after) or "Senador Izalci Lucas.
    Com a palavra, Vossa Excelência." (before); "o uso da palavra" is no handover."""
    if _w(words, i) != "palavra" or _w(words, i - 1) != "a":
        return None
    nxt = _w(words, i + 1)
    if nxt in ("vossa", "v", "v.", "voce"):
        return (8, 0)
    return (0, _to_change(words, i, 12)) if nxt in ("ao", "a", "o", "pela", "para", "à") else (8, _to_change(words, i, 10))


def mark_assembly_member(words, i):
    """The London Assembly's Chair: "Assembly Member Russell, please. >>" (the name after). The Mayor naming
    a member in an answer ("..., Assembly Member Tor, so I'll ...") is no handover: the Chair's is followed by
    "please" or by the captions' change of speaker (">>")."""
    if _w(words, i) != "member" or _w(words, i - 1) != "assembly":
        return None
    near = [words[k][1] for k in range(i + 1, min(len(words), i + 7))]
    return (0, 4) if ">>" in near or any(_w(words, k) == "please" for k in range(i + 1, i + 5)) else None


def mark_paci(words, i):
    """A Slovak chair: "Pán poslanec Vančo, nech sa páči." (the name before), now and then "Nech sa páči, pani
    poslankyňa Jurík" (after); a speaker's "čo sa im páči" is no handover."""
    if _w(words, i) != "paci" or _w(words, i - 1) != "sa" or _w(words, i - 2) != "nech":
        return None
    return (8, 4)


def mark_favor(words, i):
    """A Portuguese chair: "Senhor deputado Rui Rocha da Iniciativa Liberal, faz favor" (the name before), or
    "Dou a palavra à senhora deputada Paula Santos" (after: the Brazilian Senate's marker)."""
    if _w(words, i) == "favor" and _w(words, i - 1) == "faz":
        return (10, 0)
    return mark_palavra(words, i)


def mark_izvolite(words, i):
    """A Croatian chair: "Za povredu poslovnika se javio kolega Ivo Zelić. Izvolite." (the name before), or
    "Riječ ima zastupnik Ivo Zelić" (after)."""
    if _w(words, i) in ("izvolite", "izvolte", "zvolite"):
        return (5, 0)            # the name just before: not the speaker the chair thanks first ("Hvala kolegice Puljak.")
    if _w(words, i) == "ima" and _w(words, i - 1) in ("rijec", "rec"):
        return (0, 8)
    return None


def mark_parola(words, i):
    """An Italian chair: "Ha la parola il consigliere Rossi", "Do la parola alla consigliera Bianchi" (the name
    after), or "Consigliere Rossi, prego, ha la parola." (before); "chiedo la parola" from the floor is none."""
    if _w(words, i) != "parola" or _w(words, i - 1) != "la":
        return None
    if _w(words, i - 2) in ("chiedo", "chiede", "chiesto"):
        return None
    nxt = _w(words, i + 1)
    if nxt in ("il", "la", "al", "alla", "all", "allo", "ai", "a", "per", "l", "lei") or re.match(r"(l|all|dell)[\s'’]\w", nxt):
        return (0, 10)                  # and "Ha la parola l'onorevole Rossi", one word in a transcript (20 December 2026)
    return (8, 0) if _w(words, i - 2) in ("ha", "prego") else (6, 8)


def mark_facolta(words, i):
    """The Sicilian Assembly's chair (8 December 2026): "È iscritto a parlare l'onorevole Catanzaro. Ne ha
    facoltà." (the name before "ne ha facoltà", after "iscritto a parlare"), or "ha la parola"."""
    got = mark_parola(words, i)
    if got:
        return got
    w = _w(words, i)
    if w in ("facolta", "facoltà") and _w(words, i - 1) == "ha":
        return (8, 0)
    if w == "parlare" and _w(words, i - 1) == "a" and _w(words, i - 2) in ("iscritto", "iscritta", "iscritti"):
        return (0, 6)
    if w == "onorevole":
        # heard 25 November 2026: "Prego, onorevole Lavardera.", "Chiesto di intervenire l'onorevole Venezia.",
        # "Grazie Assessore. Onorevole Catanzaro." (a call opening its sentence); not "Grazie, onorevole Campo."
        before = _w(words, i - 1)
        if before == "prego" or before in ("l", "l'") and _w(words, i - 2).startswith("interven"):
            return (0, 3)
        if i > 0 and words[i - 1][1].rstrip()[-1:] in ".?!" and before not in ("grazie",):
            return (0, 3)
    return None


def mark_prego(words, i):
    """An Italian regional chair who hands over with "prego" (Abruzzo and the Marche, read 6 December 2026):
    "collega Paolucci, prego. >>", "prego, collega Taglieri. >>", "la parola al consigliere Nobili, prego. >>":
    the name just before or after, and the captions' change of speaker (">>") right after; "ha la parola" too."""
    got = mark_parola(words, i)
    if got:
        return got
    if _w(words, i) != "prego":
        return None
    return (6, 4) if any(words[k][1] == ">>" for k in range(i + 1, min(len(words), i + 6))) else None


BR_CUES = ("convido", "convidando", "convida", "orador", "oradora", "dispoe", "dispora", "palavra", "tribuna",
           "discutir", "encaminhar", "tempo")


def mark_tribuna(words, i):
    """A Brazilian assembly's chair who calls the next speaker without "a palavra" (Ceará, read 6 December
    2026): "convido já a deputada Lia Gomes para fazer uso da palavra. >>", "próxima oradora doutora Silvana.
    Senhora dispõe lá de 10 minutos, doutora Silvana. >>": the captions' change of speaker (">>") after a call
    that names the member; a thanks naming someone ("parabéns, deputado Thomaz Holanda") is no call."""
    if words[i][1] != ">>":
        return None
    return (14, 0) if any(_w(words, k) in BR_CUES for k in range(max(0, i - 14), i)) else None


def mark_parole(words, i):
    """A Belgian (francophone) chair: "La parole est à M. Dupont", "Je donne la parole à Mme Durant" (after),
    or "Monsieur Dupont, vous avez la parole." / "M. Dupont a la parole." (before)."""
    if _w(words, i) != "parole" or _w(words, i - 1) != "la":
        return None
    if _w(words, i - 2) in ("demande", "demandez", "demander"):
        return None
    nxt = _w(words, i + 1)
    if nxt in ("est", "a", "au", "aux", "pour"):
        return (0, 10)
    return (8, 0) if _w(words, i - 2) in ("avez", "a") else (6, 8)


def mark_woord(words, i):
    """A Flemish chair: "Het woord is aan de heer Peeters", "Ik geef het woord aan mevrouw Jansen" (after), or
    "Mevrouw Jansen heeft het woord." (before); "ik vraag het woord" from the floor is none."""
    if _w(words, i) != "woord" or _w(words, i - 1) != "het":
        return None
    if _w(words, i - 2) in ("vraag", "vraagt", "gevraagd"):
        return None
    if _w(words, i + 1) in ("is", "aan", "gaat", "voor"):
        return (0, 10)
    return (8, 0) if _w(words, i - 2) in ("heeft", "hebt") else (6, 8)


def mark_parole_woord(words, i):
    """The Brussels Parliament's chair, in French or Dutch: "La parole est à M. Dupont", "Het woord is aan de
    heer Peeters"."""
    return mark_parole(words, i) or mark_woord(words, i)


def mark_voz(words, i):
    """A Mexican state congress's chair: "se concede el uso de la voz al diputado Carlos Ruiz", "Se concede la
    palabra a la diputada Cynthia Delgado", "tiene el uso de la palabra el diputado Roberto Medina", Tamaulipas's
    "tiene el uso de la tribuna la diputada Ana Laura Huerta" and Sinaloa's "está solicitando el uso de la voz la
    diputada Erika Martínez ... adelante, diputada" (the name after); "si desean hacer uso de la voz" names no one."""
    if _w(words, i) not in ("voz", "palabra", "tribuna") or _w(words, i - 1) != "la":
        return None
    if _w(words, i) == "tribuna" and _w(words, i - 2) != "de":    # "tiene el uso de la tribuna el diputado ..."
        return None
    return (0, _to_change(words, i, 10)) if _w(words, i + 1) in ("a", "al", "la", "el", "del") else None


def mark_au_senator(words, i):
    """The Australian Senate's chair: ">> Senator Hume. >>" (the chair's whole line: the senator named, then the
    captions' change of speaker); ">> Minister. >>" or ">> Senator Wong. >>" alike, so every call ends a turn."""
    if words[i - 1][1] != ">>" if i else True:
        return None
    if _w(words, i) not in ("senator", "minister") or not any(words[k][1] == ">>" for k in range(i + 1, min(i + 5, len(words)))):
        return None
    return (0, 3)


INVITED = re.compile(r"\b(would you like|give you a (chance|moment)|go ahead|any (questions|comments)|questions\?|the floor|"
                     r"introduce yourself|you're up|your turn|please proceed)", re.I)


INVITED_COMMITTEES = {"us-hi-sen"}      # committee videos read by `mark_invited`, each turn to the next ">>"


def mark_invited(words, i):
    """Hawaii's Senate committees (20 December 2026): no "recognize"; the chair invites a senator and the captions mark
    the change of speaker: "So Senator Bass, would you like to uh introduce yourself ...? >> Aloha." The title and
    name before the invitation, all since the last change of speaker, within 60 words of the ">>"."""
    if words[i][1] != ">>":
        return None
    lo = max(0, i - 60)
    for k in range(i - 1, lo - 1, -1):
        if words[k][1] == ">>":
            lo = k + 1
            break
    said = " ".join(w for _t, w in words[lo:i])
    if not INVITED.search(said):
        return None
    for k in range(lo, i - 1):
        if _w(words, k) in ("senator", "representative") and words[k + 1][1][:1].isupper():
            return (i - k, 0)
    return None


def mark_change(words, i):
    """The European Parliament's chair: the member named just before the captions' change of speaker ("I give
    the floor to Mr Mincev. >>", "Thank you. Susanna Ceccardi. >>"), the speech after it."""
    return (6, 0) if words[i][1] == ">>" else None


MARKERS = {"hr": mark_izvolite, "eu": mark_change, "gb-lon": mark_assembly_member, "gb-nir": mark_called, "de": mark_wort, "de-br": mark_wort, "pl-senat": mark_prosze,
           "br-senado": mark_palavra, "sk": mark_paci, "pt": mark_favor,
           "de-by": mark_wort, "de-be": mark_wort, "de-bb": mark_wort, "de-mv": mark_wort, "de-rp": mark_wort, "de-sl": mark_wort, "de-th": mark_wort, "be-dg": mark_wort, "be-vl": mark_woord, "be-wal": mark_parole, "it-cm": mark_parola, "it-cl": mark_parola, "it-ve": mark_parola, "it-lz": mark_parola, "it-ml": mark_parola, "it-um": mark_parola, "it-bs": mark_parola, "br-ms": mark_palavra, "br-es": mark_palavra, "br-mt": mark_palavra, "mx-hid": mark_voz, "mx-cmx": mark_voz, "mx-jal": mark_voz, "mx-que": mark_voz, "mx-oax": mark_voz, "mx-gua": mark_voz, "mx-mic": mark_voz, "mx-ver": mark_voz, "mx-chh": mark_voz,
           "it-ab": mark_prego, "it-mh": mark_prego, "br-ce": mark_tribuna, "br-pa": mark_tribuna,
           "de-he": mark_wort, "mx-sin": mark_voz, "mx-tam": mark_voz, "br": mark_palavra, "fr-senat": mark_parole,
           "nl": mark_woord, "au-sen": mark_au_senator,
           "be-fwb": mark_parole, "it-tc": mark_parola, "br-to": mark_palavra, "mx-nle": mark_voz,
           "br-ba": mark_palavra, "br-rs": mark_palavra, "br-df": mark_palavra, "br-pr": mark_palavra, "br-mg": mark_palavra, "br-am": mark_palavra, "br-sp": mark_palavra, "br-pi": mark_palavra, "br-go": mark_palavra, "br-pb": mark_palavra, "br-ro": mark_palavra, "br-pe": mark_palavra, "mx-yuc": mark_voz, "mx-gro": mark_voz, "mx-bc": mark_voz,
           "br-ma": mark_palavra, "br-al": mark_palavra, "br-ac": mark_palavra, "br-ap": mark_palavra, "br-rn": mark_palavra, "br-sc": mark_palavra, "br-se": mark_palavra, "mx-agu": mark_voz, "mx-bcs": mark_voz, "mx-cam": mark_voz, "mx-chp": mark_voz, "mx-coa": mark_voz, "mx-col": mark_voz, "mx-mex": mark_voz, "mx-pue": mark_voz, "mx-roo": mark_voz, "mx-slp": mark_voz, "mx-son": mark_voz, "mx-tla": mark_voz, "br-rr": mark_palavra, "mx-dur": mark_voz, "mx-mor": mark_voz, "mx-nay": mark_voz, "mx-tab": mark_voz, "mx-zac": mark_voz,
           "be-bru": mark_parole_woord}
ONE_VOICE = {"gb-lon"}             # the Mayor answers a member without the Chair's handover
CALLED = set(MARKERS)              # their chairs name the member around a handover word of their own


US_TITLES = {"senator", "representative", "rep", "delegate", "assemblyman", "assemblywoman", "assemblymember",
             "gentleman", "gentlewoman", "gentlelady", "lady", "leader", "member", "mr", "ms", "mrs"}


def _only_thanked(words, k, i):
    """Whether the member named at word k is thanked, not called, by the recognition at word i. "Thank you, Senator
    Storm. Senator Kauth, you're recognized", "Thank you, Senator Storm. The chair recognizes Senator Kauth" (Nebraska,
    11 December 2026): Storm has finished. Named last before "you're recognized" they may be the one called, after a
    "Thank you." the captions run on from."""
    for b in range(1, min(5, k)):               # "thank you [Senator [first name]] Storm"
        if _w(words, k - b) == "you" and _w(words, k - b - 1) in ("thank", "thanks"):
            break
        if words[k - b][1][-1:] in ".?!" and _w(words, k - b) not in US_TITLES:
            return False
    else:
        return False
    if any(_w(words, j) in US_TITLES for j in range(k - b + 2, k)) or words[k - b][1][-1:] in ".?!":
        return False                            # "thank you, Senator Storm. Senator Kauth": another's name between
    if k > i:
        return True
    forward = _w(words, i - 1) in ("chair", "will", "now") or _w(words, i) in ("recognizes", "recognises")
    return forward or any(_w(words, j) in US_TITLES for j in range(k + 1, i))


def turns_en(words, name, back=8, ahead=10, called=False, marker=None, one_voice=False):
    """The member's turns [(from, to)] from each handover that names them to the next handover. An American
    chamber by default ("the chair recognizes Senator Smith", "Representative Smith, you are recognized"):
    the surname must be heard within a few words of the handover word; the turn starts after the later of
    the two. `marker(words, i)` -> (words back, words ahead) to look for the name, or None when word i is no
    handover; `called` is the Northern Ireland Speaker's ("I call Cara Hunter"); `one_voice` ends the turn at
    the captions' next change of speaker, where others answer without a handover (Mayor's Question Time)."""
    thanks = marker is None and not called or marker is mark_recognised_or_bare
    marker = marker or (mark_called if called else (lambda ws, k: (back, ahead) if mark_recognised(ws, k) else None))
    looks = {}
    for i in range(len(words)):
        got = marker(words, i)
        if got:
            looks[i] = got
    marks = sorted(looks)
    names = [w for w in ev.fold(name).replace("-", " ").split() if len(w) > 1]
    surname = set(names[-1:] or names)
    # Latin American chairs give the floor by the member's whole parliamentary name ("Deputada Soraia Santos
    # com a palavra"): there the first name must be heard too, since a common surname alone is anyone's
    # (7 December 2026: "Santos" matched another deputy's handover, and the clip was the President's)
    first = (set(names[:1]) if marker in FULL_NAME_MARKERS and len(names) > 1 else set())
    found = set()
    for n, i in enumerate(marks):
        b, a = looks[i]
        lo = max(marks[n - 1] + 1 if n else 0, i - b)
        hi = min(marks[n + 1] if n + 1 < len(marks) else len(words), i + 1 + a)
        hits = [k for k in range(lo, hi) if surname & set(_w(words, k).replace("-", " ").split())
                and not (thanks and _only_thanked(words, k, i))]
        if not hits:
            continue
        if first and not any(_near(f, _w(words, k)) for k in range(lo, hi) for f in first):
            continue
        last = max(i, max(hits))
        # the chair may give the floor twice ("concedo a palavra à deputada Soraia Santos. Antes da deputada
        # Soraia Santos proferir seu parecer, solicito ... Deputada Soraia com a palavra.", the Câmara, 3
        # December 2026): a handover that follows and names them again, by either name, is where they start
        while n + 1 < len(marks) and _names_again(words, marks[n + 1], looks[marks[n + 1]], names):
            n += 1
            last = marks[n]
        start = words[min(last + 1, len(words) - 1)][0] + 0.5
        end = words[marks[n + 1]][0] if n + 1 < len(marks) else start + OPEN_END
        end = min(end, start + LONGEST_TURN)
        if one_voice:            # to the captions' next change of speaker (the Mayor answering, unannounced)
            end = next((t for t, w in words if w == ">>" and start + 8 <= t < end), end)
        if end - start > 5:
            found.add((start, end))
    return sorted(found)


FULL_NAME_MARKERS = (mark_palavra, mark_voz)


def _names_again(words, i, look, names):
    """The handover at word i names the member again, by first or last name."""
    b, a = look
    near = [_w(words, k) for k in range(max(0, i - b), min(len(words), i + 1 + a))]
    return any(_near(n, h) for n in {names[0], names[-1]} if len(n) > 2 for h in near)


def _near(a, b):
    """A first name as the captions spell it ("Isalc" for Izalci, "Soraya" for Soraia). The first letter must
    agree (22 December 2026: "iniciais" and "início" were near enough to Vinícius that "Passo a palavra para os
    meus colegas ... registros iniciais" was taken for his name again, and his turn moved there)."""
    return a == b or (min(len(a), len(b)) >= 4 and a[:1] == b[:1]
                      and difflib.SequenceMatcher(None, a, b).ratio() >= 0.7)


RIDING_SKIP = {"and", "the", "of", "st", "ste", "de", "la", "le", "du", "des"}
HANDOVER_TITLES = {"minister", "premier", "attorney", "solicitor", "associate", "leader"}


def riding_words(riding):
    plain = re.sub("[-\u2010-\u2015]", " ", riding or "")
    return [w for w in ev.fold(plain).split() if len(w) > 2 and w not in RIDING_SKIP]


def _like(a, b):
    """How near two words are: 1 the same, down to 0.8 for a mishearing ("waterl", "waterloo"), else 0."""
    if a == b:
        return 1.0
    r = difflib.SequenceMatcher(None, a, b).ratio() if min(len(a), len(b)) >= 4 else 0.0
    return r if r >= 0.8 else 0.0


def riding_score(heard, riding):
    """How well the words heard name the riding -> (the riding's words heard, each by how near, less half a
    word for each not heard; that as a share of its words). The captions mishear ridings ("Lakes Shore" for
    Lakeshore, "Waterl" for Waterloo, "Hester" for Ancaster), so near spellings and two words run together
    count, for less than the word itself, and a riding of three words mostly heard beats one heard nearly."""
    want = riding_words(riding)
    near = heard + [heard[k] + heard[k + 1] for k in range(len(heard) - 1)]
    got = [max([_like(w, h) for h in near] or [0.0]) for w in want]
    return (sum(got) - 0.5 * sum(1 for g in got if not g), sum(got) / len(want)) if want else (-1.0, 0.0)


CALLS = ("call", "recognize", "recognise")      # "I call the member for Redlands", "I recognize the member for ..."


def turns_riding(words, riding, ridings=(), called_only=False, change_only=False, member_from=False, asked_only=False):
    """A member's turns where the Speaker calls them by riding ("I recognize the member for Hamilton Mountain.
    >>") to the next handover: the next call, or a minister's ("Minister of Education. >>"). The riding heard
    must be theirs more than any other on the roster ("Hamilton Mountain", not "Hamilton Centre").
    `called_only` (Queensland): only the Speaker's "I call the member for Redlands" gives the floor, since
    members name each other's seats in debate ("the member for Springwood had very different priorities"),
    and every other "I call" (the Premier, a minister, the Clerk) ends a turn."""
    marks = []
    for i in range(1, len(words)):
        if _w(words, i) in (("for", "from") if called_only or member_from else ("for",)) and _w(words, i - 1) == "member":
            if change_only and not any(words[k][1] == ">>" for k in range(i + 1, min(i + 9, len(words)))):
                continue    # "the amendment moved by the member for Kooyong", said in debate
            if not called_only or any(_w(words, k) in CALLS for k in range(max(0, i - 10), i - 1)):
                marks.append((i, True))
        elif (called_only or asked_only) and _w(words, i) in CALLS and _w(words, i - 1) == "i" and not any(
                _w(words, k) == "member" for k in range(i + 1, i + 4)):
            marks.append((i, False))
        elif words[i][1] == ">>" and any(_w(words, k) in HANDOVER_TITLES for k in range(i + 1, i + 4)):
            marks.append((i, False))
    found = set()
    for n, (i, call) in enumerate(marks):
        if not call:
            continue
        stop = marks[n + 1][0] if n + 1 < len(marks) else len(words)
        after = next((k for k in range(i + 1, min(i + 10, stop)) if words[k][1] == ">>"), None)
        said = [_w(words, k) for k in range(i + 1, min(after if after is not None else i + 8, stop))]
        heard = [t for h in said for t in h.split()]     # "Morell-Donagh." folds to "morell donagh": two words
        if asked_only and (any(_w(words, k) in ("thank", "thanks", "order") for k in range(max(0, i - 4), i - 1))
                           or "order" in [_w(words, k) for k in range(i + 1, min(i + 5, len(words)))] or not any(
                "question" in _w(words, k).split() for k in range(max(0, i - 4), after if after is not None else i + 8))):
            continue    # the Northern Territory: "What's your point of order, member for Nightcliff?" ends a turn
        mine = riding_score(heard, riding)
        if mine[1] < 0.5 or any(riding_score(heard, r)[0] >= mine[0] for r in ridings if r != riding):
            continue
        if after is not None:
            first = after + 1
        else:       # words heard, not captions (no ">>"): the speech starts after the riding's last word heard
            want = riding_words(riding)
            hits = [k for k, h in enumerate(said) if any(_like(t, w) or _like(t, w[:len(t)]) for t in h.split() for w in want)]
            first = i + 1 + (max(hits) + 1 if hits else len(heard))
        start = words[min(first, len(words) - 1)][0] + 0.5
        end = words[stop][0] if stop < len(words) else start + OPEN_END
        end = min(end, start + LONGEST_TURN)
        if after is None:   # words heard: the member's own closing "Thank you, Madam Speaker." ends it
            end = closing(words, start, end)
            if asked_only:  # Victoria: the answer follows the question with no call heard; a question is short
                end = min(end, start + ASKED_LONGEST)
        if end - start > 5:
            found.add((start, end))
    return sorted(found)


# 22 December 2026: Ontario's, Alberta's and Manitoba's Speakers give a minister the floor by portfolio (">> Minister of
# Health. >> Thank you, Speaker."); a minister asked for is found by their cabinet's titles too (src/prov_ministers.py)
MINISTER_CALLED = {"ca-on", "ca-ab", "ca-mb", "ca-pe", "ca-yt", "ca-ns", "ca-nl", "au-nt", "ca-qc", "ca-nt"}
RECOGNISES = {"recognize", "recognizes", "recognise", "recognises"}    # "I recognize the honourable Minister of ..."
TITLE_OPEN = HANDOVER_TITLES | {"deputy", "president", "chair", "government"}


def _portfolio_call(words, i):
    """At ">>" (or at "The honourable" opening a sentence, as Manitoba's Speaker often calls without a ">>"): the
    call the Speaker makes by title, to its last word -> (phrase, index of its last word) or None."""
    if words[i][1] != ">>" and _w(words, i) not in RECOGNISES:     # Nova Scotia's "I recognize", NL's "The Chair
        if not (_w(words, i) == "the" and _w(words, i + 1) in ("honourable", "honorable") and i > 0     # recognizes"
                and words[i - 1][1][-1:] in ".?!"):
            return None
        i -= 1
    k, said = i + 1, []
    while k < len(words) and len(said) < 16:
        w = words[k][1]
        if w.startswith("[") or w.endswith("]") or w == ">>":     # "[applause]" said over the call
            if w == ">>":
                return None
            k += 1
            continue
        said.append(w)
        if w[-1:] in ".?!":
            break
        k += 1
    if not said or said[-1][-1:] not in ".?!":
        return None
    folded = [ev.fold(w).strip(".,;:!?") for w in said]
    while folded and folded[0] in ("the", "honourable", "honorable"):     # "The honourable Minister of Justice."
        folded, said = folded[1:], said[1:]
    if not folded or folded[0] not in TITLE_OPEN:
        return None
    return " ".join(said).rstrip(".?!"), k


# the Speaker's next word after an answer, within four words of the ">>" ("Hear, hear. Back to the Minister of",
# "I recognize the member for Essex"), and a new voice opening on the chair ("Speaker, sadly there is ...")
SPEAKER_NEXT = {"supplementary", "back", "recognize", "recognized", "recognise", "recognised"}
NEXT_VOICE = {"speaker", "thank", "question", "order", "member", "next", "mr", "madam"}


def turns_portfolio(words, cab, who):
    """The minister `who`'s turns where the Speaker calls them by a title of theirs, to the next call by title or
    riding or the Speaker's next word (">> Supplementary question.", ">> Back to the Leader of the Opposition.")."""
    from src import prov_ministers as pm
    out = []
    for i in range(len(words)):
        call = _portfolio_call(words, i)
        if not call or pm.called(cab, call[0]) != who:
            continue
        last = call[1]
        nxt = next((k for k in range(last + 1, min(last + 6, len(words))) if words[k][1] == ">>"), None)
        first = (nxt if nxt is not None else last) + 1
        if first >= len(words):
            continue
        stop = len(words)
        for k in range(first + 1, len(words)):
            if words[k][1] == ">>" and (_portfolio_call(words, k) or _w(words, k + 1) in NEXT_VOICE or any(
                    _w(words, j) in SPEAKER_NEXT for j in range(k + 1, k + 5))) \
                    or _w(words, k) == "for" and _w(words, k - 1) == "member" and words[k - 2][1] == ">>":
                stop = k
                break
        start = words[first][0]
        end = words[stop][0] if stop < len(words) else start + OPEN_END
        end = min(end, start + LONGEST_TURN)
        if end - start > 5:
            out.append((start, end))
    return out


MEMBER_FROM = {"ca-pe"}               # PEI's Speaker: "Next, the member from Morell-Donagh."
CHAIR_FR = ("monsieur le president", "madame la presidente", "merci monsieur le president",
            "merci madame la presidente", "merci beaucoup monsieur le president", "m le president")


def _sentences(words):
    """[(first, last)] word indexes of each sentence the words heard make."""
    out, first = [], 0
    for k, (_t, w) in enumerate(words):
        if w[-1:] in ".?!":
            out.append((first, k))
            first = k + 1
    if first < len(words):
        out.append((first, len(words) - 1))
    return out


def turns_qc(words, riding, ridings=()):
    """A member's turns in Quebec's question period (9 December 2026). The President calls each member by riding
    in a short sentence and the member opens by addressing the chair ("En question principale, le député de
    Gouin. Monsieur le Président, ..."); a minister is called the same way ("Mme la ministre de l'Emploi.
    Merci, Monsieur le Président."), and each call ends the turn before it. A member thanked in passing ("Je
    remercie le député de Verchères pour cette question") is never called: no address to the chair follows."""
    sents = _sentences(words)
    text = lambda a, b: " ".join(ev.fold(words[k][1]) for k in range(a, b + 1))
    calls = []
    for n in range(len(sents) - 1):
        a, b = sents[n]
        if b - a > 16 or not text(*sents[n + 1]).startswith(CHAIR_FR):
            continue
        toks = text(a, b).split()
        at = next((k for k, t in enumerate(toks) if t in ("depute", "deputee")), None)
        calls.append((a, sents[n + 1][0], toks[at + 1:] if at is not None else None))
    found = set()
    for n, (_call, first, heard) in enumerate(calls):
        if not heard:
            continue
        mine = riding_score(heard, riding)
        if mine[1] < 0.5 or any(riding_score(heard, r)[0] >= mine[0] for r in ridings if r != riding):
            continue
        start = words[first][0]
        end = words[calls[n + 1][0]][0] if n + 1 < len(calls) else start + OPEN_END   # at the next call's words
        end = min(end, start + LONGEST_TURN)
        if end - start > 5:
            found.add((start, end))
    return sorted(found)


def turns_qc_minister(words, cab, who):
    """A minister's turns in Quebec's question period (22 December 2026): the President's short call by title
    ("Réponse, monsieur le ministre des Finances. Monsieur le Président, ..."), and the bare "Monsieur le ministre."
    that gives the same minister the floor again after a supplementary, each to the next call (as turns_qc)."""
    from src import prov_ministers as pm
    sents = _sentences(words)
    text = lambda a, b: " ".join(ev.fold(words[k][1]) for k in range(a, b + 1))
    calls = []
    for n in range(len(sents) - 1):
        a, b = sents[n]
        toks = [t.strip(".,;:!?") for t in text(a, b).split()]
        nxt = text(*sents[n + 1]).replace("monsieur monsieur", "monsieur")
        # the next sentence addresses the chair (the captions often drop "Monsieur le": "Président, notre cadre"),
        # or the President's "En réponse, monsieur le ministre." needs none
        if b - a <= 8 and re.match(r"(en )?(question )?(premiere |deuxieme |troisieme )?(question )?"
                                   r"(complementaire|principale)\b", " ".join(toks)):
            calls.append((a, b + 1, None))          # "En deuxième complémentaire.": the member's, unnamed
            continue
        if b - a > 24 or not (nxt.startswith(CHAIR_FR + ("president", "presidente", "merci"))
                              or toks[:1] == ["reponse"] or toks[:2] == ["en", "reponse"]):
            continue
        at = next((k for k, t in enumerate(toks) if t in ("ministre", "premier", "premiere", "vice", "president",
                                                           "presidente", "leader")
                   and k > 0 and toks[k - 1] in ("le", "la")), None)
        calls.append((a, sents[n + 1][0], " ".join(toks[at:]) if at is not None else None))
    found, last = set(), None
    for n, (_call, first, phrase) in enumerate(calls):
        if phrase is None:          # a member called; the bare "Monsieur le ministre." after their supplementary
            continue                # is the last minister's
        whom = last if phrase in ("ministre", "premier ministre", "premiere ministre") and last and (
            phrase == "ministre" or pm.called(cab, phrase) is None) else pm.called(cab, phrase)
        last = whom or last
        if whom != who:
            continue
        start = words[first][0]
        end = words[calls[n + 1][0]][0] if n + 1 < len(calls) else start + OPEN_END
        end = min(end, start + LONGEST_TURN)
        if end - start > 5:
            found.add((start, end))
    return sorted(found)


CHAIR_EN = ("thank you", "thanks", "honourable", "honorable", "mr speaker", "mr. speaker", "madam speaker", "mister speaker",
            "speaker", "madam chair", "mr chair", "chair", "merci", "monsieur", "madame")


def turns_heard_minister(words, cab, who):
    """A minister's turns in a sitting heard on the Mini (no change-of-speaker marks; 22 December 2026): New
    Brunswick's "I recognize the Minister of Natural Resources." or a call by title alone followed by the
    minister's address to the chair ("Minister of Labour. Thank you, Honourable Speaker."), and a bare "Minister."
    for the last minister called. Each turn runs to the next call of any member, by title or by riding."""
    from src import prov_ministers as pm
    sents = _sentences(words)
    toks_of = lambda a, b: [t.strip(".,;:!?") for t in " ".join(ev.fold(words[k][1]) for k in range(a, b + 1)).split()]
    calls = []
    for n in range(len(sents) - 1):
        a, b = sents[n]
        toks = toks_of(a, b)
        said = " ".join(toks)
        recognised = re.search(r"\brecogni[sz](?:e|ing)(?: \w+){0,5}? (?:members?|number|minister|premier|leader"
                               r"|government|opposition|deputy)\b", said)
        if b - a > 12:       # "I recognize the, I recognize the, pardon, the Minister Responsable for ...": a call
            if recognised:                                          # all the same, if not one read
                calls.append((a, sents[n + 1][0], None))
            continue
        named = False
        if toks[:2] in (["i", "recognize"], ["i", "recognise"]):
            toks, named = toks[2:], True
        elif toks[:1] in (["recognizing"], ["recognising"], ["recognize"], ["recognise"]):
            toks, named = toks[1:], True
        while toks and toks[0] in ("the", "our", "a", "honourable", "honorable", "hon", "mr", "madam", "mister"):
            toks = toks[1:]
        if not toks:
            continue
        nxt = " ".join(toks_of(*sents[n + 1])[:3])
        if not named and not nxt.startswith(CHAIR_EN):
            continue
        if toks[0] in TITLE_OPEN | {"minister", "premier", "attorney"} and toks[:3] != ["government", "house", "leader"]:
            calls.append((a, sents[n + 1][0], " ".join(toks)))
        elif named or toks[0] in ("member", "members", "leader") or toks[:3] == ["government", "house", "leader"]:
            calls.append((a, sents[n + 1][0], None))      # Saskatchewan's "I recognize members from Regina Rosemont."
    found, last = set(), None
    for n, (_call, first, phrase) in enumerate(calls):
        if phrase is None:
            continue
        whom = last if phrase == "minister" else pm.called(cab, phrase)
        last = whom or last
        if not whom or whom != who:
            continue
        start = words[first][0]
        end = words[calls[n + 1][0]][0] if n + 1 < len(calls) else start + OPEN_END
        end = min(end, start + LONGEST_TURN)
        if end - start > 5:
            found.add((start, end))
    return sorted(found)


NT_FILLER = ("uh", "um", "er", "the", "honourable", "honorable", "mr", "mister", "madam")
NT_PLAIN = {"minister", "ministers", "of", "for", "the", "and", "responsible", "response", "respons", "nwt", "mr",
            "honourable", "honorable", "in", "wt", "deputy", "state"}


def _nt_whom(cab, phrase):
    """The minister a Northwest Territories call names: by title as pm.called reads it, else by the words of a
    title heard garbled or out of date ("Minister response for housing NWT"; "Minister Respons Strategic
    Infrastructure, Energy and Supply Chain", a portfolio renamed since the cabinet list was written)."""
    from src import prov_ministers as pm
    who = pm.called(cab, phrase)
    if who:
        return who
    said = set(phrase.split())
    if said <= {"premier", "mr"}:
        hits = [n for n, ts in cab.items() if any(ev.fold(t) == "premier" for t in ts)]
        return hits[0] if len(hits) == 1 else None
    said -= NT_PLAIN
    if not said:
        return None
    score = {n: len(said & {w for t in ts for w in re.findall(r"[a-z]+", ev.fold(t))} - NT_PLAIN)
             for n, ts in cab.items()}
    best = max(score.values() or [0])
    hits = [n for n, v in score.items() if v == best]
    return hits[0] if best and len(hits) == 1 else None


def turns_nt_minister(words, cab, who):
    """A minister's turns in a Northwest Territories sitting, from YouTube's captions (22 December 2026). The
    Speaker calls a minister by portfolio, often with no change-of-speaker mark and after thanking the member
    ("Thank you, member from Tu Nedhé-Wiilideh. Minister responsible for Housing NWT."; "Member from Deh Cho,
    Mr. Premier."), and the minister opens on the chair ("Thank you, Mr. Speaker."). A title followed by a
    member's call or the next item ("Minister of Health and Social Services. Oral questions.") is the Speaker
    thanking the minister, so not a call. Each turn runs to the Speaker's next short call or item."""
    sents = []
    for a, b in _sentences(words):           # "Thank you, Mr." | "Speaker.": the captions end a sentence at "Mr."
        if sents and ev.fold(words[sents[-1][1]][1]).rstrip(".") in ("mr", "mrs", "ms", "dr", "madam"):
            sents[-1] = (sents[-1][0], b)
        else:
            sents.append((a, b))
    toks_of = lambda a, b: [t.strip(".,;:!?") for t in " ".join(ev.fold(words[k][1]) for k in range(a, b + 1))
                            .split() if t != ">>"]
    opens = lambda toks: " ".join(t for t in toks[:4] if t not in ("uh", "um", "er"))
    called_member = lambda toks: any(t == "member" and k + 1 < len(toks) and toks[k + 1] in ("from", "for")
                                     or toks[k:k + 2] in (["oral", "questions"], ["final", "supplementary"],
                                                          ["member", "statements"], ["minister", "statements"])
                                     or t == "members" and len(toks) <= 6 for k, t in enumerate(toks))
    calls, ends = [], []
    for n in range(len(sents)):
        a, b = sents[n]
        toks = toks_of(a, b)
        if not toks or len(toks) > 16:
            continue
        lead = toks[2:] if toks[:2] == ["thank", "you"] else toks
        if called_member(lead) or lead[:1] and lead[0] in ("minister", "premier", "mr") and "speaker" not in lead[:3]:
            ends.append(a)                                   # the Speaker: a call, a thank-you or the next item
        p = max((k for k, t in enumerate(toks) if t in ("minister", "premier")), default=None)
        if p is None or "member" in toks[p:] or n + 1 >= len(sents):
            continue
        while p > 0 and toks[p - 1] in NT_FILLER:
            p -= 1
        if p > 0 and toks[p - 1] not in ("you",) and toks[:p][-2:-1] != ["from"] and "member" not in toks[:p] \
                and toks[:2] != ["thank", "you"]:
            continue                                         # "... to the Minister of Health at the appropriate time"
        if not opens(toks_of(*sents[n + 1])).startswith(CHAIR_EN):
            continue
        phrase = " ".join(t for t in toks[p:] if t not in ("uh", "um", "er"))
        calls.append((sents[n + 1][0], _nt_whom(cab, phrase)))
    found = set()
    for first, whom in calls:
        if whom != who:
            continue
        start = words[first][0]
        stop = next((e for e in ends if e > first), None)
        end = words[stop][0] if stop is not None else start + OPEN_END
        end = min(end, start + LONGEST_TURN)
        if end - start > 5:
            found.add((start, end))
    return sorted(found)


def closing(words, start, end):
    """In a sitting's words as heard (no change-of-speaker marks), the end of the member's last "Thank you,
    Madam Speaker." / "Thank you, Mr. Speaker." between a minute into the turn and `end`, else `end` (New
    Brunswick, 4 December 2026: the Speaker's next call came after the vote's business, not the speech)."""
    k = len(words) - 1
    while k >= 2 and words[k][0] > end:
        k -= 1
    while k >= 2 and words[k][0] > start + 60:
        if (_w(words, k) == "speaker" and _w(words, k - 2) == "you" and _w(words, k - 3) == "thank"
                and _w(words, k - 1) in ("madam", "mr", "mister", "madame")):
            return min(end, words[k][0] + 1.5, words[k + 1][0] if k + 1 < len(words) else end)
        k -= 1
    return end


class CaptionsRefused(OSError):
    """YouTube answered the captions with 429 (too many requests): the sitting is heard on the Mini instead."""


def captions(video, lang, folder, run=None):
    """The video's automatic captions as [(seconds, word)], [] when it has none; raises CaptionsRefused when
    YouTube refuses them (429), which yt-dlp reports only as a warning."""
    got = (run or _proc)(["--skip-download", "--write-auto-subs", "--sub-langs", "%s-orig,%s" % (lang, lang),
                          "--sub-format", "json3", "-o", os.path.join(folder, "%(id)s.%(ext)s"),
                          "https://www.youtube.com/watch?v=%s" % video])
    files = sorted(glob.glob(os.path.join(folder, "%s.*.json3" % video)))
    if not files:
        if re.search(r"\b429\b|Too Many Requests", got.stderr or ""):
            raise CaptionsRefused("YouTube refused the captions (429)")
        if got.returncode != 0:
            raise OSError((got.stderr or "yt-dlp failed").strip().splitlines()[-1][:200])
        return []
    with open(files[0], encoding="utf-8") as fh:
        return words_of(json.load(fh))


# Channels with no sitting whole, only a member's own speech posted alone (9 December 2026): the Parliament of New
# South Wales posts each inaugural and valedictory speech, and the Budget reply, as a video of its own
# ("Valedictory Speech - Mark Hodges, Member for Castle Hill"), undated, within days of the sitting. Its
# webcasts page (parliament.nsw.gov.au/webcasts) answers only a Cloudflare challenge. Western Australia's and
# South Australia's channels post each member's first speech the same way ("Chantelle Thomas MP - First Speech
# on 20 May 2026"); WA's site is behind an Azure firewall and SA's video on demand wants registration. Days
# allowed after the sitting.
OWN_ONLY = {"au-nsw": 14, "au-wa": 30, "au-sa": 30}


def video_facts(video, lang=None):
    """(day, seconds) of one video: its stream's or upload's date, and its length; (None, None) unknown."""
    got = _run(["--skip-download", "--print", "%(release_date)s %(upload_date)s %(duration)s",
                "https://www.youtube.com/watch?v=%s" % video], lang=lang).split()
    when = next((w for w in got[:2] if re.fullmatch(r"\d{8}", w)), None)
    secs = float(got[2]) if len(got) > 2 and re.fullmatch(r"[\d.]+", got[2]) else None
    return (datetime.datetime.strptime(when, "%Y%m%d").date() if when else None), secs


def own_video(listed, name):
    """A video of the member's speech alone, as several Argentine channels post ("Diputada Moreau, Cecilia - UxP
    - Sesión Preparatoria 02-12-2026"): every word of the asked name in its title -> (id, title), else None."""
    need = [w for w in ev.fold(name).split() if len(w) > 2]
    for video, title in listed:
        have = set(ev.fold(title).split())
        if len(need) >= 2 and all(w in have for w in need):
            return video, title
    return None


def _day_of(facts_fn, video, lang):
    """A video's own date, or None when YouTube won't give it (5 December 2026: a stream only scheduled, "Tento
    priamy prenos sa začne o 2 dni", stopped the Slovak search)."""
    try:
        return facts_fn(video, lang)[0]
    except OSError:
        return None


def streamed_on(cc, day, channel, lang, facts_fn=video_facts, list_fn=listing, tabs=("streams",), within=0):
    """The streams of `day` on a channel whose titles carry no date, found by halving its list (newest first) on the
    videos' own dates: a day months back costs about ten lookups. `within`: days after it a video may be put up."""
    last = day + datetime.timedelta(days=within)
    looks = [(i, t) for i, t in list_fn(channel, lang, DEEP, tabs)
             if re.search(SITTING.get(cc, r"sesi[oó]n"), t, re.I)]
    dates = {}

    def at(k):
        """The date of the k-th, or of the nearest older one that has a date."""
        while k < len(looks):
            if k not in dates:
                dates[k] = _day_of(facts_fn, looks[k][0], lang)
            if dates[k]:
                return dates[k]
            k += 1
        return None
    lo, hi = 0, len(looks)
    while lo < hi:                                   # the first that is not after the day
        mid = (lo + hi) // 2
        when = at(mid)
        if when is not None and when > last:
            lo = mid + 1
        else:
            hi = mid
    out = []
    while lo < len(looks) and len(out) < 8:
        when = at(lo)
        if when is None or when < day:
            break
        if dates.get(lo) and day <= dates[lo] <= last:
            out.append(looks[lo])
        lo += 1
    return out


OWN_INDEX = {"be-vl"}      # chambers whose own open data names each sitting's YouTube video


def own_index(cc, day):
    """[(video, title)] of the chamber's sittings from its own index, titled as its channel titles them."""
    if cc == "be-vl":
        from src import vl_video
        return vl_video.listing(day)
    return []


def speeches(cc, day, name, list_fn=listing, captions_fn=captions, facts_fn=video_facts, riding=None, ridings=(),
             hear=None, own=None, roster=(), hearing=None, notes=None, committee=None, cabinet_fn=None):
    """The member's turns on `day` on the chamber's channel -> [{"video", "title", "at", "end"}], longest first.
    `notes` (a dict), filled for the reply when nothing is found: "sittings" searched, "near" (where the name was heard
    all the same, `_note`) and "vocab" (each sitting's words, to tell a speech off the topic asked).
    A video of their speech alone that day is the whole of it; else the sittings' captions are searched (by
    `riding` among `ridings` where the Speaker calls members by riding)."""
    channel, _house, lang = CHANNELS[cc]
    listed = []
    if own is not None or (cc in OWN_INDEX and list_fn is listing):
        try:                     # the chamber's own index names the day's video: the channel isn't listed
            listed = on_day((own or own_index)(cc, day), day, cc)
        except (OSError, ValueError):
            listed = []
    if not listed:
        listed = list_fn(channel, lang) if list_fn is listing else list_fn(channel)
    if cc in OWN_ONLY:            # the member's own video, posted from that day to OWN_ONLY days after
        for video, title in [v for v in listed if own_video([v], name)]:
            when, secs = facts_fn(video, lang)
            if when and 0 <= (when - day).days <= OWN_ONLY[cc]:
                return [{"video": video, "title": title, "at": 0.0, "end": secs or 600.0, "whole_video": True}]
        return []
    if cc in SITTING:
        listed = [(i, t) for i, t in listed if re.search(SITTING[cc], t, re.I)]
    days = on_day(listed, day, cc)
    refusals = []

    def facts_fn(video, lang=None, ask=facts_fn):        # a refusal is told apart from a day with no sitting
        try:
            return ask(video, lang)
        except OSError as e:
            refusals.append(e)
            raise
    if cc == HEARINGS and list_fn is listing:
        days = streamed_on(cc, day, channel, lang, facts_fn, tabs=("streams", "videos"), within=PUT_UP_WITHIN)
    elif not days and (cc in UNDATED or cc in SITTING):
        looks = [(i, t) for i, t in listed if re.search(SITTING.get(cc, r"sesi[oó]n"), t, re.I)][:UNDATED_LOOKS]
        days = [(i, t) for i, t in looks if _day_of(facts_fn, i, lang) == day]
    if not days and cc != HEARINGS and list_fn is listing and lang in ("es", "pt") and (datetime.date.today() - day).days > 7:
        deep = [(i, t) for i, t in listing(channel, lang, DEEP) if re.search(SITTING.get(cc, "."), t, re.I)]
        days = on_day(deep, day, cc)                     # further back than the newest LISTED
        if not days and (cc in UNDATED or cc in SITTING):
            days = streamed_on(cc, day, channel, lang, facts_fn)
    if not days and refusals and re.search(r"not a bot|429|Too Many", str(refusals[-1])):
        raise refusals[-1]
    days = committee_days(cc, days, committee)        # 22 December 2026: only the committee asked for
    if notes is not None:
        notes["sittings"] = [t for _i, t in days]
    alone = own_video(days, name)
    if alone:
        secs = facts_fn(alone[0], lang)[1] or 600.0
        return [{"video": alone[0], "title": alone[1], "at": 0.0, "end": secs, "whole_video": True}]
    out = []
    latam = cc in LATAM_CHANNELS or cc in READ_AS_LATAM
    kept = []                         # read again the Latin American way when a local chair's own finds nobody
    silent = []                       # a Latin American sitting with no captions: heard only if the others lack them
    with tempfile.TemporaryDirectory() as folder:
        unheard = []
        queued = None
        if (cc in HEAR_ALL or cc in HEAR_ON_REQUEST or cc in HEAR_INSTEAD) and hear is not None:
            # the day's streams already heard read first (22 December 2026; Durango's three sittings of 9 December:
            # the first, not yet heard, was queued and the second, heard, never read)
            from src import heard as hd
            days = sorted(days, key=lambda d: hd.words("yt-" + d[0]) is None)
        for video, title in days:
            if cc in HEARD_OVERNIGHT and captions_fn is captions:
                from src import hr_sabor
                heard = hr_sabor.words(video)
                if heard is None:
                    unheard.append(title)
                    continue
            else:
                try:
                    heard = None if cc in HEAR_INSTEAD and hear is not None else captions_fn(video, lang, folder)
                    if cc in LATAM_CHANNELS and not heard and cc not in HEAR_INSTEAD:
                        silent.append((video, title))
                        continue
                except CaptionsRefused:
                    if hear is None:
                        raise
                    heard = None                     # 7 December 2026: refused for a day: heard instead
                    refused = True
                else:
                    refused = False
                if not heard and (cc in HEAR_ON_REQUEST or cc in HEAR_INSTEAD or refused) and hear is not None:
                    if cc in HEAR_ALL:
                        from src import heard as hd
                        if out:                  # found in a stream already heard: the rest aren't queued for it,
                            continue             # so the request isn't answered again when they are
                        try:
                            heard = hear(video, title, seconds=facts_fn(video, lang)[1])
                        except hd.Queued as e:
                            queued = e               # the day's other items are queued too, then the reply
                            continue
                    else:
                        from src import heard as hd
                        try:
                            heard = hear(video, title)   # the words heard on the Mini, or raises heard.Queued
                        except hd.Queued:
                            # a sitting heard already has the member (read the Latin American way): not queued
                            found = out or [k for v, t, h in kept for k in latam_found(v, t, h, name, roster)]
                            if not found:
                                raise
                            out = found
                            break
            _note(notes, video, title, heard, name)
            if latam:
                out += latam_found(video, title, heard, name, roster)
                continue
            if cc == HEARINGS:
                from src import de_hearings
                ask = hearing or {}
                fits = de_hearings.fits(ask.get("about"), title, heard or [])
                if fits:
                    out = [k for k in out if k["fits"]]     # the committee asked for, so no other's
                if fits or not any(k["fits"] for k in out):
                    out += [{"video": video, "title": title, "at": a, "end": b, "heard": said, "fits": fits}
                            for a, b, said in de_hearings.turns(heard or [], name, ask.get("party"), ask.get("others") or ())]
                if fits and out:
                    break
                continue
            if cc in ASSEMBLY_CHANNELS:
                from src import assembly_turns
                out += [{"video": video, "title": title, "at": a, "end": b, "heard": said}
                        for a, b, said in assembly_turns.turns(heard or [], name)]
                continue
            got = (_turns_given(heard or [], name, roster) if cc in GIVEN_CALLED
                   else [(a, b) for a, b, _h in _turns_mla(heard or [], name, roster)] if cc in MLA_CALLED
                   else turns_qc(heard, riding, ridings) if cc == "ca-qc"
                   else turns_riding(heard, riding, ridings, called_only=cc in SEARCH_ALL, change_only=cc in CHANGE_ONLY, asked_only=cc in ASKED_ONLY,
                                     member_from=cc in MEMBER_FROM)
                   if cc in RIDING_CHANNELS
                   else turns_en(heard, name, marker=mark_invited, one_voice=True)
                   if cc in INVITED_COMMITTEES and not re.search(r"floor", title, re.I)
                   else turns_en(heard, name, marker=MARKERS[cc], one_voice=cc in ONE_VOICE) if cc in MARKERS
                   else turns_en(heard, name) if lang == "en"
                   else sorted(set(turns(heard, name, after=True)) | set(turns(heard, name))
                               | set(turns_group(heard, name) if cc in GROUP_CALLED else ())) if cc in BOTH_WAYS
                   else turns(heard, name, after=name_after(cc), galician=cc == "es-ga"))
            if cc in MINISTER_CALLED and heard and (cabinet_fn or list_fn is listing):
                from src import prov_ministers as pm     # (the real channel's listing: tests that mock it fetch no cabinet)
                cab = (cabinet_fn or pm.cabinet)(cc) if cabinet_fn or pm.holds(cc, day) else {}
                who = pm.whose(cab, name)
                if who:
                    got = sorted(set(got) | set(turns_qc_minister(heard, cab, who) if cc == "ca-qc"
                                                else turns_nt_minister(heard, cab, who) if cc == "ca-nt"
                                                else turns_portfolio(heard, cab, who)))
            if str(cc).startswith(("ar-", "br-", "mx-")):
                kept.append((video, title, heard))
            for a, b in got:
                out.append({"video": video, "title": title, "at": a, "end": b})
            if out and (cc in CALLED or cc in RIDING_CHANNELS) and cc not in SEARCH_ALL:
                break        # the plenary heard first holds the turn; its committees and excerpts aren't asked
    for video, title, heard in kept if not out else []:
        out += latam_found(video, title, heard, name, roster)
    if silent and not out and hear is not None:
        # a sitting already heard is read before another is queued (Durango, 9 December 2026: three sittings that
        # day, the second heard; the first, not yet heard, was queued and the second never read)
        from src import heard as hd
        silent.sort(key=lambda vt: hd.words("yt-" + vt[0]) is None)
    for video, title in silent if not out and hear is not None else []:
        heard = hear(video, title, seconds=facts_fn(video, lang)[1])
        _note(notes, video, title, heard, name)
        out += latam_found(video, title, heard, name, roster)
        if out:
            break
    if not out and queued is not None:
        raise queued
    if not out and cc in HEARD_OVERNIGHT and days and len(unheard) == len(days):
        raise ValueError("The %s's sitting of %s hasn't been heard yet: each sitting is transcribed overnight, "
                         "so ask again tomorrow, or send the video file." % (_house, day.strftime("%-d %B")))
    # a turn the next handover ends before one only guessed at (the sitting's last: often the closing)
    return sorted(out, key=lambda k: (abs(k["end"] - k["at"] - OPEN_END) < 0.01, -(k["end"] - k["at"])))


def latam_found(video, title, words, name, roster):
    """The member's turns in a Latin American sitting's words (src/latam_turns.py), as `speeches` gives them."""
    from src import latam_turns as lt
    got, alike = lt.turns(words, name, roster)
    return [{"video": video, "title": title, "at": a, "end": b, "heard": heard, "alike": alike,
             "said": " ".join(str(w[1]) for w in words or () if a <= w[0] <= b)} for a, b, heard in got]


def _note(notes, video, title, heard, name):
    """What a search read, for the reply when it finds no turn (17 December 2026): where the name was heard anyway."""
    if notes is None or not heard:
        return
    from src import latam_turns as lt
    try:
        near = lt.heard_at(heard, name)
    except (TypeError, ValueError, IndexError):          # words of another shape: nothing to add
        return
    notes.setdefault("near", []).extend(dict(h, video=video, title=title) for h in near)
    notes.setdefault("vocab", {})[video] = ev.fold(" ".join(str(w[1]) for w in heard))


def channel_of(video):
    return _run(["--print", "%(channel_id)s", "--skip-download", "https://www.youtube.com/watch?v=%s" % video]).strip()


def linked(text):
    """A YouTube link with times -> (video, from_s, to_s), or None when the message has no YouTube link."""
    m = re.search(r"https?://(?:www\.|m\.)?(?:youtube\.com/(?:watch\?v=|live/)|youtu\.be/)([\w-]{11})[^\s|>]*",
                  text or "")
    if not m:
        return None
    rest = (text[:m.start()] + " " + text[m.end():]).replace("|", " ")
    times = [ev.offset(t) for t in re.findall(r"(?<![\d:])(\d{1,2}:\d\d(?::\d\d)?)(?![\d:])", rest)]
    start = re.search(r"[?&]t=(\d+)s?", m.group(0))
    if len(times) >= 2:
        lo, hi = times[0], times[1]
    elif len(times) == 1 and start:
        lo, hi = float(start.group(1)), times[0]
    else:
        raise ValueError("Which stretch? Give the times into the video (\"clip <link> from 1:15:30 to 1:18:00\").")
    if not 0 < hi - lo <= 1800:
        raise ValueError("The end has to come after the start, and within half an hour of it.")
    return m.group(1), lo, hi


CUT_TRIES = 2                       # 5 December 2026: googlevideo refused one read of a Slovak stream (ffmpeg exit 8)
CUT_BACKOFF = 5.0                   # seconds before the second try, which asks YouTube for fresh addresses


def fetch_stretch(video, lo, hi, out_path, ffmpeg, height=720, run=None, cut=None, sleep=time.sleep):
    """[lo, hi] seconds of the video: its picture and sound renditions cut on their shared clock and
    re-encoded (src/avsync.cut_renditions; seeking each rendition apart can put the sound off the picture).
    A cut that fails (the video host refusing a read, or nothing read) is tried once more with fresh
    addresses after a short wait."""
    from src import avsync
    run, cut = run or _run, cut or avsync.cut_renditions
    for n in range(CUT_TRIES):
        urls = run(["-g", "-f", "bv*[height<=%d][vcodec^=avc1]+ba[ext=m4a]/bv*[height<=%d]+ba/b" % (height, height),
                    "https://www.youtube.com/watch?v=%s" % video]).split()
        try:
            cut(ffmpeg, urls[0], urls[1] if len(urls) > 1 else None, lo, hi, out_path)
            return
        except (subprocess.CalledProcessError, ValueError):
            if n + 1 == CUT_TRIES:
                raise
            sleep(CUT_BACKOFF * (n + 1))


def linked_quietly(text):
    """True when the message carries a YouTube link (times or not)."""
    return bool(re.search(r"https?://(?:www\.|m\.)?(?:youtube\.com/(?:watch\?v=|live/)|youtu\.be/)", text or ""))


# Committees on the same channels (20 December 2026): a request that names a committee is read from that day's
# committee streams instead of the plenary ("COMISIÓN DE PRESUPUESTO 10-12-26" on the Senado's, "COMISIÓN: CONJUNTA -
# 2-12-26 - Reforma Electoral Integral" on the Diputados', "Comisiones Económicas Conjuntas: ... - 04/12/2026" on the
# Colombian Chamber's), by the chair's "tiene la palabra" in the captions as a plenary is; heard on the Mini when
# there are none. Chile's channels carried no committee in their latest 25 streams.
COMMITTEE_OF = {"ar-sen": "ar-sen-com", "ar-dip": "ar-dip-com", "co": "co-com", "co-sen": "co-sen-com",
                "cl-sen": "cl-sen-com",     # the Chilean Senate's: "Comisión de Hacienda - 14 de diciembre de 2026"
                "br": "br-com", "br-senado": "br-senado-com",  # "Comissão de Educação ... – 16/12/26" (21 December 2026)
                "es-senado": "es-senado-com",   # "Comisión de Justicia - 30/09/2026 - al finalizar sesión plenaria"
                # 22 December 2026, on the plenary's own channel: "COMISIÓN DE INDUSTRIA Y COMERCIO- 15/12/2026" (Paraguay's
                # Senate), "Comisión Permanente Ordinaria de Asuntos Económicos, 16 diciembre 2026" (Costa Rica), "COMISION
                # DE PRESUPUESTO" (Panama), "#EnVivo: Comisión de Derechos Humanos" (Guatemala, El Salvador), Peru's
                "py-sen": "py-sen-com", "cr": "cr-com", "pa": "pa-com", "gt": "gt-com", "sv": "sv-com", "pe": "pe-com",
                # regional (22 December 2026): "17/12/2026 16:00 - Comissão de Cultura" (Minas Gerais), "COMISSÃO DE
                # ASSUNTOS MUNICIPAIS - 22/12/2026" (Rio Grande do Sul), "Comisión de Movilidad y Seguridad Vial 14/12/26"
                "br-sp": "br-sp-com", "br-mg": "br-mg-com", "br-rs": "br-rs-com", "br-go": "br-go-com",
                "mx-cmx": "mx-cmx-com", "mx-jal": "mx-jal-com", "mx-gua": "mx-gua-com",
                # and (22 December 2026, later) "COMISSÃO DE JUSTIÇA | 15/12/2026" (Pernambuco), "Reunión Comisión
                # Programación, Presupuesto y Hacienda Pública" (Chihuahua), "Diputados - Comisión Especial ..." (Buenos Aires City)
                "br-sc": "br-sc-com", "br-pe": "br-pe-com", "br-es": "br-es-com", "br-mt": "br-mt-com",
                "mx-mex": "mx-mex-com", "mx-chh": "mx-chh-com", "mx-yuc": "mx-yuc-com", "mx-son": "mx-son-com",
                "ar-c": "ar-c-com",
                # and (22 December 2026, morning) "Reunião da Comissão de Constituição, Justiça e Redação - 16/12/2026"
                # (Mato Grosso do Sul, weekly), "Reunião Ordinária - CCJ - Comissão de Constituição e Justiça" (Federal District)
                "br-ms": "br-ms-com", "br-df": "br-df-com",
                # Spain's regional parliaments (22 December 2026): "20261217 Comisión de Sanidad y Política Social"
                # (Murcia), "COMISSIÓ D'ASSUMPTES SOCIALS de dia 17/12/2026" (Balearics), "Comissions 22/12/26 10:00"
                # (Catalonia), "Comisión de Sanidad - 23/11/2026" (Castilla-La Mancha), "2026_12_18 Comisión de
                # Cultura" (Extremadura): their chairs give the floor as the plenary's do
                "es-mu": "es-mu-com", "es-ib": "es-ib-com", "es-ct": "es-ct-com", "es-cm": "es-cm-com", "es-ex": "es-ex-com",
                # Canadian provinces (22 December 2026): "December 10th, 2026 - Standing Committee on Legislative
                # Offices" (Alberta), "Dec. 16, 2026 - Public Accounts Committee Proceedings" (Nova Scotia), "Standing
                # Committee on Public Accounts - November 27, 2026" (Manitoba): the chair calls "MLA Wazny"
                "ca-ab": "ca-ab-com", "ca-ns": "ca-ns-com", "ca-mb": "ca-mb-com",
                # and PEI's (94 of its channel's last 120 streams): "Standing Committee on Public Accounts - December
                # 15th, 2026", whose chair calls members by given name ("Carolyn?" >> "Thank you, Chair.")
                "ca-pe": "ca-pe-com"}
MLA_CALLED = {"ca-ab-com", "ca-ns-com", "ca-mb-com", "ca-pe-com"}     # read as Saskatchewan's (isilive_video.turns_sk)
GIVEN_CALLED = {"ca-pe-com"}                                          # but by given name (_turns_given)
REGIONAL_COM = {"br-sp", "br-mg", "br-rs", "br-go", "mx-cmx", "mx-jal", "mx-gua",   # read exactly as their plenary
                "br-sc", "br-pe", "br-es", "br-mt", "mx-mex", "mx-chh", "mx-yuc", "mx-son", "ar-c",
                "br-ms", "br-df", "es-mu", "es-ib", "es-ct", "es-cm", "es-ex"}
LIKE_PLENARY = {"py-sen", "cr", "pa", "gt", "sv", "pe"}   # their committees read exactly as their plenary (captions only)
COMMITTEE_ROOM = re.compile(r"\b(committee|committees|comisi[oó]n|comisiones|comiss[aã]o|comiss[oõ]es|comissi[oó]|comissions)\b", re.I)
for _plen, _com in COMMITTEE_OF.items():      # not `_base`: that is the yt-dlp command's builder above
    _ch, _house, _lang = CHANNELS[_plen]
    CHANNELS[_com] = (_ch, "%s (comisiones)" % _house, _lang)
    # "AUDIENCIA PÚBLICA COMISIÓN CUARTA DE SENADO" too; not the Chilean Senate's "Comisiones en 1 minuto" reel
    SITTING[_com] = r"^(?!.*\ben \d+ minutos?\b).*\bcomisi[oó]n(es)?\b"
    if _lang == "en":               # a Canadian province's "... Committee Proceedings", read by name (MLA_CALLED)
        CHANNELS[_com] = (_ch, "%s (committees)" % _house, _lang)
        SITTING[_com] = r"\bcommittee\b"
        continue
    if _lang == "pt":               # "Comissão de Agricultura avalia ...", "Subcomissão debate ...", "CPMI ..."
        CHANNELS[_com] = (_ch, "%s (comissões)" % _house, _lang)
        SITTING[_com] = r"\b(sub)?comiss[aã]o\b|\bcomiss[oõ]es\b|\bcpmi\b|\bcpi\b"
    READ_AS_LATAM.add(_com)
    HEAR_ON_REQUEST.add(_com)
    if _plen in MARKERS:
        MARKERS[_com] = MARKERS[_plen]


# The Spanish Senado's committees read as its plenary does (BOTH_WAYS), not the Latin American way, and once:
# not the "sonido sala" copy of a stream also posted with interpretation (21 December 2026)
READ_AS_LATAM.discard("es-senado-com")
HEAR_ON_REQUEST.discard("es-senado-com")       # as its plenary: captions only, not another committee transcribed first
for _plen in REGIONAL_COM:
    for _reg in (READ_AS_LATAM, HEAR_ON_REQUEST, CALLED):
        (_reg.add if _plen in _reg else _reg.discard)(COMMITTEE_OF[_plen])
    if _plen.startswith("mx-"):     # their committee chairs hand over informally: "Sí, diputado Millán." (latam_turns.called)
        READ_AS_LATAM.add(COMMITTEE_OF[_plen])
for _plen in LIKE_PLENARY:
    HEAR_ON_REQUEST.discard(COMMITTEE_OF[_plen])
    LATAM_CHANNELS[COMMITTEE_OF[_plen]] = CHANNELS[COMMITTEE_OF[_plen]]
BOTH_WAYS.add("es-senado-com")
# a regional committee's chair says both: "Tiene la palabra el señor Cobo por parte del Grupo ..." and "señor Serrano.
# Tiene la palabra" (Castilla-La Mancha's Economía y Presupuestos, 9 December 2026)
BOTH_WAYS.update(("es-mu-com", "es-cm-com", "es-ex-com"))
# the Parlament de Catalunya's plenary is "Plens 18/12/26 09:00", beside "Conferències de premsa", "Actes
# institucionals" and "Ponències" the same day: a request for the floor read (and queued) a press conference
SITTING["es-ct"] = r"^plens?\b|\bple del parlament\b"
for _com in ("es-ib-com", "es-ct-com"):      # Catalan titles: "COMISSIÓ D'EDUCACIÓ", "Comissions 22/12/26 10:00"
    SITTING[_com] = r"\bcomissi[oó]\b|\bcomissions\b|\bcomisi[oó]n\b"
    HEAR_ON_REQUEST.add(_com)               # their committee streams carry no captions (22 December 2026)
CHANNELS["es-ib-com"] = (CHANNELS["es-ib"][0], "%s (comisiones)" % CHANNELS["es-ib"][1], "ca")    # heard in Catalan
SITTING["es-senado-com"] = r"^(?!.*sonido sala).*\bcomisi[oó]n\b"


def _turns_mla(words, name, roster):
    from src import isilive_video as iv
    return iv.turns_sk(words, name, list(roster))[0]


GIVEN_LONGEST = 600


def _turns_given(words, name, roster):
    """A member's turns in PEI's standing committees (22 December 2026): the chair calls each by given name alone, as a
    sentence of its own ("Um Carolyn?", "Tyler.", "Peter."), and the member opens "Thank you, Chair." A given name two
    sitting members share is never read; the turn runs to the next call, held to ten minutes."""
    first = lambda n: re.sub(r"[^a-z]", "", ev.fold(n.split()[0])) if n.split() else ""
    firsts = [first(r) for r in roster]
    mine = first(name)
    if not mine or firsts.count(mine) != 1:
        return []
    said = [re.sub(r"[^a-z]", "", ev.fold(w)) for _t, w in words]
    import difflib

    def known(w):                       # the captions' "Sydney" for Sidney MacEwen: near one given name, nearer than the rest
        if w in firsts:
            return w
        near = sorted(((difflib.SequenceMatcher(None, w, f).ratio(), f) for f in set(firsts)), reverse=True)
        return near[0][1] if near and near[0][0] >= 0.8 and (len(near) < 2 or near[0][0] - near[1][0] > 0.1) else None
    calls = []
    for i in range(len(words) - 4):
        if not said[i] or words[i][1].rstrip()[-1:] not in ".?":
            continue
        who = known(said[i])
        if not who:
            continue
        ahead = [w for w in said[i + 1:i + 9] if w][:6]                 # past the captions' ">>"
        if "chair" in ahead and any(w in ("thank", "thanks") for w in ahead[:ahead.index("chair")]):
            calls.append((words[i + 1][0], who))
    out = []
    for n, (t0, who) in enumerate(calls):
        if who != mine:
            continue
        t1 = calls[n + 1][0] if n + 1 < len(calls) else words[-1][0] + 1
        out.append((t0, min(t1, t0 + GIVEN_LONGEST)))
    return out


def committee_of(cc, text):
    """The committee route of a chamber whose committees stream on its own channel, when the request names one."""
    return COMMITTEE_OF.get(cc) if COMMITTEE_ROOM.search(text or "") else None


AS_ASKED = {"foreign": "exteriores", "finance": "hacienda", "treasury": "hacienda", "budget": "presupuesto", "health": "salud",
            "education": "educacion", "justice": "justicia", "constitutional": "constitucional", "defence": "defensa",
            "defense": "defensa", "labour": "trabajo", "labor": "trabajo", "economy": "economia", "energy": "energia",
            "women": "mujer", "family": "familia", "agriculture": "agricultura", "security": "seguridad"}
AS_ASKED_PT = {"foreign": "exteriores", "finance": "financas", "budget": "orcamento", "health": "saude", "education": "educacao",
               "justice": "justica", "constitutional": "constituicao", "defence": "defesa", "defense": "defesa",
               "labour": "trabalho", "labor": "trabalho", "economy": "economicos", "energy": "energia", "women": "mulher",
               "family": "familia", "agriculture": "agricultura", "security": "seguranca", "rights": "direitos",
               "human": "humanos", "infrastructure": "infraestrutura", "environment": "ambiente", "culture": "cultura"}


MONTH_WORDS = {"january", "february", "march", "april", "june", "july", "august", "september", "october", "november",
               "december"} | {ev.fold(m) for m in MESES} | {ev.fold(m) for m in MESES_PT}


def committee_words(text):
    """The words of a request or a title that can name a committee: not the month both carry (22 December 2026)."""
    asked = {w for w in re.findall(r"\w{5,}", ev.fold(text or ""))} - {
        "comision", "comisiones", "committee", "senado", "senate", "comissao", "comissoes", "federal", "camara", "chamber",
        "deputies", "deputados", "brazil", "brazilian", "reuniao", "reunion", "sesion", "ordinaria", "envivo",
        "comissio", "comissions", "hores", "illes", "balears", "parlament", "catalunya"} - MONTH_WORDS
    # the Balearic and Catalan titles' "COMISSIÓ ... hores", and the chamber's own name in a request
    return asked | {AS_ASKED[w] for w in list(asked) if w in AS_ASKED} | {AS_ASKED_PT[w] for w in list(asked) if w in AS_ASKED_PT}


def committee_days(cc, days, text):
    """A committee route's streams that day, only the committee's the request names where it names one of them, so a
    route that transcribes on request doesn't queue another committee's stream first; all of them otherwise."""
    if not text or cc not in COMMITTEE_OF.values() or not days:
        return days
    want = committee_words(text)
    return [(i, t) for i, t in days if want & committee_words(t)] or days


def committee_first(turns, text):
    """A committee route's turns with those in the committee the request names first ("the foreign affairs committee"
    -> "COMISIÓN DE RELACIONES EXTERIORES"), each group longest first as before."""
    asked = {w for w in re.findall(r"\w{5,}", ev.fold(text))} - {"comision", "comisiones", "committee", "senado", "senate",
                                                                  "comissao", "comissoes", "federal", "camara", "chamber",
                                                                  "deputies", "deputados", "brazil", "brazilian"}
    asked |= {AS_ASKED[w] for w in list(asked) if w in AS_ASKED} | {AS_ASKED_PT[w] for w in list(asked) if w in AS_ASKED_PT}
    return sorted(turns, key=lambda t: 0 if asked & set(re.findall(r"\w{5,}", ev.fold(t.get("title") or ""))) else 1)
