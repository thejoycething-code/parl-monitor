"""Clips cut from a video someone attaches to a James Bot message (3 December 2026).

Chris: "Let's work on clipping for Canada, Australia and all others now. Lead
with Canada and Australia". Neither can be fetched by the tool: Canada's
ParlVU and SenVU disallow every robot, and Australia's aph.gov.au refuses the
Mini at its firewall, robots.txt included (docs/live-clip.md, "Other
parliaments"). Where a parliament's terms allow clips but its video can't be
fetched (config/clip-sources.yaml `status: manual`), a person downloads the
speech from the official player and attaches the file to a message tagging
James Bot:

    @James Bot clip Garnett Genuis on 2 December   (with the MP4 attached)

James Bot's listener saves the attachment beside the tag (the CoS agent's
agent.py, CLIP_INBOX/files/); the clip server then:

  * tells the parliament from the message ("Canada", "the Commons in
    Ottawa", "Tweede Kamer") or from whose name it is (the store's members of
    each parliament with a file route);
  * refuses, with the reason, a parliament whose terms need an agreement we
    don't have (`needs-agreement`, Australia) or whose terms were never read
    (`not-built`, or no entry at all);
  * looks the speech up in the store (ca_speeches, nl_speeches) for its text,
    so the cut starts and ends on the speech's own first and last words, and
    its Hansard link for the post; without it, the best minute of the file by
    the words of the message;
  * cuts the house shapes under the parliament's own `edits:` rule and
    `credit:`: trim-only (France's rule, and any parliament whose terms allow
    no change but length) keeps the whole picture, letterboxed, with nothing
    on it but the captions and the credit.

Nothing is fetched from the parliament: the file is the person's.
"""

import datetime
import inspect
import os
import re
import subprocess
import tempfile

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCES = os.path.join(ROOT, "config", "clip-sources.yaml")
VIDEO_EXT = (".mp4", ".mov", ".m4v", ".mkv", ".webm", ".ts", ".avi")
CUTTABLE = ("manual", "open", "allowed")

# The parliament named in a message. First match wins, so a province or state
# comes before its country.
# "Argentina", and its slips in a quick Slack message ("Agentina's MP", 17 December 2026: read as the US Congress)
ARGENTINA = r"argentin(a|e|ian|o|os|as)|agentin(a|e|ian)|argetin(a|e|ian)"
NAMED = [
    ("gb-sct", r"\b(scottish parliament|holyrood|msps?|scottishparliament\.tv)\b"),
    ("gb-wls", r"\b(senedd|welsh parliament|senedd\.tv)\b"),
    ("gb-nir", r"\b(northern ireland assembly|ni assembly|stormont|mlas?|niassembly\.tv)\b"),
    ("gb-lon", r"\b(london assembly|mayor'?s question time|city hall|assembly member)\b"),
    # the regional parliaments by name (6 December 2026), ahead of their countries'
    ("de-hh", r"\b(hamburgische[nr]? b[üu]rgerschaft|b[üu]rgerschaft (in |von )?hamburg|hamburg(er)? (state )?parliament)\b"),
    ("pt-ma", r"\b(madeira|alram|assembleia legislativa da (regi[ãa]o aut[óo]noma da )?madeira)\b"),
    ("pt-az", r"\b(a[çc]ores|azores|alra|assembleia legislativa (da regi[ãa]o aut[óo]noma )?dos a[çc]ores)\b"),
    ("be-fwb", r"\b(f[ée]d[ée]ration wallonie-bruxelles|fwb|french community parliament)\b"),
    ("it-tc", r"\b(toscana|tuscany)\b"),
    ("br-to", r"\b(tocantins)\b"),
    ("br-ba", r"\b(bahia|alba)\b"),
    ("br-rs", r"\b(rio grande do sul|alrs)\b"),
    ("br-df", r"\b(c[aâ]mara legislativa do distrito federal|cldf)\b"),
    ("br-pr", r"\b(paran[aá]|alep)\b"),
    ("br-mg", r"\b(minas gerais|almg)\b"),
    ("br-am", r"\b(assembleia legislativa do amazonas|aleam)\b"),
    ("br-sp", r"\b(alesp|assembleia legislativa (do estado )?de s[aã]o paulo)\b"),
    ("br-pi", r"\b(piau[ií]|alepi)\b"),
    ("be-bru", r"\b(parlement bruxellois|parlement (de la r[ée]gion )?de bruxelles(-capitale)?|brussels(-capital)? (regional )?parliament|brussels hoofdstedelijk parlement|brussels parlement)\b"),
    ("mx-nle", r"\b(nuevo le[oó]n)\b"),
    ("de-ni", r"\b(nieders[äa]chsische[rn]? landtag|landtag (von |in )?niedersachsen|niedersachsen|lower saxony)\b"),
    # the Swiss cantons on Recapp's archive (src/recapp.py), by name
    ("ch-zh", r"\b(kantonsrat (des kantons )?z(ü|u|ue)rich|z(ü|u|ue)rich(er)? (kantonsrat|cantonal (parliament|council))|cantonal (parliament|council) of z(ü|u|ue)rich)\b"),
    ("ch-be", r"\b(gro(ss|ß)e[rn]? rat(es)? (des kantons )?bern|grand conseil (bernois|du canton de berne)|bern(ese)? (grosser rat|cantonal (parliament|council))|cantonal (parliament|council) of berne?)\b"),
    ("ch-bs", r"\b(gro(ss|ß)e[rn]? rat(es)? (des kantons )?basel(-stadt)?|basel(-stadt)? (grosser rat|cantonal (parliament|council))|basel-stadt|cantonal (parliament|council) of basel(-stadt)?)\b"),
    ("ch-gr", r"\b(gro(ss|ß)e[rn]? rat(es)? (des kantons |von )?graub(ü|u|ue)nden|b(ü|u|ue)ndner grosser rat|grand council of (the grisons|graub(ü|u|ue)nden)|"
              r"graub(ü|u|ue)nden('s)? (grosser rat|grand council|cantonal (parliament|council))|cantonal (parliament|council) of graub(ü|u|ue)nden|"
              r"cussegl grond|gran consiglio (dei )?grigion[ei])\b"),
    ("ch-zg", r"\b(kantonsrat (des kantons |von |of )?zug|zuger kantonsrat|(canton of )?zug('s)? (cantonal (council|parliament)|kantonsrat)|cantonal (council|parliament) of zug)\b"),
    ("ch-vd", r"\b(grand conseil (vaudois|de vaud|du canton de vaud)|vaud('s)? (grand council|cantonal (parliament|council))|cantonal (parliament|council) of vaud)\b"),
    ("ch-fr", r"\b(grand conseil (fribourgeois|de fribourg|du canton de fribourg)|fribourg('s)? (grand council|cantonal (parliament|council))|cantonal (parliament|council) of fribourg)\b"),
    ("ch-ne", r"\b(grand conseil (neuch[aâ]telois|de neuch[aâ]tel|du canton de neuch[aâ]tel)|neuch[aâ]tel('s)? (grand council|cantonal (parliament|council))|cantonal (parliament|council) of neuch[aâ]tel)\b"),
    ("ch-sg", r"\b(kantonsrat (des kantons )?s(t\.?|ankt) ?gallen|s(t\.?|ankt) ?gall(en|er) (kantonsrat|cantonal (parliament|council))|cantonal (parliament|council) of s(t\.?|aint) ?gall(en)?)\b"),
    ("ch-tg", r"\b(gro(ss|ß)e[rn]? rat(es)? (des kantons )?thurgau|thurgau(er)? (grosse[rn]? rat|kantonsrat|cantonal (parliament|council))|cantonal (parliament|council) of thurgau)\b"),
    ("ch-vs", r"\b(grand conseil (valaisan|du valais|du canton du valais)|walliser gro(ss|ß)e[rn]? rat|gro(ss|ß)e[rn]? rat(es)? (des kantons )?wallis|valais (grand council|cantonal (parliament|council))|cantonal (parliament|council) of valais)\b"),
    ("ch-ju", r"\b(parlement (jurassien|du jura|du canton du jura)|(cantonal )?parliament of (the canton of )?jura|jura('s)? cantonal parliament)\b"),
    ("ch-gl", r"\b(landrat (des kantons )?glarus|glarner landrat|glarus (landrat|cantonal (parliament|council))|cantonal (parliament|council) of glarus)\b"),
    ("de-he", r"\b(hessische[rn]? landtag|hessian (parliament|landtag)|landtag (von |in )?hessen)\b"),
    ("mx-sin", r"\b(sinaloa)\b"),
    ("mx-tam", r"\b(tamaulipas)\b"),
    ("br-pa", r"\b(alepa|assembleia legislativa do par[aá])\b"),
    ("it-ab", r"\b(abruzzo)\b"),
    ("it-mh", r"\b(consiglio regionale delle marche|marche regional council|regione marche|le marche)\b"),
    ("br-ce", r"\b(cear[aá]|alece)\b"),
    ("de-by", r"\b(bayerische[rn]? landtag|bavarian (parliament|landtag)|landtag (von |in )?bayern)\b"),
    ("de-be", r"\b(abgeordnetenhaus( von berlin)?|berlin house of representatives|berlin state parliament)\b"),
    ("de-bb", r"\b(landtag brandenburg|brandenburg(er)? landtag|brandenburg state parliament)\b"),
    ("de-mv", r"\b(mecklenburg-vorpommern|landtag mv)\b"),
    ("de-rp", r"\b(rheinland-pfalz|rhineland-palatinate)\b"),
    ("de-bw", r"\b(baden-w(ü|u|ue)rttemberg|landtag bw)\b"),
    ("de-st", r"\b(sachsen-anhalt|saxony-anhalt)\b"),
    ("de-sn", r"\b(s[äa]chsische[rn]? landtag|saxon (parliament|landtag)|sachsen(?!-anhalt)|saxony(?!-anhalt))\b"),
    ("it-tn", r"\b(consiglio (della )?provincia(le)?( autonoma)? di trento|consiglio provinciale (di )?tren(to|tino)|(autonomous )?province of trento|trento (provincial )?council|provincial council of trento)\b"),
    ("ch-ge", r"\b(grand conseil (genevois|de gen[eè]ve|du canton de gen[eè]ve)|genev(an|ese) (grand council|parliament)|geneva('s)? (grand council|cantonal (parliament|council))|(grand council|cantonal (parliament|council)) of geneva|canton (of geneva|de gen[eè]ve))(?!\w)"),
    ("at-vb", r"\b(vorarlberg(er)?)\b"),
    ("at-sb", r"\b(salzburger landtag|landtag (von |in )?salzburg|salzburg('s)? (landtag|state parliament|parliament|diet))\b"),
    ("at-ti", r"\b(tiroler landtag|landtag (von |in )?tirol|tyrol(ean|ese)? (parliament|landtag|diet)|(?<!south )(?<!süd)(tirol|tyrol)(?! del))\b"),
    ("it-pu", r"\b(puglia|apulia)\b"),
    ("de-sl", r"\b(saarland|saarl[aä]ndische[rn]? landtag|landtag des saarlandes)\b"),
    ("de-th", r"\b(th[üu]ringer landtag|thuringia|th[üu]ringen)\b"),
    ("de-nw", r"\b(nordrhein-westfalen|north rhine-westphalia|landtag nrw|nrw)\b"),
    ("be-dg", r"\b(deutschsprachige[rn]? gemeinschaft|german-speaking community)\b"),
    ("be-vl", r"\b(vlaams parlement|flemish parliament)\b"),
    ("be-wal", r"\b(parlement de wallonie|walloon parliament|wallonia|wallonie)\b"),
    ("it-cm", r"\b(campania)\b"),
    ("it-cl", r"\b(calabria)\b"),
    ("it-ve", r"\b(veneto)\b"),
    ("it-lz", r"\b(lazio)\b"),
    ("it-ml", r"\b(molise)\b"),
    ("it-er", r"\b(emilia[- ]romagna)\b"),
    ("it-sic", r"\b(sicil(?:y|ia|ian)|assemblea regionale siciliana|sicilian (?:regional )?assembly)\b"),
    ("it-um", r"\b(umbria)\b"),
    ("it-bs", r"\b(basilicata)\b"),
    ("br-ms", r"\b(mato grosso do sul|alems)\b"),
    ("br-es", r"\b(esp[ií]rito santo)\b"),
    ("br-mt", r"\b(mato grosso(?! do sul)|almt)\b"),
    ("br-go", r"\b(goi[aá]s|alego)\b"),
    ("br-pb", r"\b(para[ií]ba|alpb)\b"),
    ("br-ro", r"\b(rond[oô]nia)\b"),
    ("br-pe", r"\b(pernambuco|alepe)\b"),
    ("br-ma", r"\b(maranh[aã]o)\b"),
    ("br-al", r"\b(alagoas)\b"),
    ("br-ac", r"\b(aleac|assembleia (legislativa )?do acre|acre (state )?(legislative )?assembly|estado do acre)\b"),
    ("br-ap", r"\b(amap[aá])(?!\w)"),
    ("br-rn", r"\b(rio grande do norte)\b"),
    ("br-sc", r"\b(santa catarina|alesc)\b"),
    ("br-se", r"\b(sergipe|alese)\b"),
    ("mx-agu", r"\b(aguascalientes)\b"),
    ("mx-bcs", r"\b(baja california sur)\b"),
    ("mx-cam", r"\b(campeche)\b"),
    ("mx-chp", r"\b(chiapas)\b"),
    ("mx-coa", r"\b(coahuila)\b"),
    ("mx-col", r"\b(colima)\b"),
    ("mx-mex", r"\b(estado de m[eé]xico|state of mexico|edom[eé]x)\b"),
    ("mx-pue", r"\b(puebla)\b"),
    ("mx-roo", r"\b(quintana roo)\b"),
    ("mx-slp", r"\bsan luis potos[ií](?!\w)"),
    ("mx-son", r"\b(sonora)\b"),
    ("mx-tla", r"\b(tlaxcala)\b"),
    ("br-rr", r"\b(roraima|alerr)\b"),
    ("mx-dur", r"\b(congreso (del estado )?de durango|durango('s)? (state )?(congress|legislature)|state (congress|legislature) of durango)\b"),
    ("mx-mor", r"\b(congreso (del estado )?de morelos|morelos('s)? (state )?(congress|legislature)|state (congress|legislature) of morelos)\b"),
    ("mx-nay", r"\b(nayarit)\b"),
    ("mx-tab", r"\b(tabasco)\b"),
    ("mx-zac", r"\b(zacatecas)\b"),
    ("mx-yuc", r"\b(yucat[aá]n)\b"),
    ("mx-gro", r"\b(congreso (del estado )?de guerrero|guerrero (state )?congress|estado de guerrero)\b"),
    ("mx-bc", r"\bbaja california\b(?! sur)"),
    ("mx-hid", r"\b(congreso (del estado )?de hidalgo|hidalgo (state )?congress|estado de hidalgo)\b"),
    ("mx-cmx", r"\b(congreso de la ciudad de m[eé]xico|cdmx|mexico city)\b"),
    ("mx-jal", r"\b(jalisco)\b"),
    ("mx-que", r"\b(quer[eé]taro)\b"),
    ("mx-oax", r"\b(oaxaca)\b"),
    ("mx-gua", r"\b(guanajuato)\b"),
    ("mx-mic", r"\b(michoac[aá]n)\b"),
    ("mx-ver", r"\b(congreso (del estado )?de veracruz|veracruz (state )?congress)\b"),
    ("mx-chh", r"\b(chihuahua)\b"),
    ("pl-senat", r"\b(senat rp|polish senate|senat(u|em|ie)?)\b"),
    ("br-senado", r"\b(senado federal|brazilian senate|tv senado)\b"),
    ("de-br", r"\b(bundesrat(es)?|german federal council)\b"),
    ("de", r"\b(bundestag|german parliament|germany|german)\b"),
    ("au-qld", r"\b(queensland|qld)\b"),
    ("au-nsw", r"\b(new south wales|nsw)\b"),
    ("au-nt", r"\b(northern territory|nt legislative assembly|nt parliament)\b"),
    ("au-vic", r"\b(victoria(n)? (parliament|legislative assembly)|parliament of victoria|spring street)\b"),
    ("au-wa", r"\b(western australian?|parliament of wa)\b"),
    ("au-sa", r"\b(south australian?|parliament of sa)\b"),
    ("au-tas", r"\b(tasmania(n)?|parliament of tasmania)\b"),
    ("au-act", r"\b(act legislative assembly|act assembly|legislative assembly for the act|canberra assembly)\b"),
    ("au-states", r"\b(new south wales|nsw parliament|parliament of victoria|victorian parliament|queensland|"
                  r"western australia|south australia|tasmania|tasmanian|northern territory|"
                  r"act legislative assembly)\b"),
    ("au", r"\b(australia|australian|canberra|parlview|house of representatives|senate estimates)\b"),
    ("un", r"\b(united nations|un web ?tv|webtv\.un\.org|security council|unga|human rights council)\b|"
           r"\b(un|u\.n\.)\b.{0,30}\bgeneral assembly\b"),
    # the assemblies of national parliamentarians (15 December 2026), ahead of "Strasbourg" meaning the EP
    ("pace", r"(?-i:\bPACE\b)|\bcouncil of europe\b|\bassembl[ée]e parlementaire du conseil de l'europe\b|\bpace\.coe\.int\b"),
    ("oscepa", r"\bosce\b|\boscepa\b"),
    ("eu", r"\b(european parliament|europarl|parlement europ[ée]en|parlamento europeo|europ[äa]isches parlament|"
           r"strasbourg|ep plenary|meps?)\b|multimedia\.europarl\.europa\.eu"),
    ("ca-on", r"\b(ontario|queen's park|legislative assembly of ontario)\b"),
    ("ca-qc", r"\b(quebec|québec|assembl[ée]e nationale du qu[ée]bec|national assembly of quebec)\b"),
    ("ca-ab", r"\b(alberta)\b"),
    ("ca-nl", r"\b(newfoundland|labrador)\b"),
    ("ca-nb", r"\b(new brunswick|nouveau-brunswick)\b"),
    ("ca-mb", r"\b(manitoba)\b"),
    ("ca-bc", r"\b(british columbia|victoria legislature)\b"),
    ("ca-ns", r"\b(nova scotia)\b"),
    ("ca-pe", r"\b(prince edward island|p\.?e\.?i\.?)\b"),
    ("ca-sk", r"\b(saskatchewan)\b"),
    ("ca-nu", r"\bnunavut\b"),
    ("ca-yt", r"\byukon\b"),
    ("ca-nt", r"\b(northwest territories|nwt)\b"),
    ("ca-terr", r"\b(yukon|northwest territories|nunavut)\b"),
    ("ca", r"\b(canada|canadian|ottawa|parlvu|senvu|house of commons of canada|question period)\b"),
    ("nl-ek", r"\b(eerste kamer|dutch senate|senaat)\b|eerstekamer\.nl"),
    ("nl", r"\b(netherlands|dutch|tweede kamer|debat direct)\b"),
    ("be", r"\b(belgium|belgian|la chambre|de kamer)\b"),
    ("it", r"\b(italy|italian|camera dei deputati|senato)\b"),
    ("mx", r"\b(mexico|mexican|canal del congreso)\b"),
    ("es-cb", r"\b(cantabria|parlamento de cantabria)\b"),
    ("es-cl", r"\b(castilla y le[oó]n)\b"),
    ("es-ar", r"\b(arag[oó]n)\b"),
    ("es-ri", r"\b(la rioja)\b"),
    ("es-an", r"\b(andaluc[ií]a|andalusia)\b"),
    ("es-cn", r"\b(canarias|canary islands)\b"),
    ("es-as", r"\b(asturias|junta general)\b"),
    ("es-mu", r"\b(murcia|asamblea regional)\b"),
    ("es-ib", r"\b(balears|baleares|balearic|mallorca|parlament de les illes)\b"),
    ("es-ct", r"\b(catalunya|catalu[nñ]a|catalonia|catalan parliament)\b"),
    ("es-cm", r"\b(castilla[- ]la mancha|cortes de castilla-la mancha)\b"),
    ("es-ex", r"\b(extremadura|asamblea de extremadura)\b"),
    ("es-md", r"\b(asamblea de madrid|madrid assembly|madrid regional assembly)\b"),
    ("es-vc", r"\b(corts valencianes|valencia|valencian|comunitat valenciana)\b"),
    ("do", r"\b(dominican republic|rep[uú]blica dominicana|dominicana|dominican)\b"),
    ("cl-sen", r"\b(senado de chile|chilean senate|senate of chile|tv ?senado chile)\b"),
    ("cl", r"\b(chile|chilean|chileno|chilena)\b"),
    ("co-sen", r"\b(senado de colombia|colombian senate|senate of colombia)\b"),
    ("co", r"\b(colombia|colombian|colombiano|colombiana)\b"),
    ("pe", r"\b(per[uú]|peruvian|peruano|peruana)\b"),
    ("ec", r"\b(ecuador|ecuadorian|ecuatoriano|ecuatoriana)\b"),
    ("hn", r"\b(honduras|honduran|hondure[nñ]o|hondure[nñ]a)\b"),
    ("pa", r"\b(panam[aá]|panamanian|paname[nñ]o|paname[nñ]a)\b"),
    ("sv", r"\b(el salvador|salvadoran|salvadore[nñ]o|salvadore[nñ]a)\b"),
    ("uy-sen", r"\b(senado (de|del) uruguay|uruguayan senate|senate of uruguay|c[aá]mara de senadores del uruguay)\b"),
    ("uy", r"\b(uruguay|uruguayan|uruguayo|uruguaya)\b"),
    ("bo-sen", r"\b(senado (de|del) bolivia|bolivian senate|senate of bolivia|c[aá]mara de senadores de bolivia)\b"),
    ("bo", r"\b(bolivia|bolivian|boliviano|boliviana)\b"),
    ("cr", r"\b(costa rica|costa rican|costarricense)\b"),
    ("ni", r"\b(nicaragua|nicaraguan|nicarag[uü]ense)\b"),
    ("ve", r"\b(venezuela|venezuelan|venezolano|venezolana)\b"),
    ("py-sen", r"\b(senado (de|del) paraguay|paraguayan senate|senate of paraguay)\b"),
    ("py-dip", r"\b(paraguay|paraguayan|paraguayo|paraguaya)\b"),
    ("gt", r"\b(guatemala|guatemalan|guatemalteco)\b"),
    ("es-ga", r"\b(galicia|galician parliament|parlamento de galicia)\b"),
    ("es-senado", r"\b(senado (de espa[ñn]a|espa[ñn]ol)|spanish senate|senate of spain)\b"),
    ("fr-senat", r"\b(s[ée]nat( fran[çc]ais| de la r[ée]publique)?|french senate|senate of france)\b"),
    ("es", r"\b(spain|spanish|congreso de los diputados|(?<!canal del )congreso)\b"),
    ("pt", r"\b(portugal|portuguese|assembleia da rep[uú]blica)\b"),
    ("br", r"\b(brazil|brazilian|c[aâ]mara dos deputados|senado federal)\b"),
    ("pl", r"\b(poland|polish|sejm)\b"),
    ("hu", r"\b(hungary|hungarian|orsz[aá]ggy[uű]l[eé]s)\b"),
    ("sk", r"\b(slovakia|slovak)\b"),
    ("hr", r"\b(croatia|croatian|sabor)\b"),
    ("ar", r"\b(%s)\b" % ARGENTINA),
    ("us", r"\b(united states|congress|congressman|congresswoman|house floor|senate floor|houselive|"
           r"capitol hill)\b|\bu\.?s\.? (house|senate|congress|representative|senator)\b"),
]

NAMES = {"it-tn": "the Consiglio provinciale di Trento", "ch-zg": "the Kantonsrat of Zug", "ch-gr": "the Grosser Rat of Graubünden", "at-sb": "the Salzburger Landtag", "mx-zac": "the Legislatura del Estado de Zacatecas", "br-rr": "the Assembleia Legislativa de Roraima", "mx-dur": "the Congreso del Estado de Durango", "mx-mor": "the Congreso del Estado de Morelos", "mx-nay": "the Congreso del Estado de Nayarit", "mx-tab": "the Congreso del Estado de Tabasco", "ch-vd": "the Grand Conseil de Vaud", "ch-fr": "the Grand Conseil de Fribourg", "ch-ne": "the Grand Conseil de Neuchâtel", "ch-sg": "the Kantonsrat St. Gallen", "ch-tg": "the Grosser Rat Thurgau", "ch-vs": "the Grand Conseil du Valais", "ch-ju": "the Parlement jurassien", "ch-gl": "the Landrat Glarus", "ch-ge": "the Grand Conseil de Genève", "at-vb": "the Landtag Vorarlberg", "at-ti": "the Tiroler Landtag", "it-pu": "the Consiglio regionale della Puglia", "br-ma": "the Assembleia Legislativa do Maranhão", "br-al": "the Assembleia Legislativa de Alagoas", "br-ac": "the Assembleia Legislativa do Acre", "br-ap": "the Assembleia Legislativa do Amapá", "br-rn": "the Assembleia Legislativa do Rio Grande do Norte", "br-sc": "the Assembleia Legislativa de Santa Catarina", "br-se": "the Assembleia Legislativa de Sergipe", "mx-agu": "the Congreso del Estado de Aguascalientes", "mx-bcs": "the Congreso del Estado de Baja California Sur", "mx-cam": "the Congreso del Estado de Campeche", "mx-chp": "the Congreso del Estado de Chiapas", "mx-coa": "the Congreso del Estado de Coahuila de Zaragoza", "mx-col": "the Congreso del Estado de Colima", "mx-mex": "the Congreso del Estado de México", "mx-pue": "the Congreso del Estado de Puebla", "mx-roo": "the Congreso del Estado de Quintana Roo", "mx-slp": "the Congreso del Estado de San Luis Potosí", "mx-son": "the Congreso del Estado de Sonora", "mx-tla": "the Congreso del Estado de Tlaxcala", "mx-gro": "the Congreso del Estado de Guerrero", "mx-bc": "the Congreso del Estado de Baja California", "br-go": "the Assembleia Legislativa de Goiás", "br-pb": "the Assembleia Legislativa da Paraíba", "br-ro": "the Assembleia Legislativa de Rondônia", "br-pe": "the Assembleia Legislativa de Pernambuco", "mx-yuc": "the Congreso del Estado de Yucatán", "be-bru": "the Parlement bruxellois", "de-hh": "the Hamburgische Bürgerschaft", "pt-ma": "the Assembleia Legislativa da Madeira", "pt-az": "the Assembleia Legislativa dos Açores", "br-ba": "the Assembleia Legislativa da Bahia", "br-rs": "the Assembleia Legislativa do Rio Grande do Sul", "br-df": "the Câmara Legislativa do Distrito Federal", "br-pr": "the Assembleia Legislativa do Paraná", "br-mg": "the Assembleia Legislativa de Minas Gerais", "br-am": "the Assembleia Legislativa do Amazonas", "br-sp": "the Assembleia Legislativa do Estado de São Paulo", "br-pi": "the Assembleia Legislativa do Piauí", "de-ni": "the Niedersächsischer Landtag", "ch-zh": "the Kantonsrat Zürich", "ch-be": "the Grosser Rat of the canton of Bern", "ch-bs": "the Grosser Rat Basel-Stadt", "be-fwb": "the Parlement de la Fédération Wallonie-Bruxelles", "it-tc": "the Consiglio regionale della Toscana", "br-to": "the Assembleia Legislativa do Tocantins", "mx-nle": "the Congreso del Estado de Nuevo León", "au-hor": "the House of Representatives", "au-sen": "the Australian Senate", "es-ga": "the Parlamento de Galicia", "es-senado": "the Senado", "fr-senat": "the Sénat", "de-he": "the Hessischer Landtag", "mx-sin": "the Congreso del Estado de Sinaloa", "mx-tam": "the Congreso del Estado de Tamaulipas", "br-pa": "the Assembleia Legislativa do Pará", "it-ab": "the Consiglio regionale dell'Abruzzo", "it-mh": "the Consiglio regionale delle Marche", "br-ce": "the Assembleia Legislativa do Ceará", "de-by": "the Bayerischer Landtag", "de-be": "the Abgeordnetenhaus von Berlin", "de-bb": "the Landtag Brandenburg", "de-mv": "the Landtag Mecklenburg-Vorpommern", "de-rp": "the Landtag Rheinland-Pfalz", "de-bw": "the Landtag von Baden-Württemberg", "de-st": "the Landtag von Sachsen-Anhalt", "de-sl": "the Landtag des Saarlandes", "de-th": "the Thüringer Landtag", "de-nw": "the Landtag Nordrhein-Westfalen", "de-sn": "the Sächsischer Landtag", "be-dg": "the Parlament der Deutschsprachigen Gemeinschaft", "be-vl": "the Vlaams Parlement", "be-wal": "the Parlement de Wallonie", "it-cm": "the Consiglio regionale della Campania", "it-cl": "the Consiglio regionale della Calabria", "it-ve": "the Consiglio regionale del Veneto", "it-lz": "the Consiglio regionale del Lazio", "it-ml": "the Consiglio regionale del Molise", "it-er": "the Assemblea legislativa dell'Emilia-Romagna", "it-sic": "the Assemblea Regionale Siciliana", "it-um": "the Assemblea legislativa dell'Umbria", "it-bs": "the Consiglio regionale della Basilicata", "br-ms": "the Assembleia Legislativa de Mato Grosso do Sul", "br-es": "the Assembleia Legislativa do Espírito Santo", "br-mt": "the Assembleia Legislativa de Mato Grosso", "mx-hid": "the Congreso del Estado de Hidalgo", "mx-cmx": "the Congreso de la Ciudad de México", "mx-jal": "the Congreso del Estado de Jalisco", "mx-que": "the Legislatura del Estado de Querétaro", "mx-oax": "the Congreso del Estado de Oaxaca", "mx-gua": "the Congreso del Estado de Guanajuato", "mx-mic": "the Congreso del Estado de Michoacán", "mx-ver": "the Congreso del Estado de Veracruz", "mx-chh": "the Congreso del Estado de Chihuahua", "un": "the United Nations", "au-qld": "Queensland", "au-nsw": "the Parliament of New South Wales", "au-wa": "the Parliament of Western Australia", "au-sa": "the Parliament of South Australia", "au-nt": "the Legislative Assembly of the Northern Territory", "au-vic": "the Legislative Assembly of Victoria", "au-tas": "the Parliament of Tasmania", "au-act": "the ACT Legislative Assembly", "au-states": "Australia's state and territory parliaments", "ca-on": "Ontario", "ca-qc": "Quebec", "ca-ab": "Alberta", "ca-nl": "Newfoundland and Labrador", "ca-yt": "Yukon", "ca-nt": "the Northwest Territories", "ca-nu": "Nunavut",
         "ca-nb": "New Brunswick", "ca-mb": "Manitoba", "ca-bc": "British Columbia", "ca-ns": "Nova Scotia",
         "ca-pe": "Prince Edward Island", "ca-sk": "Saskatchewan", "ca-terr": "the territories",
         "pace": "the Parliamentary Assembly of the Council of Europe", "oscepa": "the OSCE Parliamentary Assembly",
         "eu": "the European Parliament", "eu-ebs": "the EU's chambers (EbS)", "eu-council": "the Council of the EU", "it-sen": "the Italian Senate", "nl-ek": "the Eerste Kamer", "gb-sct": "the Scottish Parliament",
         "gb-wls": "the Senedd", "gb-nir": "the Northern Ireland Assembly", "gb-lon": "the London Assembly", "de": "the Bundestag", "de-br": "the Bundesrat", "pl-senat": "the Senat RP", "br-senado": "the Senado Federal", "au": "Australia", "ca": "Canada", "nl": "the Netherlands", "be": "Belgium", "it": "Italy",
         "es": "Spain", "es-cb": "the Parlamento de Cantabria", "es-cl": "the Cortes de Castilla y León",
         "es-ar": "the Cortes de Aragón", "es-ri": "the Parlamento de La Rioja", "es-an": "the Parlamento de Andalucía",
         "es-cn": "the Parlamento de Canarias", "es-as": "the Junta General de Asturias",
         "es-vc": "the Corts Valencianes", "es-mu": "the Asamblea Regional de Murcia",
         "es-ib": "the Parlament de les Illes Balears", "es-ct": "the Parlament de Catalunya",
         "es-cm": "the Cortes de Castilla-La Mancha", "es-ex": "the Asamblea de Extremadura", "es-md": "the Asamblea de Madrid", "es-pv": "the Parlamento Vasco", "pt": "Portugal", "mx": "Mexico", "br": "Brazil", "pl": "Poland", "hu": "Hungary",
         "sk": "Slovakia", "hr": "Croatia", "ar": "Argentina", "ar-dip": "the Cámara de Diputados de la Nación", "ar-sen": "the Senado de la Nación", "ar-c": "the Legislatura de la Ciudad de Buenos Aires", "ar-b-dip": "the Cámara de Diputados de la Provincia de Buenos Aires", "ar-b-sen": "the Senado de la Provincia de Buenos Aires", "ar-k-dip": "the Cámara de Diputados de Catamarca", "ar-h": "the Cámara de Diputados del Chaco", "ar-u": "the Legislatura del Chubut", "ar-x": "the Legislatura de Córdoba", "ar-w-dip": "the Cámara de Diputados de Corrientes", "ar-w-sen": "the Senado de Corrientes", "ar-e-sen": "the Senado de Entre Ríos", "ar-p": "the Legislatura de Formosa", "ar-f": "the Legislatura de La Rioja", "ar-m-sen": "the Senado de Mendoza", "ar-n": "the Cámara de Representantes de Misiones", "ar-q": "the Legislatura del Neuquén", "ar-r": "the Legislatura de Río Negro", "ar-a-dip": "the Cámara de Diputados de Salta", "ar-a-sen": "the Senado de Salta", "ar-j": "the Cámara de Diputados de San Juan", "ar-d-dip": "the Cámara de Diputados de San Luis", "ar-z": "the Legislatura de Santa Cruz", "ar-s-sen": "the Senado de Santa Fe", "ar-v": "the Legislatura de Tierra del Fuego", "ar-t": "the Legislatura de Tucumán", "ar-y": "the Legislatura de Jujuy", "ar-l": "the Cámara de Diputados de La Pampa", "ar-g": "the Cámara de Diputados de Santiago del Estero", "ar-k-sen": "the Senado de Catamarca", "ar-d-sen": "the Senado de San Luis", "ar-s-dip": "the Cámara de Diputados de Santa Fe", "ar-e-dip": "the Cámara de Diputados de Entre Ríos", "ar-m-dip": "the Cámara de Diputados de Mendoza", "ch": "Switzerland", "at": "Austria",
         "us": "the United States", "fr": "France", "ie": "Ireland", "do": "the Dominican Republic", "gt": "Guatemala",
         "cr": "the Asamblea Legislativa de Costa Rica", "uy-sen": "the Cámara de Senadores del Uruguay",
         "bo-sen": "the Cámara de Senadores de Bolivia", "ni": "the Asamblea Nacional de Nicaragua",
         "ve": "the Asamblea Nacional de Venezuela"}

# Why a parliament can't be cut from a file, in words staff read.
WHY = {
    "needs-agreement": ("The video terms for %s need written permission first, and we don't have it yet, so I "
                        "can't cut it, even from a file you send."),
    "not-built": ("I haven't got the video terms for %s on file yet, so I can't cut it, even from a file you send."),
}


def sources(path=SOURCES):
    with open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def video_files(tag):
    """The attached videos James Bot's listener saved: [path], existing ones only."""
    out = []
    for f in tag.get("files") or []:
        p = f.get("path") if isinstance(f, dict) else f
        if p and str(p).lower().endswith(VIDEO_EXT) and os.path.exists(p):
            out.append(p)
    return out


# Argentina's provinces (ISO 3166-2:AR letters), 5 December 2026; a two-chamber province takes -dip or -sen.
AR_PROVINCES = (("c", r"ciudad (?:aut[oó]noma )?de buenos aires|\bcaba\b|legislatura porte[nñ]a", False),
                ("b", r"provincia de buenos aires|bonaerense|\bpba\b", True),
                ("k", r"catamarca", True), ("h", r"chaco", False), ("u", r"chubut", False),
                ("x", r"c[oó]rdoba", False), ("w", r"corrientes", True), ("e", r"entre r[ií]os", True),
                ("p", r"formosa", False), ("y", r"jujuy", False), ("l", r"la pampa", False),
                ("f", r"la rioja", False), ("m", r"mendoza", True), ("n", r"misiones", False),
                ("q", r"neuqu[eé]n", False), ("r", r"r[ií]o negro", False), ("a", r"salta", True),
                ("j", r"san juan", False), ("d", r"san luis", True), ("z", r"santa cruz", False),
                ("s", r"santa fe", True), ("g", r"santiago del estero", False), ("v", r"tierra del fuego", False),
                ("t", r"tucum[aá]n", False))
AR_CUE = r"argentin|agentin|argetin|legislatura|provincia|legislador|bonaerense|porte[nñ]|\bpba\b|\bcaba\b|naci[oó]n\b"


def ar_chamber(text):
    """The Argentine chamber a message names: a province's ('ar-x', 'ar-b-sen') or the Congress's ('ar-dip',
    'ar-sen'), 'ar' for Argentina with no chamber, or None."""
    t = text or ""
    senate = re.search(r"\bsenad", t, re.I)
    for code, pattern, two in AR_PROVINCES:
        if re.search(r"\b(?:%s)\b" % pattern, t, re.I):
            return "ar-%s%s" % (code, ("-sen" if senate else "-dip") if two else "")
    if re.search(r"argentin|agentin|argetin|de la naci[oó]n|congreso nacional", t, re.I):
        if senate:
            return "ar-sen"
        return "ar-dip" if re.search(r"diputad", t, re.I) else "ar"
    return None


US_STATES = (("al", "alabama"), ("ak", "alaska"), ("az", "arizona"), ("ar", "arkansas"), ("ca", "california"),
             ("co", "colorado"), ("ct", "connecticut"), ("de", "delaware"), ("fl", "florida"), ("ga", "georgia"),
             ("hi", "hawaii"), ("id", "idaho"), ("il", "illinois"), ("in", "indiana"), ("ia", "iowa"),
             ("ks", "kansas"), ("ky", "kentucky"), ("la", "louisiana"), ("me", "maine"), ("md", "maryland"),
             ("ma", "massachusetts"), ("mi", "michigan"), ("mn", "minnesota"), ("ms", "mississippi"),
             ("mo", "missouri"), ("mt", "montana"), ("ne", "nebraska"), ("nv", "nevada"), ("nh", "new hampshire"),
             ("nj", "new jersey"), ("nm", "new mexico"), ("ny", "new york"), ("nc", "north carolina"),
             ("nd", "north dakota"), ("oh", "ohio"), ("ok", "oklahoma"), ("or", "oregon"), ("pa", "pennsylvania"),
             ("ri", "rhode island"), ("sc", "south carolina"), ("sd", "south dakota"), ("tn", "tennessee"),
             ("tx", "texas"), ("ut", "utah"), ("vt", "vermont"), ("va", "virginia"), ("wa", "washington"),
             ("wv", "west virginia"), ("wi", "wisconsin"), ("wy", "wyoming"),
             ("dc", r"d\.?c\.? council|council of the district of columbia|district of columbia"),
             ("pr", r"puerto rico"), ("gu", r"guam"), ("vi", r"(?:us |u\.s\. )?virgin islands"),
             ("as", r"american samoa"), ("mp", r"northern mariana(?:s| islands)?|\bcnmi\b"))
US_ONE_HOUSE = {"ne", "dc", "gu", "vi"}
US_ASSEMBLY = {"ca", "nv", "ny", "wi", "nj"}
US_CUE = r"\b(state senate|state house|senate|house|assembly|legislature|general assembly|delegates?|council|" \
         r"assemblymember|state senator|state representative|senado|senador|senadora|c[aá]mara)\b"


def us_chamber(text):
    """The US state or territorial chamber a message names with a legislative word ("Michigan House", "Georgia
    State Senate", "Guam Legislature") -> 'us-mi-house', 'us-ga-sen', 'us-gu', or None."""
    t = text or ""
    cue = re.search(US_CUE, t, re.I)
    if not cue and not re.search(r"\b(?:sub)?committee\b", t, re.I):
        return None
    for code, pattern in US_STATES:
        if code == "va" and re.search(r"west virginia", t, re.I):
            continue
        if code == "wa" and re.search(r"washington,? d\.?c|district of columbia", t, re.I):
            continue
        # "the Maine Judiciary committee": a joint committee's state, named just before it
        if re.search(r"\b(?:%s)\b" % pattern if cue else r"\b(?:the|in|at) (?:%s)\b[^.]{0,120}\b(?:sub)?committee\b" % pattern, t, re.I):
            if code in US_ONE_HOUSE:
                return "us-" + code
            if re.search(r"\bsenad|\bsenate|\bsenator|\bsen\.", t, re.I):
                return "us-%s-sen" % code
            return "us-%s-%s" % (code, "asm" if code in US_ASSEMBLY and re.search(r"assembl", t, re.I) else "house")
    return None


def named_country(text):
    t = text or ""
    other = next((cc for cc, pattern in NAMED if re.search(pattern, t, re.I)), None)
    us = us_chamber(t)
    # "the Maine House of Representatives" is a state's house, not Canberra's: "au" from those words alone yields
    federal_au = other == "au" and re.search(r"\b(australia|australian|canberra|parlview|senate estimates)\b", t, re.I)
    if us and (other in (None, "us", "mx", "ca-bc", "es-vc") or (other == "au" and not federal_au)
               or re.search(r"\bstate (senate|house|legislature)\b", t, re.I)):
        return us
    ar = ar_chamber(t)
    # an Argentine province's name alone ("Córdoba", "La Rioja") yields to another parliament's name, unless
    # the message says it is Argentine ("Legislatura", "provincia", "Argentina")
    # "Congreso Nacional" is Honduras's, Chile's and Paraguay's too: with no word of Argentina it yields to theirs
    if ar and (other in (None, "ar") or re.search(AR_CUE, t, re.I)
               or other == "es" and re.search(r"congreso nacional", t, re.I)):
        return ar
    return other


def people(conn, cc):
    """Members of a parliament with a file route, shaped like tools/live_clip.members()."""
    if conn is None:
        return []
    try:
        if cc == "ca":
            latest = conn.execute("SELECT max(last_seen) FROM ca_members").fetchone()[0]
            rows = [(r[0], r[1], r[2] or "", r[3] or "", "Commons") for r in conn.execute(
                "SELECT person_id, name, party, constituency FROM ca_members WHERE last_seen >= ?",
                (latest,)).fetchall()]
            latest = conn.execute("SELECT max(last_seen) FROM ca_senators").fetchone()[0]
            # "Housakos, Leo" in the store
            rows += [(r[0], " ".join(reversed([x.strip() for x in r[1].split(",", 1)])), r[2] or "", r[3] or "", "Senate")
                     for r in conn.execute(
                "SELECT person_id, name, affiliation, province FROM ca_senators WHERE last_seen >= ?",
                (latest,)).fetchall()]
        elif cc == "au":
            rows = [(r[0], r[1], r[2] or "", r[3] or "", "House of Representatives" if r[4] == "house" else "Senate")
                    for r in conn.execute("SELECT person_id, name, party, electorate, house FROM au_members "
                                          "WHERE current = 1").fetchall()]
        elif cc == "us":
            latest = conn.execute("SELECT max(last_seen) FROM us_members").fetchone()[0]
            rows = [(r[0], r[1], r[2] or "", r[3] or "", "House" if r[4] == "house" else "Senate") for r in
                    conn.execute("SELECT bioguide, name, party, state, chamber FROM us_members WHERE last_seen >= ?",
                                 (latest,)).fetchall()]
        elif cc == "nl":
            rows = [(r[0], r[1], r[2] or "", "", "Tweede Kamer") for r in conn.execute(
                "SELECT persoon_id, name, fractie, '' FROM nl_members").fetchall()]
        else:
            return []
    except Exception:                                       # noqa: BLE001 - a store without the table
        return []
    return [{"id": r[0], "name": r[1], "party": r[2], "seat": r[3], "house": r[4], "x": ""} for r in rows]


def speech(conn, cc, member, first, last):
    """The member's speech in the store between two dates, longest first:
    {"text", "link", "date", "time"} or None."""
    if conn is None or not member or not member.get("id"):
        return None
    try:
        if cc == "ca":
            rows = conn.execute(
                "SELECT speech_id, sitting_key, date, time, text FROM ca_speeches WHERE person_id = ? "
                "AND date BETWEEN ? AND ? ORDER BY length(text) DESC", (str(member["id"]), first.isoformat(),
                                                                       last.isoformat())).fetchall()
            if not rows:
                return None
            sid, key, date, time, text = rows[0]
            link = ""
            m = re.match(r"(\d+-\d+)-(\d+)$", key or "")
            if m:
                link = ("https://www.ourcommons.ca/documentviewer/en/%s/house/sitting-%s/hansard#Int-%s"
                        % (m.group(1), m.group(2), sid))
            return {"text": text or "", "link": link, "date": date, "time": time or ""}
        if cc == "nl":
            rows = conn.execute(
                "SELECT text, url, date FROM nl_speeches WHERE person_id = ? AND date BETWEEN ? AND ? "
                "ORDER BY length(text) DESC", (str(member["id"]), first.isoformat(), last.isoformat())).fetchall()
            if rows:
                return {"text": rows[0][0] or "", "link": rows[0][1] or "", "date": rows[0][2], "time": ""}
    except Exception:                                       # noqa: BLE001
        return None
    return None


def settings(cc, entry):
    """The render settings for a parliament from its clip-sources.yaml entry."""
    edits = entry.get("edits") or "full"
    return {"edits": edits if edits in ("full", "trim-only", "playback") else "trim-only",
            "credit": entry.get("credit") or "",
            "post_credit": " ".join(str(entry.get("post_credit") or entry.get("credit") or "").split()),
            "logo": bool(entry.get("logo", edits == "full")),
            "crop": entry.get("crop", True) is not False,
            # the source's own mark, kept on screen in the narrow shapes ([x, y, w, h] on 1920x1080)
            "keep_mark": list(entry["keep_mark"]) if entry.get("keep_mark") else None,
            # language: null in the entry means detect it (the Senedd: Welsh or English)
            # the chamber's languages: a code, or a list Whisper chooses among (never one outside it); the
            # captions' language ("en" for the European Parliament and the UN: other languages translated)
            "posts": "plain", "whisper_model": "small" if (entry.get("language", "en") != "en"
                                                           or entry.get("captions") not in (None, "en")) else "small.en",
            "language": entry.get("language", "en"),
            "captions": entry.get("captions"),
            # whose style the clip wears (src/socialcut.BRANDS): HazteOir for Spain, CitizenGO elsewhere
            "brand": entry.get("brand") or "citizengo",
            # the source's own burned-in graphics to blur in the social shapes ([[x, y, w, h], ...] on
            # 1920x1080), as Ireland's are: Murcia's live subtitles under our captions
            "blur": [list(r) for r in entry["blur"]] if entry.get("blur") else None,
            # the chamber's own end card, an image a shape, added after the speech (Scotland's terms)
            "end_card": _end_card(entry.get("end_card"))}


def _end_card(spec):
    """clip-sources.yaml `end_card: {seconds, colour, images: {shape: path}}` -> the render's card, or None
    (`end_card: required` alone, or a card naming no images, adds nothing)."""
    if not isinstance(spec, dict) or not spec.get("images"):
        return None
    images = dict(spec["images"])
    images.setdefault("portrait", images.get("square"))         # 4:5 takes the square card, padded
    return {"seconds": float(spec.get("seconds") or 3.0), "colour": spec.get("colour") or "#000000",
            "images": {k: v for k, v in images.items() if v}}


def brand_asked(text):
    """'in CitizenGO style' -> 'citizengo'; 'HazteOir style' -> 'hazteoir'; else None."""
    t = (text or "").lower()
    if re.search(r"\bcitizen\s?go\b[^.]{0,20}\b(style|brand|logo|branding)\b|\bin citizen\s?go\b|\bas citizen\s?go\b", t):
        return "citizengo"
    if re.search(r"\bhazte\s?o[ií]r\b[^.]{0,20}\b(style|brand|logo|branding)\b|\bin hazte\s?o[ií]r\b", t):
        return "hazteoir"
    return None


LANGUAGE_NAMES = {"english": "en", "welsh": "cy", "irish": "ga", "gaelic": "gd", "french": "fr", "german": "de",
                  "spanish": "es", "italian": "it", "portuguese": "pt", "polish": "pl", "dutch": "nl",
                  "hungarian": "hu", "croatian": "hr", "slovak": "sk", "catalan": "ca", "basque": "eu",
                  "galician": "gl", "arabic": "ar", "russian": "ru", "chinese": "zh"}


def captions_asked(text):
    """"captions in French" -> "fr", else None."""
    m = re.search(r"\b(?:captions?|subtitles?|subs)\s+in\s+([A-Za-z]+)", text or "", re.I)
    return LANGUAGE_NAMES.get(m.group(1).lower()) if m else None


def with_brand(req, text):
    """The brand asked for in the message, over the chamber's own; and the captions' language, if asked
    ("captions in French"), over the chamber's default."""
    asked = brand_asked(text)
    if req is not None and asked and isinstance(req.get("settings"), dict):
        req["settings"]["brand"] = asked
    lang = captions_asked(text)
    if req is not None and lang and isinstance(req.get("settings"), dict):
        req["settings"]["captions"] = lang
        if req["settings"].get("whisper_model") == "small.en" and lang != "en":
            req["settings"]["whisper_model"] = "small"
    return req


def request(tag, conn, today=None, find_member=None, src=None):
    """A James Bot tag with an attached video -> the request cut_request takes,
    with `found`. Raises ValueError with the reason staff see."""
    from src import clip_describe as cd
    from src import slack_clips as slc
    today = today or datetime.date.today()
    find_member = find_member or cd.find_member
    paths = video_files(tag)
    if not paths:
        raise ValueError(tag.get("file_error") or "I couldn't open the video you attached: send it as an MP4.")
    text = tag.get("text") or ""
    src = sources() if src is None else src
    cc = named_country(text)
    member = None
    if cc is None:
        for c in ("ca", "nl", "au", "us"):
            got = find_member(text, people(conn, c))
            if got:
                cc, member = c, got
                break
    if cc is None:
        raise ValueError("Which parliament is it from? Say so in the message (\"Canada\", \"the Netherlands\") "
                         "with whose speech it is.")
    entry = src.get(cc) or {}
    status = entry.get("status") or "not-built"
    if status not in CUTTABLE:
        raise ValueError(WHY.get(status, WHY["not-built"]) % NAMES.get(cc, cc.upper()))
    source_link = ""
    if entry.get("source_url"):                             # the EP: a part must cite the whole item's link
        got = re.search(entry["source_url"], text)
        if not got:
            raise ValueError(entry.get("source_url_ask") or "Send the link to the full video with the file.")
        source_link = got.group(0).rstrip(">|.,)")
    if member is None:
        member = find_member(text, people(conn, cc))
    first, last = cd.when(text, today)
    found_speech = speech(conn, cc, member, first, last) if member else None
    rest = text
    for pattern, _key in cd.SHAPE_WORDS:                    # "9:16" is a shape, not a time
        rest = re.sub(pattern, " ", rest, flags=re.I)
    times = slc._TIME.findall(rest)                         # "from 3:10 to 4:25": into the file
    name = (member or {}).get("name") or ""
    req = {"kind": "file", "country": cc, "path": paths[0], "paths": paths, "name": name, "member": member,
           "topics": cd.topic_words(text, member) if member else cd.topic_words(text),
           "whole": cd.whole(text), "shapes": cd.shapes(text), "clean": cd.clean(text),
           "settings": settings(cc, entry), "link": source_link or (found_speech or {}).get("link") or "",
           "date": (found_speech or {}).get("date") or (first.isoformat() if first == last else "")}
    if len(times) >= 2:
        req["start_in"], req["end_in"] = times[0], times[1]
    if found_speech and found_speech.get("text"):
        req["speech_text"] = found_speech["text"]
    bits = [name or "the speech", "from the file you sent"]
    if found_speech:
        bits.append("matched to %s's record of %s" % (NAMES.get(cc, cc), found_speech.get("date")))
    req["found"] = " ".join(bits) + " (%s)" % NAMES.get(cc, cc) + warned(terms_warning(entry))
    if cc == "us" and member:
        member["party"] = PARTY_US.get(member.get("party"), member.get("party"))
    return with_brand(req, tag.get("text"))


PARTY_US = {"D": "Democratic", "R": "Republican", "I": "Independent"}   # "Democratic Representative ..."


def us_floor(tag, conn, today=None, find_member=None, src=None, find_speech=None, days=7):
    """A request in words for a US House member's floor speech, cut from HouseLive
    (src/us_houselive.py) -> the request, or None when the message isn't about
    Congress. A senator: ValueError (the Senate's video refuses us; send the file)."""
    from src import clip_describe as cd
    from src import us_houselive as hl
    text = tag.get("text") or ""
    if named_country(text) != "us":
        return None
    today = today or datetime.date.today()
    find_member = find_member or cd.find_member
    member = find_member(text, people(conn, "us"))
    if not member:
        raise ValueError("Whose speech? Name the member of Congress (\"clip Steny Hoyer on 2 December\").")
    if member.get("house") == "Senate":
        raise ValueError("The Senate's floor video can't be fetched from here (senate.gov refuses us). Download "
                         "%s's speech from the Senate's floor video and attach it to your message, saying "
                         "\"Senate\"." % member["name"])
    src = sources() if src is None else src
    first, last = cd.when(text, today)
    find_speech = find_speech or hl.find_speech
    got, day = None, last
    while day >= max(first, last - datetime.timedelta(days=days)):
        got = find_speech(day, member["name"])
        if got and got.get("turns"):
            break
        got = None
        day -= datetime.timedelta(days=1)
    if not got:
        raise ValueError("I couldn't find %s speaking on the House floor %s. Give the day (\"on 2 December\"), "
                         "or attach the video." % (member["name"], "that day" if first == last
                                                  else "in the last week"))
    member = dict(member, party=PARTY_US.get(member.get("party"), member.get("party")))
    req = {"kind": "us-house", "country": "us", "name": member["name"], "member": member,
           "hls": got["hls"], "start_s": got["start"], "end_s": got["end"], "speech_text": got.get("text") or "",
           "topics": cd.topic_words(text, member), "whole": cd.whole(text), "shapes": cd.shapes(text),
           "clean": cd.clean(text), "settings": settings("us", src.get("us") or {}), "link": got["page"],
           "date": day.isoformat()}
    req["found"] = "%s on the House floor, %s (HouseLive)" % (member["name"], day.strftime("%-d %B %Y"))
    return req


def ca_floor(tag, conn, today=None, find_member=None, src=None, get=None, window=None):
    """A request in words for a Canadian MP's or senator's floor speech, cut from ParlVU or SenVU
    (src/ca_parlvu.py, under Chris's robots override of 3 and 4 December 2026) -> the request, or
    None when the message isn't about Canada."""
    from src import clip_describe as cd
    from src import ca_parlvu as pv
    text = tag.get("text") or ""
    if named_country(text) != "ca":
        return None
    today = today or datetime.date.today()
    find_member = find_member or cd.find_member
    member = find_member(text, people(conn, "ca"))
    if not member:
        raise ValueError("Whose speech? Name the MP or senator (\"clip Leslyn Lewis on 30 November, Canada\").")
    house = member.get("house") or "Commons"
    first, last = cd.when(text, today)
    from src import ca_committee_clips as cc
    asked, acronyms = cc.wanted(text)
    if asked:
        return _ca_committee(text, conn, member, first, last, acronyms, src, get or pv.GET)
    where = ("AND (chamber IS NULL OR chamber = '' OR (chamber = 'commons' AND forum = 'floor'))" if house == "Commons"
             else "AND chamber = 'senate' AND forum = 'floor'")
    rows = conn.execute("SELECT speech_id, sitting_key, date, time, text FROM ca_speeches WHERE person_id = ? "
                        "AND date BETWEEN ? AND ? AND time IS NOT NULL AND time != '' %s "
                        "ORDER BY length(text) DESC" % where,
                        (str(member["id"]), first.isoformat(), last.isoformat())).fetchall()
    if not rows and cc.speeches(conn, member, first, last):     # not on the floor that day: in a committee
        return _ca_committee(text, conn, member, first, last, set(), src, get or pv.GET)
    if not rows:
        raise ValueError("I couldn't find %s speaking in the %s %s in Hansard yet. Give the day (\"on 30 November\"), "
                         "or attach the video." % (member["name"], "House" if house == "Commons" else "Senate",
                                                    "that day" if first == last else "lately"))
    sid, key, date, hhmm, said = rows[0]
    day = datetime.date.fromisoformat(date)
    window = window or pv.speech_window
    try:
        got = window(day, hhmm, len((said or "").split()), get or pv.GET, house)
    except pv.Refused as exc:
        raise ValueError("%s, so I've stopped: attach the video instead." % exc)
    if not got:
        raise ValueError("ParlVU has no recording of the %s sitting of %s yet. Attach the video instead."
                         % ("House" if house == "Commons" else "Senate", day.strftime("%-d %B")))
    link = ""
    m = re.match(r"(\d+-\d+)-(\d+)$", key or "")
    if m and house == "Commons":
        link = ("https://www.ourcommons.ca/documentviewer/en/%s/house/sitting-%s/hansard#Int-%s"
                % (m.group(1), m.group(2), sid))
    req = {"kind": "ca-parlvu", "country": "ca", "house": house, "name": member["name"], "member": member,
           "hls": got["hls"], "start_s": got["start_s"], "end_s": got["end_s"], "speech_text": said or "",
           "topics": cd.topic_words(text, member), "whole": cd.whole(text), "shapes": cd.shapes(text),
           "clean": cd.clean(text), "settings": settings("ca", (src if src is not None else sources()).get("ca") or {}),
           "link": link or got["page"], "date": date}
    req["found"] = "%s in the %s, %s (%s)" % (member["name"], "House of Commons" if house == "Commons" else "Senate",
                                             day.strftime("%-d %B %Y"), "ParlVU" if house == "Commons" else "SenVU")
    return req


def _ca_committee(text, conn, member, first, last, acronyms, src, get, page=None):
    """A Canadian MP's or senator's committee speech (src/ca_committee_clips.py) -> the request."""
    from src import ca_committee_clips as cc
    from src import ca_parlvu as pv
    from src import clip_describe as cd
    rows = cc.speeches(conn, member, first, last, acronyms)
    if not rows:
        raise ValueError("I couldn't find %s speaking in %s %s. The evidence takes a week or two to appear: give the day "
                         "(\"on 19 November\"), or attach the video." % (
                             member["name"], "that committee" if acronyms else "a committee",
                             "on %s" % first.strftime("%-d %B") if first == last else "lately"))
    topics = [t for t in cd.topic_words(text, member) if t not in cc.IGNORED and not any(
        t in cc.NAMES[a].split() or t == a.lower() for a in acronyms)]
    row = cc.pick(rows, topics)
    day = datetime.date.fromisoformat(row["date"])
    link, before = cc.evidence(conn, row["key"]), None
    if row["house"] == "Senate":
        if page is None:
            from src import http
            page = lambda u: http.HttpClient(raw_dir=os.path.join(ROOT, "data", "raw")).get_text(
                u, "clips", "ca-senate-" + row["key"], archive=False)
        before = cc.spoken_before(row, page(link)) if link else None
        if before is None:
            raise ValueError("The Senate's transcript of that meeting didn't say where %s speaks. Attach the video instead."
                             % member["name"])
    try:
        got = pv.committee_window(day, row["acronym"], row["number"], row["time"], len(row["text"].split()), get,
                                  row["house"], spoken_before=before)
    except pv.Refused as exc:
        raise ValueError("%s, so I've stopped: attach the video instead." % exc)
    where = cc.title(row["acronym"], row["house"])
    if not got:
        raise ValueError("%s has no video of the %s meeting of %s: it may have been heard in public without cameras. "
                         "Attach the video instead." % ("SenVU" if row["house"] == "Senate" else "ParlVU", where,
                                                        day.strftime("%-d %B")))
    req = {"kind": "ca-parlvu", "country": "ca", "house": row["house"], "name": member["name"], "member": member,
           "hls": got["hls"], "start_s": got["start_s"], "end_s": got["end_s"], "speech_text": row["text"],
           "topics": topics, "whole": cd.whole(text), "shapes": cd.shapes(text), "clean": cd.clean(text),
           "settings": settings("ca", (src if src is not None else sources()).get("ca") or {}),
           "link": link or got["page"], "date": row["date"]}
    req["found"] = "%s at the %s, %s (%s)" % (member["name"], where, day.strftime("%-d %B %Y"),
                                             "ParlVU" if row["house"] == "Commons" else "SenVU")
    return req


def _speaker_people(conn, table, days=120):
    """Speakers in a speech table as members: Mexico's store names its deputies as printed."""
    rows = conn.execute("SELECT speaker, max(party) FROM %s WHERE role = 'member' AND date >= date('now', ?) "
                        "GROUP BY speaker" % table, ("-%d days" % days,)).fetchall()
    return [{"id": r[0], "name": r[0], "party": r[1] or "", "seat": "", "house": "", "x": ""} for r in rows if r[0]]


def mx_sen_floor(tag, conn, today=None, src=None, get=None, heard_words=None, ask=None):
    """A senator's speech in Mexico's Senado by name and day: the session's video on the Canal del Congreso
    (src/mx_canal.py), heard on the Mini on first request (src/heard.py) and read for the chair's "tiene el uso
    de la palabra la senadora ..." -> the request, or raises heard.Queued while the session is being heard;
    None when the message is not about the Senado."""
    from src import clip_describe as cd
    from src import es_youtube as yt
    from src import heard
    from src import mx_canal as mxc
    text = tag.get("text") or ""
    if named_country(text) != "mx" or not re.search(r"\b(senad[oa]s?|senate|senators?)\b", text, re.I) \
            or not re.search(r"\bclip\b", text, re.I) or yt.linked_quietly(text):
        return None
    today = today or datetime.date.today()
    name = _asked_name(text)
    if not name:
        raise ValueError("Whose speech? Name the senator (\"clip Lilly Téllez in the Mexican Senate on 2 December\").")
    first, last = cd.when(text, today)
    if first != last:
        raise ValueError("Which day? Give the session's date (\"clip %s in the Mexican Senate on 2 December\")." % name)
    try:
        ses = mxc.session(last, get or mxc._get, chamber="Senado")
    except (OSError, ValueError) as e:
        raise ValueError("The Canal del Congreso didn't answer (%s)." % e)
    if not ses:
        raise ValueError("The Canal del Congreso has no video of the Senado's session of %s."
                         % last.strftime("%-d %B"))
    mp4 = mxc.stream(ses["id"])
    k = "mx-sen-%s" % last.isoformat()
    words = (heard_words or heard.words)(k)
    if words is None:
        (ask or heard.ask)(k, {"url": mp4, "lang": "es"}, "the Senado's session of %s" % last.strftime("%-d %B"),
                           tag=tag, seconds=ses["duration"] or None)
    got = sorted(set(yt.turns(words, name, after=True)) | set(yt.turns(words, name)))
    if not got:
        raise ValueError("I couldn't hear %s given the floor in the Senado's session of %s. Send the times instead "
                         "(\"from 1:02:10 to 1:05:00\")." % (name, last.strftime("%-d %B")))
    lo, hi = max(got, key=lambda t: t[1] - t[0])
    hi = min(hi, lo + mxc.CAP)
    cfg = (src if src is not None else sources()).get("mx") or {}
    member = {"id": "", "name": name, "party": "", "seat": "", "house": "Senado de la República", "x": ""}
    clock = lambda s: "%d:%02d:%02d" % (int(s) // 3600, int(s) % 3600 // 60, int(s) % 60)
    req = {"kind": "isilive", "country": "mx", "name": name, "member": member,
           "source": {"mp4": mp4}, "from_s": lo, "to_s": hi, "start_s": 0.0, "end_s": 0.0,
           "topics": cd.topic_words(text), "shapes": cd.shapes(text), "whole": cd.whole(text), "clean": cd.clean(text),
           "settings": settings("mx", cfg), "link": mp4, "date": last.isoformat()}
    req["found"] = "%s in the Senado de la República, %s (Canal del Congreso), %s to %s into the session%s" % (
        name, last.strftime("%-d %B %Y"), clock(lo), clock(hi),
        " (%d turns: the longest)" % len(got) if len(got) > 1 else "")
    return req


def mx_floor(tag, conn, today=None, find_member=None, src=None, get=None, place=None):
    """A request in words for a Mexican deputy's speech, cut from the Canal del Congreso's video of
    the session (src/mx_canal.py) -> the request, or None when the message isn't about Mexico."""
    from src import clip_describe as cd
    from src import mx_canal as mxc
    text = tag.get("text") or ""
    if named_country(text) != "mx":
        return None
    from src import mx_canal_committees as mk
    if mk.asked(text):
        return None                     # a committee: heard on the Mini (us_heard_floor, 20 December 2026)
    today = today or datetime.date.today()
    member = (find_member or cd.find_member)(text, _speaker_people(conn, "mx_speeches"))
    if not member:
        raise ValueError("Whose speech? Name the deputy (\"clip Laura Hernández García on 19 November, Mexico\").")
    first, last = cd.when(text, today)
    rows = conn.execute("SELECT speech_id, date, text, url FROM mx_speeches WHERE speaker = ? AND date BETWEEN ? AND ? "
                        "ORDER BY length(text) DESC", (member["name"], first.isoformat(), last.isoformat())).fetchall()
    if not rows:
        raise ValueError("I couldn't find %s speaking in the Cámara's record %s. Give the day (\"on 19 November\")."
                         % (member["name"], "that day" if first == last else "lately"))
    sid, date, said, url = rows[0]
    day = datetime.date.fromisoformat(date)
    ses = mxc.session(day, get or mxc._get)
    if not ses:
        raise ValueError("The Canal del Congreso has no video of the Cámara's session of %s yet."
                         % day.strftime("%-d %B"))
    frac = (place or mxc.place)(day, int(sid.rsplit("#", 1)[1]), said)
    if frac is None:
        raise ValueError("I couldn't place that speech in the session's record, so I can't find it in the video. "
                         "Attach the video instead.")
    member = dict(member, house="Cámara de Diputados")
    req = {"kind": "mx-canal", "country": "mx", "name": member["name"], "member": member, "video_id": ses["id"],
           "estimate": frac * ses["duration"], "speech_text": said or "", "must_find": True,
           "start_s": 0.0, "end_s": min(len((said or "").split()) / 2.5 + 60, mxc.CAP),
           "topics": cd.topic_words(text, member), "whole": cd.whole(text), "shapes": cd.shapes(text),
           "clean": cd.clean(text), "settings": settings("mx", (src if src is not None else sources()).get("mx") or {}),
           "link": url or "", "date": date}
    req["found"] = "%s in the Cámara de Diputados, %s (Canal del Congreso)" % (member["name"], day.strftime("%-d %B %Y"))
    return req


def pl_floor(tag, conn, today=None, find_member=None, src=None, get=None):
    """A request in words for a Polish MP's speech in the Sejm, fetched to the second from the Sejm's
    own timings (src/pl_sejm_video.py) -> the request, or None when the message isn't about Poland."""
    from src import clip_describe as cd
    from src import pl_sejm_video as sv
    text = tag.get("text") or ""
    if named_country(text) != "pl":
        return None
    from src import pl_sejm_committees as pk
    if pk.asked(text):
        return None                     # a committee: heard on the Mini (us_heard_floor, 20 December 2026)
    today = today or datetime.date.today()
    people_pl = [{"id": r[0], "name": r[1], "party": r[2] or "", "seat": r[3] or "", "house": "Sejm", "x": ""}
                 for r in conn.execute("SELECT mp_key, name, club, district FROM pl_members WHERE active = 1").fetchall()]
    member = (find_member or cd.find_member)(text, people_pl)
    if not member:
        raise ValueError("Whose speech? Name the MP (\"clip Łukasz Mejza on 19 November, Sejm\").")
    first, last = cd.when(text, today)
    rows = conn.execute("SELECT speech_id, doc_id, date, text FROM pl_speeches WHERE person_id = ? AND date BETWEEN ? AND ? "
                        "ORDER BY length(text) DESC", (member["id"], first.isoformat(), last.isoformat())).fetchall()
    if not rows:
        raise ValueError("I couldn't find %s speaking in the Sejm's record %s. Give the day (\"on 19 November\")."
                         % (member["name"], "that day" if first == last else "lately"))
    written = 0
    for sid, doc, date, said in rows:                       # the longest first; a written statement has no video
        day = datetime.date.fromisoformat(date)
        st = sv.statement(doc.split("/")[0], day, int(sid.rsplit("#", 1)[1]), get or sv._get)
        if st and st.get("unspoken"):
            written += 1
            continue
        break
    else:
        raise ValueError("%s's %s handed in to the Sejm's record in writing, not spoken, so there is no video."
                         % (member["name"], "statement that day was" if written == 1 else "statements then were"))
    tr = sv.transmission(day, st["start"], get or sv._get) if st else None
    if not st or not tr:
        raise ValueError("The Sejm hasn't published the video timings for that speech yet.")
    link, player = tr
    req = {"kind": "pl-sejm", "country": "pl", "name": member["name"], "member": member,
           "hls": sv.window_url(link, st["start"], st["end"]), "start_s": 0.0,
           "end_s": (st["end"] - st["start"]).total_seconds() + 2 * sv.MARGIN, "speech_text": said or "",
           "topics": cd.topic_words(text, member), "whole": cd.whole(text), "shapes": cd.shapes(text),
           "clean": cd.clean(text), "settings": settings("pl", (src if src is not None else sources()).get("pl") or {}),
           "link": player, "date": date}
    req["found"] = "%s in the Sejm, %s, %s to %s" % (member["name"], day.strftime("%-d %B %Y"),
                                                     st["start"].strftime("%H:%M:%S"), st["end"].strftime("%H:%M:%S"))
    return req


def _asked_name(text):
    t = re.sub(r"<@[^>]+>", " ", text or "")
    t = re.sub(r"\b(clip\s+(?:of\s+)?)(?:senator|sen\.|representative|rep\.|delegate|del\.|assemblymember|"
               r"assembly(?:wo)?man|councilmember|senadora?|representante|deputad[oa]|diputad[oa]|d[ée]put[ée]e?|"
               r"dep\.|dip\.|legislador[a]?|asamble[ií]sta|congresista)\s+", r"\1", t, flags=re.I)
    # initials too: "D.J. Johnson", "John Q. Smith"
    m = re.search(r"\bclip\s+(?:of\s+)?((?:[A-ZÀ-Þ][\w'’\-]+|(?:[A-Z]\.\s?)+(?=\s?[A-ZÀ-Þ])|(?:van|der|den|de|ten|ter|het)\b)"
                  r"(?:\s*(?<=[\s.])(?:[A-ZÀ-Þ][\w'’\-]+|(?:[A-Z]\.\s?)+(?=\s?[A-ZÀ-Þ])|(?:van|der|den|de|ten|ter|het)\b))*)", t)
    if not m:
        return ""
    words = m.group(1).split()
    while words and words[0].lower().rstrip(".") in ("senator", "sen", "representative", "rep", "delegate", "del",
                                                     "assemblymember", "assemblyman", "assemblywoman",
                                                     "councilmember", "senador", "senadora", "representante",
                                                     "deputado", "deputada", "diputado", "diputada", "député", "députée",
                                                     "dep", "dip", "legislador", "legisladora", "asambleísta", "congresista"):
        words.pop(0)
    while words and words[-1].lower() in ("van", "de", "der", "den", "ten", "ter", "het", "eerste", "kamer"):
        words.pop()
    return " ".join(w for w in words if w.lower() not in ("eerste", "kamer"))


def nl_dd_floor(tag, conn, today=None, src=None, find=None):
    """A Tweede Kamer member's turn by name and day, in the plenary or a committee room, cut from Debat Direct's own
    recording of the room (src/nl_debatdirect.py, 20 December 2026) -> the request, or None when the message isn't
    about the Tweede Kamer or Debat Direct doesn't have the member that day (Debat Indirect's YouTube relay is
    then tried, as before)."""
    from src import clip_describe as cd
    from src import nl_debatdirect as nd
    text = tag.get("text") or ""
    if named_country(text) != "nl" or not re.search(r"\bclip\b", text, re.I) or re.search(ELSEWHERE, text, re.I):
        return None
    name = _asked_name(text)
    if not name or name.lower() in ("tweede", "dutch", "the"):
        return None
    first, last = cd.when(text, today or datetime.date.today())
    if first != last:
        return None
    room = bool(re.search(r"\b(committee|commissie\w*|commissiedebat|rondetafelgesprek|hearing)\b", text, re.I))
    try:
        got = (find or nd.find)(last, name, committees_first=room)
    except (OSError, ValueError) as e:
        raise ValueError("Debat Direct didn't answer for %s (%s)." % (last.strftime("%-d %B"), e))
    if not got:
        return None
    best = max(got, key=lambda g: max((b - a).total_seconds() for a, b in g["turns"]))
    d, person = best["debate"], best["person"]
    a, b = max(best["turns"], key=lambda t: t[1] - t[0])
    win = nd.window(d, a, b)
    if not win:
        raise ValueError("Debat Direct has no recording of %s (%s) yet." % (d.get("name"), last.strftime("%-d %B")))
    url, lo, hi = win
    cfg = (src if src is not None else sources()).get("nl") or {}
    who = person.get("name") or name
    member = {"id": "", "name": who, "party": "", "seat": "", "house": "the Tweede Kamer", "x": ""}
    where = "plenary" if nd.plenary(d) else "%s, %s" % (d.get("debateType") or "committee", d.get("locationName"))
    n = sum(len(g["turns"]) for g in got)
    found = "%s in the Tweede Kamer (%s: %s), %s, %s to %s%s" % (
        who, where, d.get("name"), last.strftime("%-d %B %Y"), a.strftime("%H:%M:%S"), b.strftime("%H:%M:%S"),
        " (%d turns that day: the longest)" % n if n > 1 else "")
    req = {"kind": "nl-dd", "country": "nl", "name": who, "member": member, "source": {"mp4": url},
           "from_s": lo, "to_s": hi, "start_s": 0.0, "end_s": 0.0,
           "topics": cd.topic_words(text), "shapes": cd.shapes(text), "whole": cd.whole(text), "clean": cd.clean(text),
           "settings": settings("nl", cfg), "link": "https://debatdirect.tweedekamer.nl/%s/%s/%s/%s" % (
               last.isoformat(), (d.get("categoryIds") or ["overig"])[0], d.get("locationId"), d.get("slug")),
           "date": last.isoformat()}
    req["found"] = found + warned(terms_warning(cfg))
    return req


def nl_ek_floor(tag, conn, today=None, src=None, get=None, days=7):
    """A request in words for an Eerste Kamer member's speech, fetched as its own file
    (src/nl_ek_video.py) -> the request, or None when the message isn't about the Eerste Kamer."""
    from src import clip_describe as cd
    from src import nl_ek_video as ek
    text = tag.get("text") or ""
    if named_country(text) != "nl-ek":
        return None
    today = today or datetime.date.today()
    name = _asked_name(text)
    if not name:
        raise ValueError("Whose speech? Name the senator (\"clip Oplaat on 7 October 2025, Eerste Kamer\").")
    first, last = cd.when(text, today)
    day, got = last, []
    while day >= max(first, last - datetime.timedelta(days=days)):
        if day.weekday() == 1 or first == last:          # the Eerste Kamer sits on Tuesdays
            got = ek.speeches(day, name, get or ek._get)
            if got:
                break
        day -= datetime.timedelta(days=1)
    if not got:
        raise ValueError("I couldn't find %s's speech in the Eerste Kamer %s. Give the day (\"on 7 October\")."
                         % (name, "that day" if first == last else "lately"))
    turn = got[0]
    member = {"id": "", "name": name, "party": "", "seat": "", "house": "Eerste Kamer", "x": ""}
    req = {"kind": "nl-ek", "country": "nl-ek", "name": name, "member": member, "mp4": turn["mp4"],
           "start_s": 0.0, "end_s": 0.0, "topics": cd.topic_words(text), "whole": cd.whole(text),
           "shapes": cd.shapes(text), "clean": cd.clean(text),
           "settings": settings("nl-ek", (src if src is not None else sources()).get("nl-ek") or {}),
           "link": turn["page"], "date": day.isoformat()}
    req["found"] = "%s (%s, %s)" % (turn["title"] or name, day.strftime("%-d %B %Y"),
                                    "%d turns that day: the first" % len(got) if len(got) > 1 else "Eerste Kamer")
    return req


def es_floor(tag, conn, today=None, src=None, get=None, cache_dir=None):
    """A request in words for a speech in the Congreso de los Diputados: its own MP4 from the Congreso's
    open data (src/es_video.py) -> the request, or None when the message isn't about the Congreso."""
    from src import clip_describe as cd
    from src import es_video as ev
    text = tag.get("text") or ""
    if named_country(text) != "es":
        return None
    today = today or datetime.date.today()
    name = _asked_name(text)
    if not name:
        raise ValueError("Whose speech? Name the deputy (\"clip Blanca Armario on 24 February, Congreso\").")
    first, last = cd.when(text, today)
    rows = ev.congreso_index(cache_dir or os.path.join(ROOT, "data", "live"), get=get or ev._get, today=today)
    got = ev.congreso_speeches(rows, name, first, last)
    if not got:
        raise ValueError("I couldn't find %s speaking in the Congreso %s. Give the day (\"on 24 February\")."
                         % (name, "that day" if first == last else "lately"))
    turn = got[0]
    who, party = ev.speaker(turn["ORADOR"])
    member = {"id": "", "name": who, "party": party, "seat": "", "house": "Congreso", "x": ""}
    req = {"kind": "es-congreso", "country": "es", "name": who, "member": member,
           "mp4": turn["ENLACEDESCARGADIRECTA"], "start_s": 0.0, "end_s": 0.0, "topics": cd.topic_words(text),
           "whole": cd.whole(text), "shapes": cd.shapes(text), "clean": cd.clean(text),
           "settings": settings("es", (src if src is not None else sources()).get("es") or {}),
           "link": turn.get("ENLACEDIFERIDO") or ev.INDEX_PAGE, "date": turn["day"].isoformat()}
    # the aviso legal's credit names the day, in Spanish, on the picture and in the post alike
    fecha = ev.fecha(turn["day"])
    for key in ("credit", "post_credit"):
        req["settings"][key] = (req["settings"].get(key) or "").replace("{date}", fecha)
    req["found"] = "%s in the Congreso, %s, %s to %s (%s)" % (
        who, turn["day"].strftime("%-d %B %Y"), turn["INICIOINTERVENCION"], turn["FININTERVENCION"],
        " ".join((turn.get("OBJETOINICIATIVA") or turn.get("ORGANO") or "").split())[:120])
    return req


def es_cb_floor(tag, conn, today=None, src=None, get=None):
    """A request in words for a speech in the Parlamento de Cantabria: the speaker's stretch of the sitting's
    recording, by its own marks (src/es_video.py) -> the request, or None when not about Cantabria."""
    from src import clip_describe as cd
    from src import es_video as ev
    text = tag.get("text") or ""
    if named_country(text) != "es-cb":
        return None
    today = today or datetime.date.today()
    name = _asked_name(text)
    if not name:
        raise ValueError("Whose speech? Name the deputy (\"clip Leticia Díaz on 1 December, Cantabria\").")
    first, last = cd.when(text, today)
    if first != last:
        raise ValueError("Which day? Give the sitting's date (\"clip Leticia Díaz on 1 December, Cantabria\").")
    got = ev.cantabria_speeches(last, name, get or ev._get)
    if not got:
        raise ValueError("I couldn't find %s speaking in the Parlamento de Cantabria on %s."
                         % (name, last.strftime("%-d %B")))
    turn = got[0]
    member = {"id": "", "name": turn["name"], "party": turn["party"], "seat": "", "house": "Parlamento de Cantabria",
              "x": ""}
    end = turn["end"] or turn["at"] + 600
    req = {"kind": "es-cantabria", "country": "es-cb", "name": turn["name"], "member": member,
           "mp4": turn["mp4"], "from_s": max(0.0, turn["at"] - 5), "to_s": end + 3, "start_s": 0.0, "end_s": 0.0,
           "topics": cd.topic_words(text), "whole": cd.whole(text), "shapes": cd.shapes(text), "clean": cd.clean(text),
           "settings": settings("es-cb", (src if src is not None else sources()).get("es-cb") or {}),
           "link": turn["page"], "date": last.isoformat()}
    req["found"] = "%s in the Parlamento de Cantabria, %s, %d:%02d to %d:%02d into the recording%s" % (
        turn["name"], last.strftime("%-d %B %Y"), turn["at"] // 60, turn["at"] % 60, end // 60, end % 60,
        " (%d turns that day: the longest)" % len(got) if len(got) > 1 else "")
    return req


REGIONS = {"es-cl": "Cortes de Castilla y León", "es-ar": "Cortes de Aragón", "es-ri": "Parlamento de La Rioja",
           "es-an": "Parlamento de Andalucía", "es-cn": "Parlamento de Canarias",
           "es-as": "Junta General del Principado de Asturias", "es-vc": "Corts Valencianes"}


def _esr_party(conn, region, name):
    """A Spanish regional deputy's party from esr_members (tools/esr_members.py) when the source gives only
    the name: one confident match or "" (the plate then shows the name alone)."""
    from src import esr_members as esm
    return esm.party_of(conn, region, name) or ""


# Argentina's blocs as a plate shows them (ar_members.bloc, as the chamber prints it, sometimes with its accented
# letters lost: "UNIN POR LA PATRIA"); the most specific first. A bloc not here gives no party: name only.
AR_SHORT = (("la libertad avanza", "LLA"), ("por la patria", "UxP"), ("frente de izquierda", "FIT-U"),
            ("coalicion civica", "CC-ARI"), ("provincias unidas", "Provincias Unidas"), ("ucr", "UCR"),
            ("union civica radical", "UCR"), ("frente pro", "PRO"), ("pro", "PRO"), ("justicialista", "PJ"),
            ("innovacion federal", "Innovación Federal"), ("encuentro federal", "Encuentro Federal"))
AR_CHAMBER = {"ar-dip": "diputados", "ar-sen": "senado"}


def ar_short(bloc):
    from src import esr_members as esm
    f = " %s " % esm.fold(bloc)
    return next((short for key, short in AR_SHORT if " %s " % key in f), None)


def _ar_party(conn, cc, name):
    """An Argentine national legislator's bloc, short, from ar_members (the chambers' rosters), by the
    confident match of src/esr_members.match_party; '' with no one fit or no store."""
    from src import esr_members as esm
    if conn is None or not name or cc not in AR_CHAMBER:
        return ""
    try:
        got = conn.execute("SELECT name, bloc FROM ar_members WHERE chamber=? AND current=1",
                           (AR_CHAMBER[cc],)).fetchall()
    except Exception:                                       # noqa: BLE001  (a store without the table)
        return ""
    return esm.match_party([(esm.given_first(n), ar_short(b)) for n, b in got], name) or ""


def _ar_member(conn, chamber, name):
    """True when exactly one current member of the chamber fits the name (src/esr_members.match_party)."""
    from src import esr_members as esm
    if conn is None or not name:
        return False
    try:
        got = conn.execute("SELECT name FROM ar_members WHERE chamber=? AND current=1", (chamber,)).fetchall()
    except Exception:                                       # noqa: BLE001
        return False
    return esm.match_party([(esm.given_first(n), "x") for (n,) in got], name) == "x"


def _prov_ridings(conn, cc):
    """[(name, riding)] of a province's sitting members (prov_members), [] without the roster."""
    try:
        return conn.execute("SELECT name, riding FROM prov_members WHERE prov = ? AND sitting = 1 AND riding <> ''",
                            (cc.split("-", 1)[1],)).fetchall()
    except Exception:                                       # noqa: BLE001 - a store without the roster
        return []


def _au_ridings(cc, roster=None, day=None):
    """[(name, seat)] and {name: party} of a state Assembly's sitting members (src/au_qld.py: Queensland), the
    Assembly's of `day` (Victoria's changed with the 2026 election)."""
    from src import au_qld
    try:
        rows = roster() if roster else au_qld.roster(cc=cc, day=day)
    except OSError:
        return [], {}
    return [(n, seat) for n, seat, _p in rows], {n: p for n, _seat, p in rows}


def _au_fed_ridings(conn):
    """[(name, electorate)] and {name: party} of the House of Representatives' sitting members (au_members)."""
    try:
        rows = conn.execute("SELECT name, electorate, party FROM au_members WHERE current = 1 AND house = 'house'"
                            " AND electorate <> ''").fetchall()
    except Exception:                                       # noqa: BLE001 - a store without the roster
        return [], {}
    return [(n, e) for n, e, _p in rows], {n: p for n, _e, p in rows}


def _au_chamber(conn, name, text):
    """A federal member's chamber -> "au-sen" or "au-hor" (the message's "Senate" or the roster says which), or
    "au" when neither does (then the attached-file route answers)."""
    if re.search(r"\bsenat(e|or)\b", text or "", re.I):
        return "au-sen"
    if re.search(r"\b(house of representatives|house of reps|the house|member for)\b", text or "", re.I):
        return "au-hor"
    try:
        rows = conn.execute("SELECT name, house FROM au_members WHERE current = 1").fetchall()
    except Exception:                                       # noqa: BLE001
        return "au"
    house = esm_match(rows, name) if name else None
    return {"senate": "au-sen", "house": "au-hor"}.get(house, "au")


def esm_match(rows, name):
    """[(listed name, value)] and an asked name -> the one listed person's value, else None."""
    from src import esr_members as esm
    return esm.match_party(rows, name) if rows else None


def _yt_party(conn, cc, name):
    if cc == "au-sen":
        try:
            return esm_match(conn.execute("SELECT name, party FROM au_members WHERE current = 1 AND house = 'senate'")
                             .fetchall(), name)
        except Exception:                                   # noqa: BLE001 - a store without the roster
            return None
    if cc in ("ca-ab-com", "ca-ns-com", "ca-mb-com", "ca-pe-com"):    # a province's committee: its Assembly's roster
        cc = cc[:-4]
    if cc in ("ca-on", "ca-ab", "ca-mb", "ca-yt", "ca-nt", "ca-qc", "ca-ns", "ca-pe"):
        try:
            return esm_match(conn.execute("SELECT name, party FROM prov_members WHERE prov = ? AND sitting = 1",
                                          (cc.split("-", 1)[1],)).fetchall(), name)
        except Exception:                                   # noqa: BLE001 - a store without the roster
            return None
    if cc == "gb-nir":
        return _ni_party(conn, name)
    if cc in ("br", "br-senado", "br-com", "br-senado-com"):
        from src import latam_turns as lt
        return lt.party_of(lt.roster(conn, cc, None), name)
    if cc == "de":
        return _de_party(conn, name)
    if str(cc).startswith("us-"):
        return _us_state_party(conn, cc, name)
    return _ar_party(conn, cc, name) if str(cc).startswith("ar-") else _esr_party(conn, cc, name)


def _us_state_party(conn, cc, name):
    """A state legislator's party from the Open States roster (uss_people), when the name fits one person."""
    from src import esr_members as esm
    parts = cc.split("-")
    chamber = {"sen": "upper", "house": "lower", "asm": "lower"}.get(parts[2] if len(parts) > 2 else "", "legislature")
    try:
        got = conn.execute("SELECT name, party FROM uss_people WHERE state = ? AND chamber IN (?, 'legislature')",
                           (parts[1], chamber)).fetchall()
    except Exception:                                       # noqa: BLE001 - a store without the roster
        return None
    return esm.match_party(got, name) if got else None


def _ni_party(conn, name):
    """An MLA's party from ni_members ("Mr Andy Allen MBE", Ulster Unionist Party), when the name fits one."""
    from src import esr_members as esm
    try:
        got = conn.execute("SELECT display_name, party FROM ni_members").fetchall()
    except Exception:                                       # noqa: BLE001 - a store without the roster
        return None
    return esm.match_party(got, name) if got else None


def _de_party(conn, name):
    """A Bundestag member's Fraktion from de_members (abgeordnetenwatch), when the name fits one person."""
    from src import esr_members as esm
    try:
        got = conn.execute("SELECT name, party FROM de_members WHERE parliament_label = 'Bundestag'").fetchall()
    except Exception:                                       # noqa: BLE001 - a store without the roster
        return None
    party = esm.match_party(got, name) if got else None
    return party.replace("\u00ad", "") if party else None


def _de_names(conn):
    try:
        return [n for (n,) in conn.execute("SELECT name FROM de_members WHERE parliament_label = 'Bundestag'")]
    except Exception:                                       # noqa: BLE001 - a store without the roster
        return []


def warned(warning):
    """A warning put after a request's "found", which the reply ends with its own full stop: "... into the
    video. Warning: ... Check before posting." """
    return "." + warning.rstrip(".") if warning else ""


def terms_warning(entry):
    """The one-line warning for a chamber whose video terms ban political or advocacy use, or whose terms want
    an agreement we don't have (the entry's own `warning`), else ""."""
    if (entry or {}).get("warning"):
        return " Warning: %s" % " ".join(str(entry["warning"]).split())
    if (entry or {}).get("advocacy") != "banned":
        return ""
    return (" Warning: %s's video terms ban political or advocacy use (%s). Check before posting."
            % (entry.get("name") or "this chamber", entry.get("advocacy_quote") or "see its terms"))


def us_state_floor(tag, conn, today=None, src=None, **_kw):
    """A US state or territorial chamber whose floor video James Bot can't fetch: say where it is, and that an
    attached video is cut; the warning when its terms ban advocacy. None for the chambers on YouTube
    (es_yt_floor) and for messages about no state."""
    from src import es_youtube as yt
    cc = named_country(tag.get("text") or "")
    if not str(cc).startswith("us-") or cc in yt.CHANNELS or yt.linked_quietly(tag.get("text")):
        return None
    entry = (src if src is not None else sources()).get(cc) or {}
    where = entry.get("host") or "its own site"
    raise ValueError(("%s posts its floor video on %s, which I can't fetch by name yet. Attach the video (or a "
                      "YouTube link with the times) and I'll cut it.%s")
                     % (entry.get("name") or cc, where, terms_warning(entry)))


def es_reg_floor(tag, conn, today=None, src=None, get=None):
    """A request in words for a speech in one of the Spanish regional parliaments under Chris's override of
    4 December 2026 (Castilla y León, Aragón, La Rioja, Andalucía: the Mediateca; Canarias: parcan.es):
    the speaker's stretch of the sitting's recording by the chamber's own speech times -> the request,
    or None when not about one of them."""
    from src import clip_describe as cd
    from src import es_video as ev
    text = tag.get("text") or ""
    cc = named_country(text)
    if cc not in REGIONS:
        return None
    house = REGIONS[cc]
    today = today or datetime.date.today()
    name = _asked_name(text)
    example = "(\"clip <name> on 1 December, %s\")" % house.split(" de ", 1)[-1]
    if not name:
        raise ValueError("Whose speech? Name the deputy %s." % example)
    first, last = cd.when(text, today)
    if first != last:
        raise ValueError("Which day? Give the sitting's date %s." % example)
    get = get or ev._get
    try:
        if cc == "es-cn":
            got = ev.canarias_speeches(last, name, get)
        else:
            got = ev.mediateca_speeches(ev.MEDIATECA[cc], last, name, get)
            if got:
                ev._pause(get)
                got[0]["mp4"] = ev.mediateca_stream(get(got[0]["watch"]).decode("utf-8", "replace"))
    except OSError as e:          # refused or no answer: the site is left alone (the Canada rule)
        raise ValueError("The %s's video site didn't answer (%s); I've left it alone." % (house, e.__class__.__name__))
    if not got:
        raise ValueError("I couldn't find %s speaking in the %s on %s." % (name, house, last.strftime("%-d %B")))
    turn = got[0]
    # Canarias's turns name the speaker only: the party from the store's roster (tools/esr_members.py)
    member = {"id": "", "name": turn["name"], "party": turn["party"] or _esr_party(conn, cc, turn["name"]),
              "seat": "", "house": house, "x": ""}
    at, end = turn["at"], turn["end"]
    req = {"kind": "es-regional", "country": cc, "name": turn["name"], "member": member,
           "mp4": turn["mp4"], "from_s": max(0.0, at - 5), "to_s": end + 3, "start_s": 0.0, "end_s": 0.0,
           "topics": cd.topic_words(text), "whole": cd.whole(text), "shapes": cd.shapes(text), "clean": cd.clean(text),
           "settings": settings(cc, (src if src is not None else sources()).get(cc) or {}),
           "link": turn["page"], "date": last.isoformat()}
    req["found"] = "%s in the %s, %s, %d:%02d to %d:%02d into the recording%s" % (
        turn["name"], house, last.strftime("%-d %B %Y"), at // 60, at % 60, end // 60, end % 60,
        " (%d turns that day: the longest)" % len(got) if len(got) > 1 else "")
    return req


def links_ours(text):
    """True when the message carries a link to a recording cut by its times (src/es_video.LINKED)."""
    from src import es_video as ev
    from src import es_youtube as yt
    return any(h in (text or "").lower() for h in ev.LINKED) or yt.linked_quietly(text)


def es_link_floor(tag, conn, today=None, src=None, get=None):
    """A link to a Spanish chamber's recording with the stretch's times (src/es_video.linked): the Asamblea
    de Madrid, the Parlamento Vasco by Irekia, or any Mediateca chamber -> the request, or None when the
    message carries no such link."""
    from src import clip_describe as cd
    from src import es_video as ev
    text = tag.get("text") or ""
    got = ev.linked(text)
    if got is None:
        return None
    host, url, lo, hi = got
    cc, house = ev.LINKED[host]
    house = house or REGIONS[cc]
    get = get or ev._get
    try:
        video = ev.linked_video(host, get(url).decode("utf-8", "replace"))
    except OSError as e:          # refused or no answer: the site is left alone
        raise ValueError("The %s's video site didn't answer (%s); I've left it alone." % (house, e.__class__.__name__))
    name = _asked_name(text)
    member = {"id": "", "name": name, "party": _esr_party(conn, cc, name), "seat": "", "house": house, "x": ""}
    req = {"kind": "es-regional", "country": cc, "name": name, "member": member, "mp4": video,
           "from_s": lo, "to_s": hi, "start_s": 0.0, "end_s": 0.0,
           "topics": cd.topic_words(text), "whole": True, "shapes": cd.shapes(text), "clean": cd.clean(text),
           "settings": settings(cc, (src if src is not None else sources()).get(cc) or {}),
           "link": url, "date": (today or datetime.date.today()).isoformat()}
    req["found"] = "%s, %d:%02d to %d:%02d into the recording" % (house, lo // 60, lo % 60, hi // 60, hi % 60)
    return req


WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")


def stated_day(text, day):
    """The day a message names by weekday and number when they disagree with the day it was read as ("Yesterday
    Wednesday 15", sent on Thursday 17 December: Wednesday was the 16th) -> the numbered day in that month, else None."""
    from src import clip_describe as cd
    m = re.search(r"\b(%s)\s+(\d{1,2})(?:st|nd|rd|th)?\b" % "|".join(WEEKDAYS), cd.fold(text or ""))
    if not m:
        return None
    try:
        numbered = day.replace(day=int(m.group(2)))
    except ValueError:
        return None
    return numbered if numbered != day else None


def day_note(text, asked, said, used, turns):
    """What the reply says when the day used isn't plainly the one asked for."""
    from src import clip_describe as cd
    if used != asked:
        how = "the date in your message" if used == said else "the nearest sitting"
        return ". I used %s, %s: I found no turn of theirs on %s" % (how, used.strftime("%A %-d %B"),
                                                                      asked.strftime("%A %-d %B"))
    m = re.search(r"\b(%s)\s+(\d{1,2})" % "|".join(WEEKDAYS), cd.fold(text or ""))
    if said and m:
        return ". Your message says %s %s, but I found the turn on %s" % (
            m.group(1).capitalize(), m.group(2), asked.strftime("%A %-d %B"))
    return ""


def _at(seconds):
    s = int(seconds)
    return "%d:%02d:%02d" % (s // 3600, s // 60 % 60, s % 60) if s >= 3600 else "%d:%02d" % (s // 60, s % 60)


def off_topic(text, name, turn, vocab, turns=1, place=""):
    """A note when the turn found never touches the subject asked about, though the sitting does (17 December 2026:
    asked for Cecilia Moreau on the Soberanía bill; her one turn was on PAMI). `place`: the chamber's and the
    sitting's names, whose words are where, not what (22 December 2026: "clip Bia de Lima at the Assembleia
    Legislativa de Goiás Comissão de Finanças" was told her speech didn't mention "assembleia")."""
    from src import clip_describe as cd
    said = cd.fold(turn.get("said") or "")
    if not said or not vocab:
        return ""
    stem = lambda w: w[:6]
    where = {stem(w) for w in re.findall(r"[a-z]+", cd.fold(place or "")) if len(w) >= 4}
    asked = [w for w in cd.topic_words(text, {"name": name}) if len(w) >= 6 and stem(w) not in where]
    debated = [w for w in asked if stem(w) in vocab]                     # words of the sitting, not English filler
    if debated and not any(stem(w) in said for w in debated):
        return (". This speech doesn't mention %s, which the sitting does: it may be on another subject%s" % (
            ", ".join("\"%s\"" % w for w in debated[:3]), ". It's their only turn found that day" if turns == 1 else ""))
    return ""


def not_found_reply(name, house, days, notes):
    """Never a flat "they didn't speak" (17 December 2026): what was searched, where the name was heard all the same,
    and how to get a stretch cut anyway."""
    when = " or ".join(d.strftime("%-d %B") for d in days)
    notes = notes or {}
    sittings = notes.get("sittings")
    if notes and not sittings:
        return ("I couldn't find a sitting of the %s on %s on its YouTube channel. Give the day of the sitting, or send "
                "the video link with the start and end times." % (house, when))
    msg = "I couldn't hear %s being given the floor in the %s's sittings of %s on its YouTube channel" % (name, house, when)
    if sittings:
        msg += " (%s)" % "; ".join(sittings[:3]) + ("" if len(sittings) <= 3 else " and %d more" % (len(sittings) - 3))
    near = notes.get("near") or []
    speaking = [h for h in near if not h.get("vote")]
    votes = [h for h in near if h.get("vote")]
    if speaking:
        h = speaking[0]
        msg += (". Closest: \"%s\" heard %s into %s (\"...%s...\"). If that's them, send "
                "https://www.youtube.com/watch?v=%s with the start and end times and I'll cut it" % (
                    h["heard"], _at(h["at"]), h["title"], h["context"], h["video"]))
    elif votes:
        h = votes[0]
        msg += ". Their name came up only in a vote (\"...%s...\", %s into %s), so no speech of theirs was heard" % (
            h["context"], _at(h["at"]), h["title"])
    msg += ". Captions can mishear a name, so if you know they spoke, send the video link and times."
    return msg


def es_yt_floor(tag, conn, today=None, src=None, speeches=None, channel_of=None, roster=None):
    """A speech in a Spanish chamber whose sittings are on its own YouTube channel (src/es_youtube.py): by
    name and day, found by the chair's "tiene la palabra" in the captions, or from a YouTube link of that
    channel with the times -> the request, or None when the message is about neither."""
    from src import clip_describe as cd
    from src import es_youtube as yt
    text = tag.get("text") or ""
    cc = named_country(text)
    try:
        link = yt.linked(text)
    except ValueError:
        if cc in yt.CHANNELS:
            raise
        return None                  # a YouTube link without times, not about these chambers
    name = _asked_name(text)
    if cc == "ar" and link is None:
        cc = ("ar-sen" if _ar_party(conn, "ar-sen", name) or _ar_member(conn, "senado", name)
              or re.search(r"\b(senate|senado)\b", text, re.I) and not re.search(r"\bdiputad", text, re.I) else "ar-dip")
    if cc == "au" and link is None:     # the federal Parliament: the member's own chamber, by the roster
        cc = _au_chamber(conn, name, text)
    if link is None and yt.committee_of(cc, text):
        cc = yt.committee_of(cc, text)      # its committee streams on the same channel (20 December 2026)
    if link is None and cc not in yt.CHANNELS:
        return None
    from src import us_committees as uc
    if link is None and cc in uc.ELSEWHERE and uc.asked(text):       # us_heard_floor's
        return None
    today = today or datetime.date.today()
    au_party = None
    if link is not None:
        video, lo, hi = link
        try:
            channel = (channel_of or yt.channel_of)(video)
        except OSError as e:
            raise ValueError("YouTube didn't give me that video (%s)." % e)
        cc = next((c for c, v in yt.CHANNELS.items() if v[0] == channel), None)
        if cc is None:
            return None              # not a chamber's own channel: left to the other routes
        title, found = "", "%s, %d:%02d to %d:%02d into the video" % (yt.CHANNELS[cc][1], lo // 60, lo % 60,
                                                                       hi // 60, hi % 60)
    else:
        from src import de_hearings
        hearing = cc == "de" and bool(re.search(de_hearings.WORDS, text, re.I))     # a Bundestag committee, not its floor
        house = yt.CHANNELS[yt.HEARINGS if hearing else cc][1]
        if not name:
            raise ValueError("Whose speech? Name the member (\"clip <name> on 11 November, %s\")." % house)
        first, last = cd.when(text, today)
        if first != last:
            raise ValueError("Which day? Give the sitting's date (\"clip %s on 11 November, %s\")." % (name, house))
        extra = {}
        if cc in yt.RIDING_CHANNELS:                # called by riding: the provincial roster's
            ridings, parties = (_au_fed_ridings(conn) if cc == "au-hor" else _au_ridings(cc, roster, first)
                                if cc.startswith("au-") else (_prov_ridings(conn, cc), {}))
            riding = esm_match(ridings, name)
            au_party = esm_match(sorted(parties.items()), name)
            if not riding:
                raise ValueError("I couldn't find %s among the sitting members of the %s, whose Speaker calls them "
                                 "by riding. Give their full name as the Assembly lists it." % (name, house))
            extra = {"riding": riding, "ridings": [r for _n, r in ridings]}
        if cc in yt.MLA_CALLED:                     # a province's committee: the chair calls "MLA Wazny"
            plen = next(p for p, c in yt.COMMITTEE_OF.items() if c == cc)
            ridings = _prov_ridings(conn, plen)
            riding = esm_match(ridings, name)
            if not riding:
                raise ValueError("I couldn't find %s among the sitting members of the %s. Give their full name as the "
                                 "Assembly lists it." % (name, yt.CHANNELS[plen][1]))
            name = next(n for n, r in ridings if r == riding)
            extra = {"roster": [n for n, _r in ridings]}
        from src import latam_turns as lt
        latam = []
        if hearing:
            extra["hearing"] = {"about": de_hearings.about(text, name), "party": _de_party(conn, name), "others": _de_names(conn)}
        if cc in yt.LATAM_CHANNELS or str(cc)[:2] in ("ar", "br", "mx"):
            latam = lt.roster(conn, cc, last)
            extra["roster"] = [n for n, _p in latam]
            au_party = lt.party_of(latam, name)
        if speeches is None:      # no captions (HEAR_ON_REQUEST), or YouTube refusing them: heard on the Mini
            from src import heard as hd
            extra["hear"] = lambda video, title, seconds=None: hd.words("yt-" + video) or hd.ask(
                "yt-" + video, {"youtube": video, "lang": yt.CHANNELS[cc][2]},
                "the %s's sitting (%s)" % (yt.CHANNELS[cc][1], title), tag=tag, seconds=seconds,
                **({"reason": "has captions that miss the chair's handovers"} if cc in yt.HEAR_INSTEAD else {}))
        find = speeches or yt.speeches
        notes = {} if "notes" in inspect.signature(find).parameters else None
        if cc in yt.COMMITTEE_OF.values() and "committee" in inspect.signature(find).parameters:
            extra["committee"] = text.replace(name, " ") if name else text
        asked_day, said_day = last, stated_day(text, last)
        tried, got = [], []
        for day in [last] + [d for d in (said_day,) if d and d != last]:
            tried.append(day)
            try:
                got = find(yt.HEARINGS if hearing else cc, day, name, **dict(extra, **({"notes": notes} if notes is not None else {})))
            except OSError as e:
                raise ValueError("YouTube didn't answer for the %s (%s)." % (house, e))
            if got:
                last = day
                break
        if not got and notes is not None and not notes.get("sittings"):   # no sitting that day: the nearest ones
            for gap in (1, -1, 2, -2):
                day = asked_day + datetime.timedelta(days=gap)
                if day > today or day in tried:
                    continue
                tried.append(day)
                try:
                    got = find(yt.HEARINGS if hearing else cc, day, name, **dict(extra, notes=notes))
                except OSError:
                    continue
                if got:
                    last = day
                    break
        if not got:
            raise ValueError(not_found_reply(name, house, tried, notes))
        if cc in yt.COMMITTEE_OF.values():      # the committee named, where the day had several
            got = yt.committee_first(got, text)
        turn = got[0]
        # from a second after "tiene la palabra": the president's handover is not the deputy's speech
        video, lo, hi, title = turn["video"], turn["at"], turn["end"] + (0 if turn.get("whole_video") else 2), turn["title"]
        sitting = last
        found = "%s in the %s, %s (%s), %d:%02d to %d:%02d into the video%s" % (
            name, house, last.strftime("%-d %B %Y"), title, turn["at"] // 60, turn["at"] % 60,
            turn["end"] // 60, turn["end"] % 60, " (%d turns that day: the longest)" % len(got) if len(got) > 1 else "")
        if hearing and extra["hearing"]["about"] and not turn.get("fits"):
            found += ". I couldn't tell that it's the committee you named: check it"
        if hearing:
            found += ". It's the day the video went up or up to three days before. The witnesses' answers follow the " \
                     "question, so check the end"
        if (hearing or cc in yt.ASSEMBLY_CHANNELS) and lt.misheard(turn["heard"], name, ()):
            found += ". The name was heard as \"%s\": check it's the right member" % turn["heard"]
        elif turn.get("heard") and extra.get("roster") is not None and lt.misheard(turn["heard"], name, extra["roster"]):
            found += ". The name was heard as \"%s\": check it's the right member" % turn["heard"]
        if turn.get("heard") and round(turn["end"] - turn["at"]) in (lt.OPEN_END, lt.LONGEST):
            found += ". I couldn't hear where it ends, so it's held to %d minutes: check the end" % (
                round(turn["end"] - turn["at"]) // 60)
        if turn.get("alike"):
            found += ". %s sits there too, and the chair gave a name they share: check it's the right one" % (
                " and ".join(turn["alike"][:3]))
        found += day_note(text, asked_day, said_day, last, len(got))
        found += off_topic(text, name, turn, (notes or {}).get("vocab", {}).get(turn["video"]), len(got),
                           place="%s %s %s" % (house, title, yt.CHANNELS.get(cc, ("", ""))[1]))
    house = yt.CHANNELS[cc][1]
    party = au_party if cc in yt.LATAM_CHANNELS or cc in ("br", "br-senado", "br-com", "br-senado-com") or cc in yt.RIDING_CHANNELS and str(cc).startswith("au-") else _yt_party(conn, cc, name)
    member = {"id": "", "name": name, "party": party, "seat": "", "house": house, "x": ""}
    req = {"kind": "es-youtube", "country": cc, "name": name, "member": member, "video": video,
           "from_s": lo, "to_s": hi, "start_s": 0.0, "end_s": 0.0,
           "topics": cd.topic_words(text), "shapes": cd.shapes(text),
           "whole": link is not None or cd.whole(text) or bool(link is None and got[0].get("whole_video")),
           "clean": cd.clean(text), "settings": settings(cc, (src if src is not None else sources()).get(cc) or {}),
           "link": "https://www.youtube.com/watch?v=%s&t=%ds" % (video, int(lo)),
           "date": (sitting if link is None else today).isoformat()}
    for key in ("credit", "post_credit"):          # the European Parliament's "© European Union, {year}"
        req["settings"][key] = (req["settings"].get(key) or "").replace("{year}", req["date"][:4])
    req["found"] = found + warned(terms_warning((src if src is not None else sources()).get(cc)))
    return req


def un_floor(tag, conn, today=None, src=None, speeches=None, page=None, folder=None, ffmpeg=None, speaker=None):
    """A speech at the UN (the Security Council, the General Assembly, the Human Rights Council) from UN Web TV
    (src/un_webtv.py): by name or country and day, heard in the meeting's English track, or from a UN Web TV
    link with the times -> the request, or None when the message is about neither."""
    from src import clip_describe as cd
    from src import un_webtv as un
    text = tag.get("text") or ""
    body = un.body_of(text)
    link = un.linked(text)                  # a UN Web TV link without times asks which stretch
    if link is None and body is None:
        return None
    today = today or datetime.date.today()
    name = un.asked(text) or _asked_name(text)
    person = None
    if link is not None:
        asset, lo, hi = link
        facts = un.page_facts((page or un._get)(asset))
        if not facts["entry"]:
            raise ValueError("UN Web TV's page didn't name its video. Attach the video instead.")
        entry, title = facts["entry"], facts["title"]
        sitting = datetime.date.fromisoformat(facts["day"]) if facts["day"] else today
        house = next((un.BODY_NAMES[b] for b in un.BODIES if re.search(un.BODIES[b][1], title, re.I)), "the UN")
        found = "%s, %d:%02d to %d:%02d into the meeting" % (title, lo // 60, lo % 60, hi // 60, hi % 60)
        whole = True
    else:
        house = un.BODY_NAMES[body]
        if not name:
            raise ValueError("Whose speech? Name the speaker or their country (\"clip the United Kingdom at the "
                             "Security Council on 3 December\").")
        first, last = cd.when(text, today)
        if first != last:
            raise ValueError("Which day? Give the meeting's date (\"clip %s at %s on 3 December\")." % (name, house))
        if ffmpeg is None:
            # any ffmpeg will do for hearing the track; the lane's venv has no imageio-ffmpeg
            from src import ffmpegpick
            ffmpeg = ffmpegpick.find_ffmpeg(check=lambda _ff: True) or "ffmpeg"
        folder = folder or os.path.join("data", "live", "un-heard")
        try:
            got = (speeches or un.speeches)(body, last, name, folder, ffmpeg)
        except (OSError, subprocess.SubprocessError) as e:
            raise ValueError("UN Web TV didn't answer for %s (%s)." % (house, e))
        if not got:
            raise ValueError("I couldn't hear %s given the floor in %s's meetings of %s. The chair often names the "
                             "country, not the person: try the country, or send the UN Web TV link with the times."
                             % (name, house, last.strftime("%-d %B")))
        turn = got[0]
        entry, title, asset, lo, hi, sitting = turn["entry"], turn["title"], turn["asset"], turn["at"], turn["end"], last
        # a country asked for: the person who spoke for it, where it publishes its statements (the UK on GOV.UK)
        if turn.get("country"):     # a person the chair called by country, found in the verbatim record
            person = {"name": name, "title": "Representative, %s" % turn["country"], "link": asset}
        else:
            person = (speaker or un.speaker_for)(name, body, last, title)
        said = ("%s (%s)" % (person["name"], turn["country"] if turn.get("country") else
                             re.sub(r"^the\s+", "", name, flags=re.I)) if person else name)
        found = "%s at %s, %s (%s), %d:%02d to %d:%02d into the meeting%s" % (
            said, house, last.strftime("%-d %B %Y"), title, lo // 60, lo % 60, hi // 60, hi % 60,
            " (%d turns: the longest)" % len(got) if len(got) > 1 else "")
        whole = cd.whole(text)
        if person:
            name = person["name"]
    member = {"id": "", "name": name or "", "party": "", "seat": "", "house": house, "x": ""}
    if link is None and person:
        # the plate's second line and the X text: "Dame Sarah MacIntosh, UK Permanent Representative to the UN"
        member.update({"party": person["title"], "title": person["title"], "statement": person["link"]})
    cfg = (src if src is not None else sources()).get("un") or {}
    req = {"kind": "un-webtv", "country": "un", "name": name, "member": member, "entry": entry,
           "from_s": lo, "to_s": hi, "start_s": 0.0, "end_s": 0.0, "topics": cd.topic_words(text),
           "shapes": cd.shapes(text), "whole": whole, "clean": cd.clean(text), "settings": settings("un", cfg),
           "link": asset, "date": sitting.isoformat()}
    req["found"] = found + warned(terms_warning(cfg))
    return req


# a country named as the speaker at another body ("clip Belgium at the UN General Assembly"), not its parliament
ELSEWHERE = (r"\b((?-i:UN)|united nations|general assembly|security council|human rights council|european parliament|"
             r"council of the (eu|european union)|(agriculture|competitiveness|foreign affairs|general affairs|"
             r"environment|transport|employment|education|energy|ecofin|justice and home affairs) council)\b")


def it_floor(tag, conn, today=None, src=None, find=None):
    """A deputy's speech in the Italian Chamber's plenary by name and day, cut from the Chamber's WebTV
    (src/it_camera.py; fair dealing, Chris 5 December 2026) -> the request, or None when the message isn't
    about the Chamber (the Senate is sent as a file)."""
    from src import clip_describe as cd
    from src import it_camera as ic
    from src import it_camera_committees as icc
    text = tag.get("text") or ""
    if (named_country(text) != "it" or not re.search(r"\bclip\b", text, re.I) or re.search(ELSEWHERE, text, re.I)
            or re.search(r"\bsenat", text, re.I) or icc.asked(text)):
        return None                     # a committee of the Chamber: us_heard_floor (20 December 2026)
    today = today or datetime.date.today()
    name = _asked_name(text)
    if not name or name.lower() in ("italy", "italian", "the"):
        raise ValueError("Whose speech? Name the deputy (\"clip Rachele Scarpa in the Italian Chamber on 4 "
                         "December\").")
    first, last = cd.when(text, today)
    if first != last:
        raise ValueError("Which day? Give the sitting's date (\"clip %s in the Italian Chamber on 4 December\")."
                         % name)
    try:
        got = (find or ic.find)(last, name)
    except (OSError, ValueError) as e:
        raise ValueError("The Chamber's WebTV didn't answer for %s (%s)." % (last.strftime("%-d %B"), e))
    if not got:
        raise ValueError("I couldn't find %s in the Chamber's WebTV on %s (it lists the latest sittings only). "
                         "Send the video file instead." % (name, last.strftime("%-d %B")))
    s, ts = got[0]["sitting"], got[0]["turns"]
    url, lo, hi, who, role, group = max(ts, key=lambda t: t[2] - t[1])
    cfg = (src if src is not None else sources()).get("it") or {}
    sett = settings("it", cfg)
    member = {"id": "", "name": who, "party": ic.group_name(group), "seat": "",
              "house": "the Italian Chamber of Deputies", "x": ""}
    link = ic.SITE + "/evento/%d" % s["id"]
    found = "%s (%s), %s, %s, %d:%02d:%02d to %d:%02d:%02d into the sitting%s" % (
        who, role or "deputy", s["title"] or "the Chamber", last.strftime("%-d %B %Y"), int(lo) // 3600,
        int(lo) % 3600 // 60, int(lo) % 60, int(hi) // 3600, int(hi) % 3600 // 60, int(hi) % 60,
        " (%d speeches: the longest)" % len(ts) if len(ts) > 1 else "")
    req = {"kind": "it-camera", "country": "it", "name": who, "member": member, "source": {"mp4": url},
           "from_s": lo, "to_s": hi, "start_s": 0.0, "end_s": 0.0, "topics": cd.topic_words(text),
           "shapes": cd.shapes(text), "whole": cd.whole(text), "clean": cd.clean(text), "settings": sett, "link": link,
           "date": last.isoformat()}
    req["found"] = found + warned(terms_warning(cfg))
    return req


def hu_floor(tag, conn, today=None, src=None, find=None, speaker=None):
    """A speech in the Hungarian National Assembly by name and day, cut from the Assembly's own YouTube stream of
    the sitting and placed by its open data's speech lengths (src/hu_video.py; fair dealing, Chris 5 December
    2026) -> the request, or None when the message isn't about the Assembly."""
    from src import clip_describe as cd
    from src import heard
    from src import hu_video as hv
    text = tag.get("text") or ""
    if named_country(text) != "hu" or not re.search(r"\bclip\b", text, re.I) or re.search(ELSEWHERE, text, re.I):
        return None
    today = today or datetime.date.today()
    name = _asked_name(text)
    if not name or name.lower() in ("hungary", "hungarian", "the"):
        raise ValueError("Whose speech? Name the member (\"clip Rétvári Bence in the Hungarian Parliament on 2 "
                         "December\").")
    first, last = cd.when(text, today)
    if first != last:
        raise ValueError("Which day? Give the sitting's date (\"clip %s in the Hungarian Parliament on 2 December\")."
                         % name)
    if hv.asked(text):
        return _hu_committee(tag, text, name, last, src, find)
    try:
        got = find(last, name) if find else hv.find(last, name, captions_fn=lambda v: hv.captions(v, tag=tag))
    except heard.Queued:
        raise                   # YouTube refusing the captions: the sitting is being heard on the Mini
    except (OSError, ValueError) as e:
        raise ValueError("The Assembly's open data or its YouTube channel didn't answer for %s (%s)."
                         % (last.strftime("%-d %B"), e))
    if not got:
        raise ValueError("I couldn't find %s speaking in the Országgyűlés on %s, in its open data and its stream on "
                         "YouTube. Send the video file instead." % (name, last.strftime("%-d %B")))
    turn = got[0]
    try:
        who, party = (speaker or hv.speaker)(turn["speech_id"], last)
    except (OSError, ValueError):
        who, party = None, None
    who = who or turn["name"]
    lo, hi = turn["from"], turn["to"]
    cfg = (src if src is not None else sources()).get("hu") or {}
    sett = settings("hu", cfg)
    member = {"id": "", "name": who, "party": party or "", "seat": "", "house": "the Hungarian National Assembly",
              "x": ""}
    kind = ", ".join(turn.get("kinds") or []) or "speech"
    found = "%s (%s), the Országgyűlés, %s (%s), %d:%02d:%02d to %d:%02d:%02d into the stream%s%s" % (
        who, kind, last.strftime("%-d %B %Y"), turn["title"], int(lo) // 3600, int(lo) % 3600 // 60, int(lo) % 60,
        int(hi) // 3600, int(hi) % 3600 // 60, int(hi) % 60,
        "" if turn.get("heard", True) else " (its handover wasn't in the captions: placed by the speech before it)",
        " (%d speeches that day: the longest)" % len(got) if len(got) > 1 else "")
    req = {"kind": "es-youtube", "country": "hu", "name": who, "member": member, "video": turn["video"],
           "from_s": lo, "to_s": hi, "start_s": 0.0, "end_s": 0.0, "topics": cd.topic_words(text),
           "shapes": cd.shapes(text), "whole": cd.whole(text), "clean": cd.clean(text), "settings": sett,
           "link": "https://www.youtube.com/watch?v=%s&t=%ds" % (turn["video"], int(lo)), "date": last.isoformat()}
    req["found"] = found + warned(terms_warning(cfg))
    return req


def _hu_committee(tag, text, name, day, src, find=None):
    """A deputy's turn in one of the Assembly's committees that day, from its stream on the Assembly's channel, by the
    chair's handover in the captions (src/hu_video.committee_find, 21 December 2026)."""
    from src import clip_describe as cd
    from src import heard
    from src import hu_video as hv
    try:
        got, titles = (find or (lambda d, n, t: hv.committee_find(d, n, t, captions_fn=lambda v: hv.captions(v, tag=tag))))(
            day, name, text.replace(name, " "))
    except heard.Queued:
        raise
    except (OSError, ValueError) as e:
        raise ValueError("The Assembly's YouTube channel didn't answer for %s (%s)." % (day.strftime("%-d %B"), e))
    if not titles:
        raise ValueError("The Assembly's channel has no committee stream on %s." % day.strftime("%-d %B"))
    if not got:
        raise ValueError("I couldn't hear %s given the floor in the Assembly's committees on %s (%s). Send the times "
                         "instead (\"from 1:02:10 to 1:05:00\")." % (name, day.strftime("%-d %B"), "; ".join(titles)))
    turn = got[0]
    lo, hi = turn["from"], turn["to"]
    cfg = (src if src is not None else sources()).get("hu") or {}
    member = {"id": "", "name": name, "party": "", "seat": "", "house": "the Hungarian National Assembly", "x": ""}
    found = ("%s, the Országgyűlés committee, %s (%s), %d:%02d:%02d to %d:%02d:%02d into the stream%s. In committee the "
             "chair often names several members at once and the next speaks without a handover, so the end may run "
             "into the next speaker: check it") % (
        name, day.strftime("%-d %B %Y"), turn["title"], int(lo) // 3600, int(lo) % 3600 // 60, int(lo) % 60,
        int(hi) // 3600, int(hi) % 3600 // 60, int(hi) % 60, " (%d turns that day: the longest)" % len(got) if len(got) > 1 else "")
    req = {"kind": "es-youtube", "country": "hu", "name": name, "member": member, "video": turn["video"],
           "from_s": lo, "to_s": hi, "start_s": 0.0, "end_s": 0.0, "topics": cd.topic_words(text),
           "shapes": cd.shapes(text), "whole": cd.whole(text), "clean": cd.clean(text), "settings": settings("hu", cfg),
           "link": "https://www.youtube.com/watch?v=%s&t=%ds" % (turn["video"], int(lo)), "date": day.isoformat()}
    req["found"] = found + warned(terms_warning(cfg))
    return req


def it_sen_floor(tag, conn, today=None, src=None, find=None):
    """A senator's speech in the Italian Senate's plenary by name and day, cut from Radio Radicale's record of
    the sitting (src/it_senato.py; fair dealing, Chris 5 December 2026) -> the request, or None when the
    message isn't about the Senate."""
    from src import clip_describe as cd
    from src import it_senato as its
    text = tag.get("text") or ""
    if (named_country(text) != "it" or not re.search(r"\bclip\b", text, re.I) or re.search(ELSEWHERE, text, re.I)
            or not re.search(r"\bsenat", text, re.I)):
        return None
    today = today or datetime.date.today()
    name = _asked_name(text)
    if not name or name.lower() in ("italy", "italian", "the"):
        raise ValueError("Whose speech? Name the senator (\"clip Matteo Renzi in the Italian Senate on 26 "
                         "November\").")
    first, last = cd.when(text, today)
    if first != last:
        raise ValueError("Which day? Give the sitting's date (\"clip %s in the Italian Senate on 26 November\")."
                         % name)
    try:
        got = (find or its.find)(last, name)
    except (OSError, ValueError) as e:
        raise ValueError("Radio Radicale didn't answer for the Senate's sitting of %s (%s)."
                         % (last.strftime("%-d %B"), e))
    if not got:
        raise ValueError("I couldn't find %s speaking in the Senate on %s in Radio Radicale's record of its "
                         "sittings. Send the video file instead." % (name, last.strftime("%-d %B")))
    s, ts = got[0]["sitting"], got[0]["turns"]
    url, lo, hi, who, label = max(ts, key=lambda t: t[2] - t[1])
    cfg = (src if src is not None else sources()).get("it-sen") or {}
    sett = settings("it-sen", cfg)
    member = {"id": "", "name": who, "party": label, "seat": "", "house": "the Italian Senate", "x": ""}
    found = "%s (%s), the Senate, %s, %d:%02d:%02d to %d:%02d:%02d into Radio Radicale's recording%s" % (
        who, label or "senator", s["title"] or last.strftime("%-d %B %Y"), int(lo) // 3600, int(lo) % 3600 // 60,
        int(lo) % 60, int(hi) // 3600, int(hi) % 3600 // 60, int(hi) % 60,
        " (%d speeches: the longest)" % len(ts) if len(ts) > 1 else "")
    req = {"kind": "it-senato", "country": "it-sen", "name": who, "member": member, "source": {"mp4": url},
           "from_s": lo, "to_s": hi, "start_s": 0.0, "end_s": 0.0, "topics": cd.topic_words(text),
           "shapes": cd.shapes(text), "whole": cd.whole(text), "clean": cd.clean(text), "settings": sett,
           "link": s["link"], "date": last.isoformat()}
    req["found"] = found + warned(terms_warning(cfg))
    return req


def be_floor(tag, conn, today=None, src=None, find=None):
    """A speech in the Belgian Chamber's plenary by name and day, cut from the Chamber's own video archive
    (src/be_video.py; fair dealing, Chris 5 December 2026) -> the request, or None when the message isn't
    about the Belgian Chamber."""
    from src import be_video as bv
    from src import clip_describe as cd
    text = tag.get("text") or ""
    if named_country(text) != "be" or not re.search(r"\bclip\b", text, re.I) or re.search(ELSEWHERE, text, re.I):
        return None
    today = today or datetime.date.today()
    name = _asked_name(text)
    if not name or name.lower() in ("belgium", "belgian", "the"):
        raise ValueError("Whose speech? Name the member (\"clip Wouter Vermeersch in the Belgian Chamber on 3 "
                         "December\").")
    first, last = cd.when(text, today)
    if first != last:
        raise ValueError("Which day? Give the sitting's date (\"clip %s in the Belgian Chamber on 3 December\")."
                         % name)
    room = bool(re.search(r"\b(committee|commission|commissie|comit[eé])\b", text, re.I))
    try:                # the plenary first, then that day's committees (20 December 2026); a committee asked for first
        got = []
        for kinds in ((("U",), ("P",)) if room else (("P",), ("U",))):
            got = (find or bv.find)(last, name, kinds=kinds)
            if got:
                break
    except (OSError, ValueError) as e:
        raise ValueError("The Chamber's video archive didn't answer for %s (%s)." % (last.strftime("%-d %B"), e))
    if not got:
        raise ValueError("I couldn't find %s in the Chamber's plenary or committee video on %s. Send the video file "
                         "instead." % (name, last.strftime("%-d %B")))
    best = max(got, key=lambda g: max(t[1] - t[0] for t in g["turns"]))
    m, ts = best["meeting"], best["turns"]
    lo, hi, label, party = max(ts, key=lambda t: t[1] - t[0])
    where = "plenary" if m.get("meetingType", "P") == "P" else "committee"
    cfg = (src if src is not None else sources()).get("be") or {}
    sett = settings("be", cfg)
    who = bv.speaker_name(label)
    if sorted(bv.fold(who).split()) == sorted(bv.fold(name).split()):
        who = name                      # a committee's table gives the surname first ("Dillen Marijke")
    member = {"id": "", "name": who, "party": party, "seat": "", "house": "the Belgian Chamber", "x": ""}
    found = "%s in the Chamber's %s, %s (%s), %d:%02d:%02d to %d:%02d:%02d into the sitting%s" % (
        who, where, last.strftime("%-d %B %Y"), bv.title(m) or m.get("key"), int(lo) // 3600, int(lo) % 3600 // 60, int(lo) % 60,
        int(hi) // 3600, int(hi) % 3600 // 60, int(hi) % 60, " (%d turns: the longest)" % len(ts) if len(ts) > 1 else "")
    req = {"kind": "be-chamber", "country": "be", "name": who, "member": member,
           "source": {"mp4": bv.MP4 % m["stream"]}, "from_s": lo, "to_s": hi, "start_s": 0.0, "end_s": 0.0,
           "topics": cd.topic_words(text), "shapes": cd.shapes(text), "whole": cd.whole(text), "clean": cd.clean(text),
           "settings": sett, "link": "https://media.lachambre.be/", "date": last.isoformat()}
    req["found"] = found + warned(terms_warning(cfg))
    return req


def us_ca_floor(tag, conn, today=None, src=None, find=None):
    """A speech on the California Senate's or Assembly's floor by name and day, found in the house's own CART
    captions and cut from its own MP4 (src/us_ca_video.py) -> the request, or None when the message isn't about
    either house."""
    from src import clip_describe as cd
    from src import us_ca_video as cv
    from src import us_committees as uc
    text = tag.get("text") or ""
    cc = named_country(text)
    if cc not in cv.HOSTS or not re.search(r"\bclip\b", text, re.I) or uc.asked(text):     # us_heard_floor's
        return None
    house = "California Senate" if cc == "us-ca-sen" else "California Assembly"
    today = today or datetime.date.today()
    name = _asked_name(text)
    if not name or name.lower() in ("california", "the"):
        raise ValueError("Whose speech? Name the member (\"clip John Laird in the %s on 28 August\")." % house)
    first, last = cd.when(text, today)
    if first != last:
        raise ValueError("Which day? Give the floor session's date (\"clip %s in the %s on 28 August\")."
                         % (name, house))
    try:
        got = (find or cv.find)(cc, last, name)
    except (OSError, ValueError) as e:
        raise ValueError("The %s's video archive didn't answer for %s (%s)." % (house, last.strftime("%-d %B"), e))
    if not got["sat"]:
        raise ValueError("The %s has no floor session on %s in its video archive." % (house, last.strftime("%-d %B")))
    if not got["turns"]:
        raise ValueError("I couldn't find %s recognised in the %s's floor session on %s. Send the video file "
                         "instead." % (name, house, last.strftime("%-d %B")))
    lo, hi = max(got["turns"], key=lambda t: t[1] - t[0])
    cfg = (src if src is not None else sources()).get(cc) or {}
    member = {"id": "", "name": name, "party": "", "seat": "", "house": "the " + house, "x": ""}
    clock = lambda s: "%d:%02d:%02d" % (int(s) // 3600, int(s) % 3600 // 60, int(s) % 60)
    req = {"kind": "us-ca-floor", "country": cc, "name": name, "member": member,
           "source": {"mp4": got["mp4"]}, "from_s": lo, "to_s": hi, "start_s": 0.0, "end_s": 0.0,
           "topics": cd.topic_words(text), "shapes": cd.shapes(text), "whole": cd.whole(text), "clean": cd.clean(text),
           "settings": settings(cc, cfg), "link": got["mp4"], "date": last.isoformat()}
    req["found"] = "%s in the %s's floor session, %s, %s to %s into the session%s" % (
        name, house, last.strftime("%-d %B %Y"), clock(lo), clock(hi),
        " (%d turns: the longest)" % len(got["turns"]) if len(got["turns"]) > 1 else "") + warned(terms_warning(cfg))
    return req


def wa_floor(tag, conn, today=None, src=None, find=None, **_):
    """A speech on the Washington House's or Senate's floor by name and day, found in TVW's own captions and cut
    from its MP4 (src/tvw_video.py) -> the request, or None when the message isn't about either house."""
    from src import clip_describe as cd
    from src import tvw_video as tv
    text = tag.get("text") or ""
    cc = named_country(text)
    from src import us_committees as uc
    if cc not in tv.CHAMBERS or not re.search(r"\bclip\b", text, re.I) or uc.asked(text):     # us_heard_floor's
        return None
    house = tv.CHAMBERS[cc][2]
    today = today or datetime.date.today()
    name = _asked_name(text)
    if not name or name.lower() in ("washington", "the"):
        raise ValueError("Whose speech? Name the member (\"clip Drew Hansen in the %s on 12 March\")." % house)
    first, last = cd.when(text, today)
    if first != last:
        raise ValueError("Which day? Give the floor session's date (\"clip %s in the %s on 12 March\")."
                         % (name, house))
    try:
        got = (find or tv.find)(cc, last, name)
    except (OSError, ValueError) as e:
        raise ValueError("TVW didn't answer for the %s on %s (%s)." % (house, last.strftime("%-d %B"), e))
    if not got["sat"]:
        raise ValueError("TVW has no %s floor session on %s." % (house, last.strftime("%-d %B")))
    if not got["turns"]:
        raise ValueError("I couldn't find %s given the floor in the %s's sessions on %s. Send the times instead "
                         "(\"from 1:02:10 to 1:05:00\") or the video file." % (name, house, last.strftime("%-d %B")))
    lo, hi, mp4 = max(got["turns"], key=lambda t: t[1] - t[0])
    cfg = (src if src is not None else sources()).get(cc) or {}
    try:
        party = _us_state_party(conn, cc, name) if conn is not None else ""
    except Exception:                                       # noqa: BLE001 - a store without the roster
        party = ""
    member = {"id": "", "name": name, "party": party or "", "seat": "", "house": "the " + house, "x": ""}
    clock = lambda s: "%d:%02d:%02d" % (int(s) // 3600, int(s) % 3600 // 60, int(s) % 60)
    req = {"kind": "tvw", "country": cc, "name": name, "member": member,
           "source": {"mp4": mp4}, "from_s": lo, "to_s": hi, "start_s": 0.0, "end_s": 0.0,
           "topics": cd.topic_words(text), "shapes": cd.shapes(text), "whole": cd.whole(text), "clean": cd.clean(text),
           "settings": settings(cc, cfg), "link": mp4, "date": last.isoformat()}
    req["found"] = "%s in a floor session of the %s (TVW), %s, %s to %s into the session%s" % (
        name, house, last.strftime("%-d %B %Y"), clock(lo), clock(hi),
        " (%d turns: the longest)" % len(got["turns"]) if len(got["turns"]) > 1 else "") + warned(terms_warning(cfg))
    return req

def ut_floor(tag, conn, today=None, src=None, find=None, **_):
    """A speech on the Utah House's or Senate's floor by name and day, found in the captions of the Legislature's
    own recordings (src/ut_video.py) -> the request, or None when the message isn't about either house."""
    from src import clip_describe as cd
    from src import ut_video as ut
    text = tag.get("text") or ""
    cc = named_country(text)
    from src import us_committees as uc
    if cc not in ut.CHAMBERS or not re.search(r"\bclip\b", text, re.I) or uc.asked(text):     # us_heard_floor's
        return None
    house = ut.CHAMBERS[cc][2]
    today = today or datetime.date.today()
    name = _asked_name(text)
    if not name or name.lower() in ("utah", "the"):
        raise ValueError("Whose speech? Name the member (\"clip Rosalba Dunnigan in the Utah House on 6 March\").")
    first, last = cd.when(text, today)
    if first != last:
        raise ValueError("Which day? Give the floor session's date (\"clip %s in the Utah House on 6 March\")." % name)
    try:
        got = (find or ut.find)(cc, last, name)
    except (OSError, ValueError) as e:
        raise ValueError("The Utah Legislature's archive didn't answer for the %s on %s (%s)."
                         % (house, last.strftime("%-d %B"), e))
    if not got["sat"]:
        raise ValueError("The %s didn't sit on %s." % (house, last.strftime("%-d %B")))
    if not got["turns"]:
        raise ValueError("I couldn't find %s given the floor in the %s on %s. Send the times instead (\"from 1:02:10 "
                         "to 1:05:00\") or the video file." % (name, house, last.strftime("%-d %B")))
    lo, hi, vod = max(got["turns"], key=lambda t: t[1] - t[0])
    cfg = (src if src is not None else sources()).get(cc) or {}
    try:
        party = _us_state_party(conn, cc, name) if conn is not None else ""
    except Exception:                                       # noqa: BLE001 - a store without the roster
        party = ""
    member = {"id": "", "name": name, "party": party or "", "seat": "", "house": "the " + house, "x": ""}
    clock = lambda s: "%d:%02d:%02d" % (int(s) // 3600, int(s) % 3600 // 60, int(s) % 60)
    req = {"kind": "utleg", "country": cc, "name": name, "member": member,
           "source": {"vimeo": vod}, "from_s": lo, "to_s": hi, "start_s": 0.0, "end_s": 0.0,
           "topics": cd.topic_words(text), "shapes": cd.shapes(text), "whole": cd.whole(text), "clean": cd.clean(text),
           "settings": settings(cc, cfg), "link": vod, "date": last.isoformat()}
    req["found"] = "%s in a floor session of the %s, %s, %s to %s into the recording%s" % (
        name, house, last.strftime("%-d %B %Y"), clock(lo), clock(hi),
        " (%d turns: the longest)" % len(got["turns"]) if len(got["turns"]) > 1 else "") + warned(terms_warning(cfg))
    return req



def fl_floor(tag, conn, today=None, src=None, find=None, **_):
    """A speech on the Florida House's or Senate's floor by name and day, found in The Florida Channel's own
    captions of the session (src/fl_video.py) -> the request, or None when the message isn't about either house."""
    from src import clip_describe as cd
    from src import fl_video as fv
    text = tag.get("text") or ""
    cc = named_country(text)
    from src import us_committees as uc
    if cc not in fv.CHAMBERS or not re.search(r"\bclip\b", text, re.I) or uc.asked(text):     # us_heard_floor's
        return None
    house = fv.CHAMBERS[cc][1]
    today = today or datetime.date.today()
    name = _asked_name(text)
    if not name or name.lower() in ("florida", "the"):
        raise ValueError("Whose speech? Name the member (\"clip Anna Eskamani in the Florida House on 12 March\").")
    first, last = cd.when(text, today)
    if first != last:
        raise ValueError("Which day? Give the floor session's date (\"clip %s in the Florida House on 12 March\")." % name)
    try:
        got = (find or fv.find)(cc, last, name)
    except (OSError, ValueError) as e:
        raise ValueError("The Florida Channel didn't answer for the %s on %s (%s)."
                         % (house, last.strftime("%-d %B"), e))
    if not got["sat"]:
        raise ValueError("The Florida Channel has no %s floor session on %s." % (house, last.strftime("%-d %B")))
    if not got["turns"]:
        raise ValueError("I couldn't find %s given the floor in the %s on %s. Send the times instead (\"from 1:02:10 "
                         "to 1:05:00\") or the video file." % (name, house, last.strftime("%-d %B")))
    lo, hi, eid = max(got["turns"], key=lambda t: t[1] - t[0])
    cfg = (src if src is not None else sources()).get(cc) or {}
    try:
        party = _us_state_party(conn, cc, name) if conn is not None else ""
    except Exception:                                       # noqa: BLE001 - a store without the roster
        party = ""
    member = {"id": "", "name": name, "party": party or "", "seat": "", "house": "the " + house, "x": ""}
    clock = lambda s: "%d:%02d:%02d" % (int(s) // 3600, int(s) % 3600 // 60, int(s) % 60)
    req = {"kind": "flchannel", "country": cc, "name": name, "member": member,
           "source": {"entry": eid}, "from_s": lo, "to_s": hi, "start_s": 0.0, "end_s": 0.0,
           "topics": cd.topic_words(text), "shapes": cd.shapes(text), "whole": cd.whole(text), "clean": cd.clean(text),
           "settings": settings(cc, cfg), "link": fv.MANIFEST % eid, "date": last.isoformat()}
    req["found"] = "%s in a floor session of the %s (The Florida Channel), %s, %s to %s into the recording%s" % (
        name, house, last.strftime("%-d %B %Y"), clock(lo), clock(hi),
        " (%d turns: the longest)" % len(got["turns"]) if len(got["turns"]) > 1 else "") + warned(terms_warning(cfg))
    return req

def oh_floor(tag, conn, today=None, src=None, find=None, **_):
    """A speech on the Ohio House's or Senate's floor by name and day, found in The Ohio Channel's own markers of
    the session, which name every member given the floor (src/oh_channel.py; the Channel answers only through
    the US in-country route) -> the request, or None when the message isn't about either house."""
    from src import clip_describe as cd
    from src import oh_channel as oc
    text = tag.get("text") or ""
    cc = named_country(text)
    if cc not in oc.HOUSES or not re.search(r"\bclip\b", text, re.I):
        return None
    house = oc.HOUSES[cc]
    today = today or datetime.date.today()
    name = _asked_name(text)
    if not name or name.lower() in ("ohio", "the"):
        raise ValueError("Whose speech? Name the member (\"clip Andrew Brenner in the Ohio Senate on 2 December\").")
    first, last = cd.when(text, today)
    if first != last:
        raise ValueError("Which day? Give the floor session's date (\"clip %s in the Ohio Senate on 2 December\")."
                         % name)
    try:
        got = (find or oc.find)(cc, last, name)
    except (OSError, ValueError) as e:
        raise ValueError("The Ohio Channel didn't answer for the %s on %s (%s)." % (house, last.strftime("%-d %B"), e))
    if not got["sat"]:
        raise ValueError("The Ohio Channel has no %s floor session on %s." % (house, last.strftime("%-d %B")))
    if not got["turns"]:
        raise ValueError("I couldn't find %s given the floor in the %s on %s. Send the times instead (\"from 1:02:10 "
                         "to 1:05:00\") or the video file." % (name, house, last.strftime("%-d %B")))
    lo, hi, mp4 = max(got["turns"], key=lambda t: t[1] - t[0])
    who = got.get("who") or name
    cfg = (src if src is not None else sources()).get(cc) or {}
    try:
        party = _us_state_party(conn, cc, who) if conn is not None else ""
    except Exception:                                       # noqa: BLE001 - a store without the roster
        party = ""
    member = {"id": "", "name": who, "party": party or "", "seat": "", "house": "the " + house, "x": ""}
    clock = lambda s: "%d:%02d:%02d" % (int(s) // 3600, int(s) % 3600 // 60, int(s) % 60)
    req = {"kind": "isilive", "country": cc, "name": who, "member": member,
           "source": {"mp4": mp4}, "from_s": lo, "to_s": hi, "start_s": 0.0, "end_s": 0.0,
           "topics": cd.topic_words(text), "shapes": cd.shapes(text), "whole": cd.whole(text), "clean": cd.clean(text),
           "settings": settings(cc, cfg), "link": mp4, "date": last.isoformat()}
    req["found"] = "%s in the %s's floor session (The Ohio Channel), %s, %s to %s into the recording%s" % (
        who, house, last.strftime("%-d %B %Y"), clock(lo), clock(hi),
        " (%d turns: the longest)" % len(got["turns"]) if len(got["turns"]) > 1 else "") + warned(terms_warning(cfg))
    return req


def mi_floor(tag, conn, today=None, src=None, find=None, routed=None, **_):
    """A speech on the Michigan Senate's floor by name and day, found in the captions of the Senate's own Castus
    Cloud archive of the session (src/mi_video.py) -> the request. The archive's video host serves its recordings
    only in the United States (10 December 2026): with the US in-country route up (GEO_PROXY_US, on the Mini) the
    stretch is fetched through it; without it the answer is in words: the stretch found, and the file asked for.
    None when the message isn't about the Senate."""
    from src import clip_describe as cd
    from src import mi_video as mv
    text = tag.get("text") or ""
    cc = named_country(text)
    if cc not in mv.CHAMBERS or not re.search(r"\bclip\b", text, re.I):
        return None
    house = mv.CHAMBERS[cc]
    today = today or datetime.date.today()
    name = _asked_name(text)
    if not name or name.lower() in ("michigan", "the"):
        raise ValueError("Whose speech? Name the senator (\"clip Jim Runestad in the Michigan Senate on 25 June\").")
    first, last = cd.when(text, today)
    if first != last:
        raise ValueError("Which day? Give the session's date (\"clip %s in the Michigan Senate on 25 June\")." % name)
    try:
        got = (find or mv.find)(cc, last, name)
    except (OSError, ValueError) as e:
        raise ValueError("The Michigan Senate's archive didn't answer for %s (%s)." % (last.strftime("%-d %B"), e))
    if not got["sat"]:
        raise ValueError("The Senate's archive has no %s floor session on %s." % (house, last.strftime("%-d %B")))
    if not got["turns"]:
        raise ValueError("I couldn't find %s given the floor in the %s on %s. Send the video file instead."
                         % (name, house, last.strftime("%-d %B")))
    lo, hi, vid = max(got["turns"], key=lambda t: t[1] - t[0])
    cfg = (src if src is not None else sources()).get(cc) or {}
    clock = lambda s: "%d:%02d:%02d" % (int(s) // 3600, int(s) % 3600 // 60, int(s) % 60)
    if (routed or mv.routed)(vid):
        try:
            party = _us_state_party(conn, cc, name) if conn is not None else ""
        except Exception:                                       # noqa: BLE001 - a store without the roster
            party = ""
        member = {"id": "", "name": name, "party": party or "", "seat": "", "house": "the " + house, "x": ""}
        req = {"kind": "mi-senate", "country": cc, "name": name, "member": member,
               "source": {"video": vid}, "from_s": lo, "to_s": hi, "start_s": 0.0, "end_s": 0.0,
               "topics": cd.topic_words(text), "shapes": cd.shapes(text), "whole": cd.whole(text),
               "clean": cd.clean(text), "settings": settings(cc, cfg), "link": mv.PAGE % vid, "date": last.isoformat()}
        req["found"] = "%s in the %s's session (its Castus archive), %s, %s to %s into the recording%s" % (
            name, house, last.strftime("%-d %B %Y"), clock(lo), clock(hi),
            " (%d turns: the longest)" % len(got["turns"]) if len(got["turns"]) > 1 else "") + warned(terms_warning(cfg))
        return req
    raise ValueError(("%s has the floor in the %s's session on %s from %s to %s into the video%s (%s). Its video "
                      "host won't serve the recording here, so I can't fetch it: download it from that page (or ask "
                      "Senate TV for it) and send it to me with \"clip %s in the %s from %s to %s\".%s")
                     % (name, house, last.strftime("%-d %B %Y"), clock(lo), clock(hi),
                        " (the longest of %d turns)" % len(got["turns"]) if len(got["turns"]) > 1 else "",
                        mv.PAGE % vid, name, house, clock(lo), clock(hi), terms_warning(cfg)))


def us_sc_floor(tag, conn, today=None, src=None, find=None):
    """A speech on the South Carolina Senate's or House's floor by name and day, found in the Legislative Services
    Agency's own transcript of the session (src/us_sc_video.py). Its video host puts a browser check in front of
    automated downloads (6 December 2026), so the answer is in words: the stretch found, and the file asked for.
    None when the message isn't about either house."""
    from src import clip_describe as cd
    from src import us_sc_video as sv
    text = tag.get("text") or ""
    cc = named_country(text)
    if cc not in sv.HOUSES or not re.search(r"\bclip\b", text, re.I):
        return None
    house = "South Carolina " + sv.HOUSES[cc][1]
    today = today or datetime.date.today()
    name = _asked_name(text)
    if not name or name.lower() in ("south", "carolina", "the"):
        raise ValueError("Whose speech? Name the member (\"clip Richard Cash in the %s on 26 May\")." % house)
    first, last = cd.when(text, today)
    if first != last:
        raise ValueError("Which day? Give the floor session's date (\"clip %s in the %s on 26 May\")."
                         % (name, house))
    try:
        got = (find or sv.find)(cc, last, name)
    except (OSError, ValueError) as e:
        raise ValueError("The %s's archive didn't answer for %s (%s)." % (house, last.strftime("%-d %B"), e))
    if not got["sat"]:
        raise ValueError("The %s has no floor session on %s in its video archive." % (house, last.strftime("%-d %B")))
    if not got["turns"]:
        raise ValueError("I couldn't find %s given the floor in the %s's session on %s. Send the video file "
                         "instead." % (name, house, last.strftime("%-d %B")))
    lo, hi, _mp4, page = max(got["turns"], key=lambda t: t[1] - t[0])
    cfg = (src if src is not None else sources()).get(cc) or {}
    clock = lambda s: "%d:%02d:%02d" % (int(s) // 3600, int(s) % 3600 // 60, int(s) % 60)
    raise ValueError(("%s has the floor in the %s's session on %s from %s to %s into the video%s (%s). Its video "
                      "host turns away automated downloads, so I can't fetch it: download the MP4 from that page "
                      "and send it to me with \"clip %s in the %s from %s to %s\".%s")
                     % (name, house, last.strftime("%-d %B %Y"), clock(lo), clock(hi),
                        " (the longest of %d turns)" % len(got["turns"]) if len(got["turns"]) > 1 else "", page,
                        name, house, clock(lo), clock(hi), terms_warning(cfg)))


def nds_floor(tag, conn, today=None, src=None, find=None):
    """A speech in Niedersachsen's Landtag by name and day: Plenar-TV's own speaker timings, cut from its own
    stream (src/nds_plenartv.py; fair dealing, Chris 7 December 2026) -> the request, or None when the message
    isn't about the Landtag."""
    from src import clip_describe as cd
    from src import nds_plenartv as nv
    text = tag.get("text") or ""
    if named_country(text) != "de-ni" or not re.search(r"\bclip\b", text, re.I):
        return None
    today = today or datetime.date.today()
    name = _asked_name(text)
    if not name or name.lower() in ("the", "niedersachsen", "lower"):
        raise ValueError("Whose speech? Name the member (\"clip Julia Retzlaff in the Landtag Niedersachsen on 17 "
                         "November\").")
    first, last = cd.when(text, today)
    if first != last:
        raise ValueError("Which day? Give the sitting's date (\"clip %s in the Landtag Niedersachsen on 17 "
                         "November\")." % name)
    try:
        got = (find or nv.find)(last, name)
    except (OSError, ValueError) as e:
        raise ValueError("Plenar-TV didn't answer for %s (%s)." % (last.strftime("%-d %B"), e))
    if not got["sat"]:
        raise ValueError("The Landtag Niedersachsen didn't sit on %s." % last.strftime("%-d %B"))
    if not got["turns"]:
        raise ValueError("I couldn't find %s speaking in the Landtag Niedersachsen on %s. Send the video file "
                         "instead." % (name, last.strftime("%-d %B")))
    t = max(got["turns"], key=lambda t: t["end"] - t["start"])
    url, a, b = nv.window(t)
    cfg = (src if src is not None else sources()).get("de-ni") or {}
    member = {"id": "", "name": t["who"], "party": t["party"], "seat": "", "house": NAMES["de-ni"], "x": ""}
    clock = lambda s: "%d:%02d:%02d" % (int(s) // 3600, int(s) % 3600 // 60, int(s) % 60)
    n = len(got["turns"])
    req = {"kind": "nds-plenartv", "country": "de-ni", "name": t["who"], "member": member,
           "source": {"hls": url, "start": a, "end": b}, "from_s": a, "to_s": b, "start_s": 0.0, "end_s": 0.0,
           "topics": cd.topic_words(text), "shapes": cd.shapes(text), "whole": cd.whole(text), "clean": cd.clean(text),
           "settings": settings("de-ni", cfg), "link": nv.PAGE, "date": last.isoformat()}
    req["found"] = "%s%s in the Landtag Niedersachsen, %s (%s), %s to %s into the stream%s" % (
        t["who"], " (%s)" % t["party"] if t["party"] else "", last.strftime("%-d %B %Y"), t["item"] or "plenary",
        clock(a), clock(b), " (%d speeches: the longest)" % n if n > 1 else "") + warned(terms_warning(cfg))
    return req


def recapp_floor(tag, conn, today=None, src=None, find=None):
    """A speech in Zürich's Kantonsrat, Bern's Grosser Rat or another canton in recapp.HOSTS by name and day: the archive's own
    hand-marked speaker turn, cut from the sitting's MP4 (src/recapp.py) -> the request, or None when the message
    isn't about one of them."""
    from src import clip_describe as cd
    from src import recapp as rc
    text = tag.get("text") or ""
    cc = named_country(text)
    if cc not in rc.HOSTS or not re.search(r"\bclip\b", text, re.I):
        return None
    house = NAMES[cc]
    today = today or datetime.date.today()
    name = _asked_name(text)
    if not name or name.lower() in ("the", "zürich", "zurich", "bern", "basel", "thurgau", "valais", "wallis", "jura", "glarus"):
        raise ValueError("Whose speech? Name the member (\"clip Andreas Daurù in %s on 30 November\")." % house)
    first, last = cd.when(text, today)
    if first != last:
        raise ValueError("Which day? Give the sitting's date (\"clip %s in %s on 30 November\")." % (name, house))
    try:
        got = (find or rc.find)(cc, last, name)
    except (OSError, ValueError) as e:
        raise ValueError("%s's video archive didn't answer for %s (%s)." % (house[0].upper() + house[1:],
                                                                            last.strftime("%-d %B"), e))
    if not got["sat"]:
        raise ValueError("%s has no sitting on %s in its video archive." % (house[0].upper() + house[1:],
                                                                             last.strftime("%-d %B")))
    if not got["turns"]:
        raise ValueError("I couldn't find %s speaking in %s on %s. Send the video file instead."
                         % (name, house, last.strftime("%-d %B")))
    seg = max(got["turns"], key=lambda s: float(s["segmentEndTime"]) - float(s["segmentStartTime"]))
    lo, hi = rc.stretch(seg)
    cfg = (src if src is not None else sources()).get(cc) or {}
    who = rc.shown(cc, seg.get("deputyFullname")) or name
    party = (seg.get("politicalGroup") or "").split("|")[0].strip()
    member = {"id": "", "name": who, "party": party, "seat": "", "house": house, "x": ""}
    clock = lambda s: "%d:%02d:%02d" % (int(s) // 3600, int(s) % 3600 // 60, int(s) % 60)
    n = len(got["turns"])
    req = {"kind": "recapp", "country": cc, "name": who, "member": member,
           "source": {"mp4": seg["mediaURL"]}, "from_s": lo, "to_s": hi, "start_s": 0.0, "end_s": 0.0,
           "topics": cd.topic_words(text), "shapes": cd.shapes(text), "whole": cd.whole(text), "clean": cd.clean(text),
           "settings": settings(cc, cfg), "link": rc.HOSTS[cc] + "/shareparl?agendaItemUid=" + seg["agendaItemUid"],
           "date": last.isoformat()}
    req["found"] = "%s%s in %s, %s (%s), %s to %s into the sitting%s" % (
        who, " (%s)" % party if party else "", house, last.strftime("%-d %B %Y"), rc.item_title(seg) or "plenary",
        clock(lo), clock(hi), " (%d turns: the longest)" % n if n > 1 else "") + warned(terms_warning(cfg))
    return req


HEARD_MINISTERS = {"ca-nb", "ca-sk"}     # chambers heard on the Mini whose Speaker calls a minister by title


def member_of(roster, riding, name):
    """The roster's own name for the member sitting for `riding` ("Robert McKee" asked as "Rob McKee"), else `name`."""
    return next((n for n, r in roster if r == riding), name)


def isilive_floor(tag, conn, today=None, src=None, get=None, heard_words=None, ask=None, ridings=None,
                  cabinet_fn=None):
    """A member's speech in New Brunswick's or Nunavut's Legislature by name and day: the sitting's own MP4
    (src/isilive_video.py), heard on the Mini on first request (src/heard.py) and read for the Speaker's call
    by riding -> the request, or raises heard.Queued while the sitting is being heard; None when the message
    is about neither."""
    from src import clip_describe as cd
    from src import es_youtube as yt
    from src import heard
    from src import isilive_video as iv
    text = tag.get("text") or ""
    cc = named_country(text)
    if cc == "ca-terr" and re.search(r"\bnunavut\b", text, re.I):
        cc = "ca-nu"
    if cc not in iv.HOUSES or not re.search(r"\bclip\b", text, re.I) or yt.linked_quietly(text):
        return None
    house = iv.HOUSES[cc]
    today = today or datetime.date.today()
    name = _asked_name(text)
    if not name:
        raise ValueError("Whose speech? Name the member (\"clip <name> in %s on 4 December\")." % house)
    first, last = cd.when(text, today)
    if first != last:
        raise ValueError("Which day? Give the sitting's date (\"clip %s on 4 December, %s\")." % (name, house))
    roster = ridings if ridings is not None else _prov_ridings(conn, cc)
    riding = esm_match(roster, name)
    from src import us_committees as uc
    if cc == "ca-sk" and uc.asked(text):
        return _sk_committee(tag, conn, text, last, name, roster, riding, src, get or iv._get, heard_words, ask)
    if cc == "ca-nb" and uc.asked(text):
        return _nb_committee(tag, conn, text, last, name, roster, riding, src, get or iv._get, heard_words, ask)
    if not riding and cc in HEARD_MINISTERS:     # a minister the roster lists by another first name ("Robert McKee",
        from src import prov_ministers as pm     # the cabinet's "Rob McKee"): the one member of that surname
        if heard_words is None and pm.whose(pm.cabinet(cc), name):    # (tests, which hear their own words, fetch none)
            same = [r for n, r in roster if n.split()[-1:] == name.split()[-1:]]
            riding = same[0] if len(same) == 1 else None
    if not riding:
        raise ValueError("I couldn't find %s among the sitting members of %s, whose Speaker calls them by riding. "
                         "Give their full name as the Assembly lists it." % (name, house))
    supply = cc == "ca-bc" and uc.asked(text)        # BC's Committee of Supply (Committees A and C): its chair
    try:                                             # calls by riding as the Speaker does
        found = iv.sittings("ca-bc-supply" if supply else cc, last, get=get or iv._get)
    except OSError as e:
        raise ValueError("%s's webcasts didn't answer (%s)." % ("The " + house[4:], e))
    if not found:
        raise ValueError("%s has no %s on %s among its webcasts.%s" % (
            "The " + house[4:], "Committee of Supply meeting" if supply else "sitting", last.strftime("%-d %B"),
            " Its video archive moved to hansard.leg.bc.ca in December 2026 and so far holds the House to 6 May "
            "2026 and Committees A and C to 26 May, with no select committee yet: attach the video instead."
            if cc == "ca-bc" else ""))
    got, mp4, pending = [], found[0][1], None
    for k, url in found:          # every sitting that day is asked for before waiting (BC: morning and afternoon)
        words = (heard_words or heard.words)(k)
        if words is None:
            try:
                (ask or heard.ask)(k, {"url": iv.hear_url(url), "lang": "en"}, "%s's sitting of %s" % (
                    house, last.strftime("%-d %B")), tag=tag, seconds=None)
            except heard.Queued as q:
                pending = pending or q
            continue
        if cc == "ca-nu":       # "Member for Tununiq, Mr. Kunuk.": the riding or the surname heard
            member_name = next((n for n, r in roster if r == riding), name)
            mine = iv.turns_nu(words, member_name, riding, [r for _n, r in roster])
        else:
            mine = yt.turns_riding(words, riding, [r for _n, r in roster],       # BC's Speaker: "Member for
                                   called_only=cc != "ca-bc")                     # North Island." (no "I call")
        if cc in HEARD_MINISTERS and not supply and (cabinet_fn or heard_words is None):   # a minister called by title
            from src import prov_ministers as pm
            cab = (cabinet_fn or pm.cabinet)(cc) if cabinet_fn or pm.holds(cc, last) else {}
            who = pm.whose(cab, member_of(roster, riding, name))
            if who:
                mine = sorted(set(mine) | set(yt.turns_heard_minister(words, cab, who)))
        if mine and (not got or max(b - a for a, b in mine) > max(b - a for a, b in got)):
            got, mp4 = mine, url
    if not got and pending is not None:
        raise pending
    if not got:
        raise ValueError("I couldn't hear %s (the member for %s) called in %s's sitting of %s. Ministers are called "
                         "by office: send the times instead (\"from 1:02:10 to 1:05:00\")."
                         % (name, riding, house[4:], last.strftime("%-d %B")))
    lo, hi = max(got, key=lambda t: t[1] - t[0])
    cfg = (src if src is not None else sources()).get(cc) or {}
    member = {"id": "", "name": name, "party": "", "seat": riding, "house": house[4:], "x": ""}
    clock = lambda s: "%d:%02d:%02d" % (int(s) // 3600, int(s) % 3600 // 60, int(s) % 60)
    req = {"kind": "isilive", "country": cc, "name": name, "member": member,
           "source": {"mp4": mp4}, "from_s": lo, "to_s": hi, "start_s": 0.0, "end_s": 0.0,
           "topics": cd.topic_words(text), "shapes": cd.shapes(text), "whole": cd.whole(text), "clean": cd.clean(text),
           "settings": settings(cc, cfg), "link": mp4, "date": last.isoformat()}
    req["found"] = "%s (the member for %s) in %s%s, %s, %s to %s into the %s%s" % (
        name, riding, house, " (Committee of Supply)" if supply else "", last.strftime("%-d %B %Y"), clock(lo),
        clock(hi), "meeting" if supply else "sitting",
        " (%d turns: the longest)" % len(got) if len(got) > 1 else "") + warned(terms_warning(cfg))
    return req


QC_LEGISLATURE = datetime.date(2026, 12, 1)    # the 44th legislature's first sitting: today's roster holds from it
QC_MOST = 6        # a committee's sittings in one day heard for one request: each hearing's witness is its own video


def qc_com_floor(tag, conn, today=None, src=None, site=None, heard_words=None, ask=None, ridings=None):
    """A member's turn in one of Quebec's National Assembly committees by name and day (src/qc_committees.py): the
    sitting's own MP4 from the Assembly's archive, heard on the Mini on first request and read for the chair's call
    by riding (es_youtube.turns_qc) -> the request, or raises heard.Queued; None when the message is not about a
    Quebec committee."""
    from src import clip_describe as cd
    from src import es_youtube as yt
    from src import heard
    from src import qc_committees as qc
    from src import us_committees as uc
    text = tag.get("text") or ""
    if named_country(text) != "ca-qc" or not re.search(r"\bclip\b", text, re.I) or yt.linked_quietly(text) or not (
            uc.asked(text) or re.search(r"\bcommission\b", text, re.I)):
        return None
    today = today or datetime.date.today()
    name = _asked_name(text)
    if not name:
        raise ValueError("Whose speech? Name the member (\"clip <name> at Quebec's health committee on 2 June\").")
    first, last = cd.when(text, today)
    if first != last:
        raise ValueError("Which day? Give the committee sitting's date (\"clip %s at Quebec's health committee on "
                         "2 June\")." % name)
    roster = ridings if ridings is not None else _prov_ridings(conn, "ca-qc")
    riding = esm_match(roster, name)
    if not riding:
        raise ValueError("I couldn't find %s among the sitting members of Quebec's National Assembly, whose committee "
                         "chairs call them by riding. Give their full name as the Assembly lists it." % name)
    name = next(n for n, r in roster if r == riding)
    site = site or qc.Site()
    try:
        found = qc.chosen(qc.meetings(site.search(last)), text, name)
    except (OSError, ValueError) as e:
        raise ValueError("Quebec's National Assembly video archive didn't answer (%s)." % e)
    if not found:
        raise ValueError("Quebec's National Assembly has no committee sitting on %s in its video archive." % last.strftime("%-d %B"))
    got, pending, used = [], None, None
    for m in found[:QC_MOST]:
        key = "ca-qc-com-%s" % m["id"]
        words = (heard_words or heard.words)(key)
        if words is None:
            try:
                url = qc.media(site.get(m["url"]))
                if not url:
                    continue
                (ask or heard.ask)(key, {"url": url, "lang": "fr"}, "Quebec's %s committee sitting of %s" % (
                    m["committee"], last.strftime("%-d %B")), tag=tag, seconds=None)
            except heard.Queued as q:
                pending = pending or q
            except OSError:
                continue
            continue
        mine = qc.turns(words, riding, [r for _n, r in roster])
        if mine and (not got or max(b - a for a, b in mine) > max(b - a for a, b in got)):
            got, used = mine, m
    if not got and pending is not None:
        raise pending
    if not got:
        raise ValueError("I couldn't hear %s (the member for %s) called in Quebec's %s committee on %s (%s). Send the "
                         "times instead (\"from 1:02:10 to 1:05:00\")." % (
                             name, riding, found[0]["committee"], last.strftime("%-d %B"),
                             ", ".join(sorted({m["committee"] for m in found}))))
    url = qc.media(site.get(used["url"]))
    lo, hi = max(got, key=lambda t: t[1] - t[0])
    cfg = (src if src is not None else sources()).get("ca-qc") or {}
    clock = lambda s: "%d:%02d:%02d" % (int(s) // 3600, int(s) % 3600 // 60, int(s) % 60)
    req = {"kind": "isilive", "country": "ca-qc", "name": name,
           "member": {"id": "", "name": name, "party": "", "seat": riding, "house": "National Assembly of Quebec", "x": ""},
           "source": {"mp4": url}, "from_s": lo, "to_s": hi, "start_s": 0.0, "end_s": 0.0,
           "topics": cd.topic_words(text), "shapes": cd.shapes(text), "whole": cd.whole(text), "clean": cd.clean(text),
           "settings": settings("ca-qc", cfg), "link": used["url"], "date": last.isoformat()}
    req["found"] = "%s (the member for %s) in Quebec's %s committee, %s (%s), %s to %s into the sitting%s" % (
        name, riding, used["committee"], last.strftime("%-d %B %Y"), re.sub(r"<[^>]+>|\s+", " ", used["title"]).strip(" •\u2002")[:120],
        clock(lo), clock(hi), " (%d turns: the longest)" % len(got) if len(got) > 1 else "") + (
        ". This sitting is from before the present legislature (1 December 2026), and the chair calls by riding: the "
        "member for %s then may be someone else, so check who is speaking" % riding if last < QC_LEGISLATURE else ""
    ) + warned(terms_warning(cfg))
    return req


def _sk_committee(tag, conn, text, day, name, roster, riding, src, get, heard_words, ask):
    """A member's turn in one of Saskatchewan's standing committees (src/isilive_video.py: sk_committee, turns_sk)."""
    from src import clip_describe as cd
    from src import heard
    from src import isilive_video as iv
    if not riding:
        raise ValueError("I couldn't find %s among the sitting members of Saskatchewan's Assembly. Give their full name." % name)
    name = next(n for n, r in roster if r == riding)
    try:
        where, key, url = iv.sk_committee(day, text.replace(name, " "), get)
    except OSError as e:
        raise ValueError("Saskatchewan's archive didn't answer (%s)." % e)
    label = "Saskatchewan's %s meeting of %s" % (where, day.strftime("%-d %B"))
    words = (heard_words or heard.words)(key)
    if words is None:
        (ask or heard.ask)(key, {"url": url, "lang": "en"}, label, tag=tag, seconds=None)
        return None
    got, there = iv.turns_sk(words, name, [n for n, _r in roster])
    if not got:
        raise ValueError("I couldn't hear %s called in %s%s. Send the times instead (\"from 1:02:10 to 1:05:00\")." % (
            name, label, ", whose chair introduced %s" % ", ".join(there) if there else ""))
    lo, hi, said = max(got, key=lambda t: t[1] - t[0])
    cfg = (src if src is not None else sources()).get("ca-sk") or {}
    clock = lambda s: "%d:%02d:%02d" % (int(s) // 3600, int(s) % 3600 // 60, int(s) % 60)
    req = {"kind": "isilive", "country": "ca-sk", "name": name,
           "member": {"id": "", "name": name, "party": "", "seat": riding, "house": "the Legislative Assembly of Saskatchewan", "x": ""},
           "source": {"mp4": url}, "from_s": lo, "to_s": hi, "start_s": 0.0, "end_s": 0.0,
           "topics": cd.topic_words(text), "shapes": cd.shapes(text), "whole": cd.whole(text), "clean": cd.clean(text),
           "settings": settings("ca-sk", cfg), "link": url, "date": day.isoformat()}
    req["found"] = ("%s (the member for %s) in Saskatchewan's %s, %s, %s to %s into the meeting%s. The name was heard as \"%s\", and "
                    "nobody calls the minister who answers: check who is speaking and where it ends" % (
                        name, riding, where, day.strftime("%-d %B %Y"), clock(lo), clock(hi),
                        " (%d turns: the longest)" % len(got) if len(got) > 1 else "", said)) + warned(terms_warning(cfg))
    return req


def _nb_committee(tag, conn, text, day, name, roster, riding, src, get, heard_words, ask):
    """A member's turn in one of New Brunswick's committees (src/isilive_video.py: nb_committee, turns_nb_com)."""
    from src import clip_describe as cd
    from src import heard
    from src import isilive_video as iv
    if not riding:
        raise ValueError("I couldn't find %s among the sitting members of New Brunswick's Legislature. Give their full "
                         "name." % name)
    name = next(n for n, r in roster if r == riding)
    try:
        where, key, url = iv.nb_committee(day, text.replace(name, " "), get)
    except OSError as e:
        raise ValueError("New Brunswick's webcasts didn't answer (%s)." % e)
    label = "New Brunswick's %s meeting of %s" % (where, day.strftime("%-d %B"))
    words = (heard_words or heard.words)(key)
    if words is None:
        (ask or heard.ask)(key, {"url": url, "lang": "en"}, label, tag=tag, seconds=None)
        return None
    got = iv.turns_nb_com(words, name, [n for n, _r in roster])
    if not got:
        raise ValueError("I couldn't hear %s called in %s (the chair calls \"Mr. Lee.\"; a surname two members share "
                         "isn't read). Send the times instead (\"from 1:02:10 to 1:05:00\")." % (name, label))
    lo, hi, said = max(got, key=lambda t: t[1] - t[0])
    cfg = (src if src is not None else sources()).get("ca-nb") or {}
    clock = lambda s: "%d:%02d:%02d" % (int(s) // 3600, int(s) % 3600 // 60, int(s) % 60)
    req = {"kind": "isilive", "country": "ca-nb", "name": name,
           "member": {"id": "", "name": name, "party": "", "seat": riding, "house": "the Legislative Assembly of New Brunswick", "x": ""},
           "source": {"mp4": url}, "from_s": lo, "to_s": hi, "start_s": 0.0, "end_s": 0.0,
           "topics": cd.topic_words(text), "shapes": cd.shapes(text), "whole": cd.whole(text), "clean": cd.clean(text),
           "settings": settings("ca-nb", cfg), "link": url, "date": day.isoformat()}
    req["found"] = ("%s (the member for %s) in New Brunswick's %s, %s, %s to %s into the meeting%s. The name was heard as "
                    "\"%s\", and witnesses answer without being called: check who is speaking and where it ends" % (
                        name, riding, where, day.strftime("%-d %B %Y"), clock(lo), clock(hi),
                        " (%d turns: the longest)" % len(got) if len(got) > 1 else "", said)) + warned(terms_warning(cfg))
    return req


def us_la_floor(tag, conn, today=None, src=None, get=None, heard_words=None, ask=None):
    """A member's speech in Louisiana's House or Senate by name and day: the floor session's own MP4s
    (src/us_la_video.py), heard on the Mini on first request (src/heard.py) and read for the chair's
    recognition by name -> the request, or raises heard.Queued while the session is being heard; None when
    the message is about neither chamber."""
    from src import clip_describe as cd
    from src import es_youtube as yt
    from src import heard
    from src import us_committees as uc
    from src import us_la_video as la
    text = tag.get("text") or ""
    cc = named_country(text)
    if cc not in la.HOUSES or not re.search(r"\bclip\b", text, re.I) or yt.linked_quietly(text) or uc.asked(text):
        return None
    house = la.HOUSES[cc][0]
    today = today or datetime.date.today()
    name = _asked_name(text)
    if not name:
        raise ValueError("Whose speech? Name the member (\"clip <name> in the %s on 5 May\")." % house)
    first, last = cd.when(text, today)
    if first != last:
        raise ValueError("Which day? Give the floor session's date (\"clip %s in the %s on 5 May\")." % (name, house))
    try:
        parts = la.sitting(cc, last, get=get or la._get)
    except OSError as e:
        raise ValueError("The %s's video archive didn't answer (%s)." % (house, e))
    if not parts:
        raise ValueError("The %s has no floor session on %s in its video archive." % (house, last.strftime("%-d %B")))
    label = "the %s's floor session of %s" % (house, last.strftime("%-d %B"))
    heard_all, queued = [], None
    for n, mp4 in enumerate(parts):
        k = la.key(cc, last, n)
        words = (heard_words or heard.words)(k)
        if words is None:
            try:
                (ask or heard.ask)(k, {"url": mp4, "lang": "en"},
                                   label + (" (part %d)" % (n + 1) if len(parts) > 1 else ""), tag=tag, seconds=None)
            except heard.Queued as e:       # every unheard part queued at once; the first message answers
                queued = queued or e
            continue
        heard_all.append((mp4, words))
    if queued:
        raise queued
    got = [(t[1] - t[0], t, mp4) for mp4, words in heard_all for t in yt.turns_en(words, name)]
    if not got:
        raise ValueError("I couldn't hear %s recognised in %s. Send the times instead (\"from 1:02:10 to "
                         "1:05:00\")." % (name, label))
    _n, (lo, hi), mp4 = max(got, key=lambda g: g[0])
    cfg = (src if src is not None else sources()).get(cc) or {}
    member = {"id": "", "name": name, "party": "", "seat": "", "house": house, "x": ""}
    clock = lambda s: "%d:%02d:%02d" % (int(s) // 3600, int(s) % 3600 // 60, int(s) % 60)
    part = parts.index(mp4)
    req = {"kind": "isilive", "country": cc, "name": name, "member": member,
           "source": {"mp4": mp4}, "from_s": lo, "to_s": hi, "start_s": 0.0, "end_s": 0.0,
           "topics": cd.topic_words(text), "shapes": cd.shapes(text), "whole": cd.whole(text), "clean": cd.clean(text),
           "settings": settings(cc, cfg), "link": mp4, "date": last.isoformat()}
    req["found"] = "%s in the %s, %s, %s to %s into the %s%s" % (
        name, house, last.strftime("%-d %B %Y"), clock(lo), clock(hi),
        "session" if len(parts) == 1 else "session's part %d" % (part + 1),
        " (%d turns: the longest)" % len(got) if len(got) > 1 else "") + warned(terms_warning(cfg))
    return req


def tas_floor(tag, conn, today=None, src=None, exists=None, heard_words=None, ask=None, **_):
    """A member's speech in the Parliament of Tasmania by name and day: the House's own MP4s on its media host
    (src/au_tas_video.py; the Chamber Proceedings pages sit behind a challenge we never pass), heard on the Mini
    on first request (src/heard.py) and read for the chair's call by name -> the request, or raises heard.Queued
    while the sitting is being heard; None when the message isn't about Tasmania. "Council" or "Legislative
    Council" in the message means the Council, otherwise the House of Assembly."""
    from src import au_tas_video as tv
    from src import clip_describe as cd
    from src import es_youtube as yt
    from src import heard
    text = tag.get("text") or ""
    if named_country(text) != "au-tas" or not re.search(r"\bclip\b", text, re.I) or yt.linked_quietly(text):
        return None
    house = "lc" if re.search(r"\b(legislative )?council\b|\bmlc\b", text, re.I) else "ha"
    label_house = tv.HOUSES[house][0]
    today = today or datetime.date.today()
    name = _asked_name(text)
    if not name or name.lower() in ("tasmania", "tasmanian", "the"):
        raise ValueError("Whose speech? Name the member (\"clip Rosalie Woodruff in the Tasmanian House of "
                         "Assembly on 26 November\").")
    first, last = cd.when(text, today)
    if first != last:
        raise ValueError("Which day? Give the sitting's date (\"clip %s in the Tasmanian %s on 26 November\")."
                         % (name, label_house))
    try:
        parts = tv.sitting(house, last, exists=exists)
    except OSError as e:
        raise ValueError("The Parliament of Tasmania's video host didn't answer (%s)." % e)
    if not parts:
        raise ValueError("The %s has no video for %s (it didn't sit, or the video isn't up yet)."
                         % (label_house, last.strftime("%-d %B")))
    label = "the Tasmanian %s's sitting of %s" % (label_house, last.strftime("%-d %B"))
    heard_all, queued = [], None
    for n, mp4 in enumerate(parts):
        k = tv.key(house, last, n)
        words = (heard_words or heard.words)(k)
        if words is None:
            try:
                (ask or heard.ask)(k, {"url": mp4, "lang": "en"},
                                   label + (" (part %d)" % (n + 1) if len(parts) > 1 else ""), tag=tag, seconds=None)
            except heard.Queued as e:       # every unheard part queued at once; the first message answers
                queued = queued or e
            continue
        heard_all.append((mp4, words))
    if queued:
        raise queued
    got = [(t[1] - t[0], t, mp4) for mp4, words in heard_all for t in yt.turns_en(words, name, marker=tv.mark_called)]
    if not got:
        raise ValueError("I couldn't hear %s called in %s. Send the times instead (\"from 1:02:10 to "
                         "1:05:00\")." % (name, label))
    _n, (lo, hi), mp4 = max(got, key=lambda g: g[0])
    cfg = (src if src is not None else sources()).get("au-tas") or {}
    member = {"id": "", "name": name, "party": "", "seat": "", "house": "the Tasmanian " + label_house, "x": ""}
    clock = lambda s: "%d:%02d:%02d" % (int(s) // 3600, int(s) % 3600 // 60, int(s) % 60)
    part = parts.index(mp4)
    req = {"kind": "isilive", "country": "au-tas", "name": name, "member": member,
           "source": {"mp4": mp4}, "from_s": lo, "to_s": hi, "start_s": 0.0, "end_s": 0.0,
           "topics": cd.topic_words(text), "shapes": cd.shapes(text), "whole": cd.whole(text), "clean": cd.clean(text),
           "settings": settings("au-tas", cfg), "link": mp4, "date": last.isoformat()}
    req["found"] = "%s in the Tasmanian %s, %s, %s to %s into the %s%s" % (
        name, label_house, last.strftime("%-d %B %Y"), clock(lo), clock(hi),
        "sitting" if len(parts) == 1 else "sitting's part %d" % (part + 1),
        " (%d turns: the longest)" % len(got) if len(got) > 1 else "") + warned(terms_warning(cfg))
    return req


def _mx_alone(conn, given, surname):
    """True when exactly one deputy of the current legislature has both this given name and this surname (the
    roster lists surnames first: "Márquez Alcalá Laura Cristina"); False with no roster."""
    if conn is None:
        return False
    try:
        rows = conn.execute("SELECT name FROM mx_members WHERE legislature = (SELECT max(legislature) FROM mx_members)").fetchall()
    except Exception:                                   # noqa: BLE001 - a store without the roster
        return False
    want = {_fold_name(given), _fold_name(surname)}
    return sum(1 for (n,) in rows if want <= {_fold_name(w) for w in (n or "").split()}) == 1


def _fold_name(word):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFKD", word.lower()) if c.isalpha())


def us_heard_floor(tag, conn, today=None, src=None, get=None, heard_words=None, ask=None, **_):
    """A member's speech on a US state chamber's floor from its own video archive (src/us_floor_video.py:
    Colorado's House and Senate on Sliq, the Texas Senate's archive) by name and day: the session's HLS, heard on
    the Mini on first request (src/heard.py) and read for the chair's recognition by name -> the request, or
    raises heard.Queued while it is heard; None for other chambers."""
    from src import ars_video as av
    from src import clip_describe as cd
    from src import es_youtube as yt
    from src import heard
    from src import sonomix as sx
    from src import us_committees as uc
    from src import us_floor_video as uv
    from src import us_places as up
    from src import gr_video as gr
    from src import it_camera_committees as icc
    from src import mx_canal_committees as mk
    from src import pl_sejm_committees as pk
    from src import pt_artv_committees as ptc
    from src import zg_video as zg
    text = tag.get("text") or ""
    cc = named_country(text)
    if cc == "pl" and pk.asked(text):
        cc = "pl-kom"                   # the Sejm's committees, heard on the Mini (20 December 2026)
    if cc == "it" and icc.asked(text) and not re.search(r"\bsenat", text, re.I):
        cc = "it-cam-com"               # the Chamber's committees, heard on the Mini (20 December 2026)
    if cc == "pt" and ptc.asked(text):
        cc = "pt-com"                   # the Assembleia's committees on ARTV, heard on the Mini (20 December 2026)
    if cc == "mx" and mk.asked(text):
        cc = "mx-com"                   # the Mexican Congress's committees on the Canal, heard on the Mini
    other = cc in uc.ELSEWHERE and uc.asked(text)    # their floors are other lanes'
    if cc not in uv.HOUSES and cc not in av.HOUSES and cc not in sx.HOUSES and cc not in zg.HOUSES and cc not in gr.HOUSES and cc not in pk.HOUSES and cc not in mk.HOUSES and cc not in icc.HOUSES and cc not in ptc.HOUSES and not other or not re.search(r"\bclip\b", text, re.I) \
            or yt.linked_quietly(text):
        return None
    mod = av if cc in av.HOUSES else sx if cc in sx.HOUSES else zg if cc in zg.HOUSES else gr if cc in gr.HOUSES else pk if cc in pk.HOUSES else mk if cc in mk.HOUSES else icc if cc in icc.HOUSES else ptc if cc in ptc.HOUSES else uv     # Zug; Graubünden by its minute-takers' marks; Vaud, Fribourg, Neuchâtel; or the Sicilian Assembly's own archive (src/ars_video.py), in Italian
    lang = getattr(mod, "LANG", "en")
    house = uc.ELSEWHERE[cc] if other else mod.HOUSES[cc]
    today = today or datetime.date.today()
    name = _asked_name(text)
    if not name:
        raise ValueError("Whose speech? Name the member (\"clip <name> in the %s on 5 May\")." % house)
    first, last = cd.when(text, today)
    if first != last:
        raise ValueError("Which day? Give the floor session's date (\"clip %s in the %s on 5 May\")." % (name, house))
    if cc == "us-nc-house" and get is None and not uc.asked(text) and (today - last).days <= 21:     # its YouTube keeps the last few, in picture
        try:
            return es_yt_floor(tag, conn, today=today, src=src)
        except heard.Queued:
            raise
        except ValueError:
            pass
    committee = ""                  # most of these archives have the committees too
    room = mod is uv and cc not in uv.MT_FLOOR and uc.asked(text)
    if room and not uc.covers(cc):
        raise ValueError("I can only clip the floor of the %s by name, not its committees. Send the video's link and the "
                         "times, or attach the file." % house)
    try:
        if mod is uv and cc in uv.MT_FLOOR:
            committee, code, parts = uv.mt_sitting(cc, last, text.replace(name, " "), **({"call": get} if get else {}))
        elif room:
            committee, code, parts = uc.sitting(cc, last, text.replace(name, " "), get or uv._get)
        else:
            parts = mod.sitting(cc, last, get=get or mod._get, **dict(
                {"asked": name} if getattr(mod, "BY_MEMBER", False) else {},
                **({"text": text.replace(name, " ")} if getattr(mod, "BY_TEXT", False) else {})))
    except OSError as e:
        raise ValueError("The %s's video archive didn't answer (%s)." % (house, e))
    except uv.Told:
        raise
    except ValueError as e:
        raise ValueError("The %s's video archive didn't answer (%s)." % (house, e))
    if committee:
        if not parts:
            raise ValueError("Montana's video archive has no recording of the %s on %s." % (
                committee, last.strftime("%-d %B")))
        house = committee if room else "Montana " + committee
    if not parts:
        raise ValueError("The %s has no floor session on %s in its video archive." % (house, last.strftime("%-d %B")))
    label = "the %s's %s of %s" % (house, "sitting" if mod is not uv else "meeting" if committee else "floor session",
                                   last.strftime("%-d %B"))
    given = _times_given(text, len(parts))      # "from 1:02:10 to 1:05:00": cut without hearing the session
    hour = uv.hour_asked(text) if mod is uv and cc in uv.BY_HOUR else None     # Idaho: an hour at a time
    if hour:
        label += " (hour %d)" % hour
    heard_all, queued = [], None
    for n, (url, secs, _title) in enumerate([] if given else parts):
        k = (mod.key_of(cc, url) if hasattr(mod, "key_of") else mod.key(cc + ("-" + code if committee else ""), last, n)) + (
            "-h%d" % hour if hour else "")
        words = uc.CAPTIONED.get(url) or (heard_words or heard.words)(k)
        if words is None:
            try:
                span = {"span": [(hour - 1) * 3600, hour * 3600]} if hour else {}
                secs = 3600.0 if hour else secs
                (ask or heard.ask)(k, dict(uc.HEAR.get(url) or {"url": getattr(mod, "hear_url", str)(url)}, lang=lang, **span),
                                   label + (" (part %d)" % (n + 1) if len(parts) > 1 else ""), tag=tag, seconds=secs)
            except heard.Queued as e:       # every unheard part queued at once; the first message answers
                queued = queued or e
            continue
        heard_all.append((n, url, [(t + (hour - 1) * 3600, w) for t, w in words] if hour else words))
    if queued:
        raise queued
    if room and cc.startswith("us-ms-") and not given:
        mine = "senate" if cc.endswith("-sen") else "house"
        own = [h for h in heard_all if uc.sat_as(h[2]) in (mine, "")]
        if heard_all and not own:
            raise ValueError("That was the other chamber's: in %s the members are addressed as %s. Name the %s instead." % (
                label, "senators" if mine == "house" else "representatives", "Mississippi Senate" if mine == "house" else "Mississippi House"))
        heard_all = own
    montana = mod is uv and (cc in uv.MT_FLOOR or room)      # read against a roster, as Montana's are
    party, note = "", ""
    if montana:                             # called by name; a sponsor's answer is called by nobody
        from src import us_mt_turns as mt
        call = get or uv._mt_call
        roster = uc.sitting_members(uc.members(conn, cc), cc, committee, name) if room else uv.mt_members(last, call)
        turns, others, heard_as = [], [], {}
        for n, url, words in heard_all:
            mine, who, others = mt.turns(words, name, [m["name"] for m in roster])
            turns += [(n, url, words, t[:2]) for t in mine]
            heard_as.update({(n,) + t[:2]: t[2] for t in mine})
            name = who
        party = next((PARTY_US.get(m["party"], m["party"]) for m in roster if m["name"] == name), "")
    if room and turns and not given:
        strict = cc in uc.CA or cc in uc.TUBE or cc == "us-va-house"
        chamber = next((m.get("chamber") for m in roster if m["name"] == name), "") if montana else ""
        sure = [t for t in turns if not uc.in_roll(t[2], t[3][0]) and (not strict or uc.opens(t[2], t[3][0]))
                and not uc.other_house(t[2], t[3][0], chamber)]
        if not sure:
            raise ValueError("%s is named in %s at %s, but I can't tell from the words that they were given the floor. "
                             "Send the times of the one you want (\"from 1:02:10 to 1:05:00\")." % (name, label, ", ".join(
                                 "%d:%02d:%02d" % (int(t[3][0]) // 3600, int(t[3][0]) % 3600 // 60, int(t[3][0]) % 60) for t in turns[:12])))
        turns = sure
    if room and not turns and cc in up.HOUSES:       # West Virginia's chairs say "the Senator from Greenbrier" in committee too
        montana, note = False, ""
    by_place = mod is uv and cc in up.HOUSES and not montana
    if by_place:                            # the chair calls members by place ("Lady from Jackson")
        member = up.find(up.members(cc, last), name)
        if not member:
            raise ValueError("I couldn't find %s among the members of the %s on %s. Give their full name." % (
                name, house, last.strftime("%-d %B %Y")))
        name, perhaps, turns = member["name"], [], []
        for n, url, words in heard_all:
            sure, maybe = up.turns(words, cc, member, last)
            turns += [(n, url, words, t) for t in sure]
            perhaps += [(n, t) for t in maybe]
        if not given and not turns and perhaps:
            at = lambda s: "%d:%02d:%02d" % (int(s) // 3600, int(s) % 3600 // 60, int(s) % 60)
            raise ValueError("The %s's chair %s, and each call that fits %s fits others too. Send "
                             "the times of the one you want: %s." % (
                                 house, "gives surnames" if cc == "us-nc-house" else "calls members by place", name, "; ".join(
                                 "%s%s to %s" % ("part %d, " % (n + 1) if len(parts) > 1 else "", at(a), at(b))
                                 for n, (a, b) in perhaps[:12])))
    county = ""                             # "Keith Bell of Kaufman": the Texas House's own way to tell two Bells apart
    if mod is uv and cc == "us-tx-house":
        m = re.search(re.escape(name) + r" of ([A-Z][\w ]+?) (?:in|from) the\b", text)
        county = m.group(1) if m else ""
    marker = yt.mark_facolta if mod is av else getattr(mod, "marker", lambda _cc: None)(cc)
    if given:
        turns = [(given[0], parts[given[0]][0], [], given[1:])]
    elif montana or by_place:
        pass
    elif mod in (sx, zg, gr):
        turns = []
        for n, url, words in heard_all:
            for lo_, hi_, by_ear in mod.turns(words, name, url):
                turns.append((n, url, words, (lo_, hi_)))
                if by_ear and "heard as" not in note:
                    note += ". The name was heard as \"%s\": check it's the right member" % by_ear
    else:
        turns = [(n, url, words, t) for n, url, words in heard_all for t in yt.turns_en(words, name, marker=marker)]
        if not turns and cc == "mx-com" and len(name.split()) >= 3:
            # a Mexican chair gives the first surname alone: "la diputada Laura Hernández" for Laura Hernández García,
            # "la diputada Cristina Márquez" for Laura Cristina Márquez Alcalá (20 December 2026)
            short = " ".join(name.split()[:-1])
            turns = [(n, url, words, t) for n, url, words in heard_all for t in yt.turns_en(words, short, marker=marker)]
            parts = name.split()
            if not turns and len(parts) == 4 and _mx_alone(conn, parts[1], parts[2]):
                # the second given name and the first surname: "la diputada Cristina Márquez" for Laura Cristina
                # Márquez Alcalá (21 December 2026), only where no other deputy has both
                short = " ".join(parts[1:3])
                turns = [(n, url, words, t) for n, url, words in heard_all for t in yt.turns_en(words, short, marker=marker)]
                if turns:
                    note += ". The chair called the member \"%s\": check it's the right member" % short
    if mod is uv and cc == "us-tx-house" and not given:
        places = [uv.txh_place(words, name, t[0]) for _n, _u, words, t in turns]
        told = sorted({p for p in places if p})
        if county:
            turns = [t for t, p in zip(turns, places) if p.lower() == county.lower()]
        elif len(told) > 1:
            raise ValueError("The chair called more than one member of that surname in %s: %s. Say which (\"clip %s of "
                             "%s in the Texas House on ...\")." % (label, ", ".join(
                                 "%s of %s" % (name.split()[-1], p) for p in told), name, told[0]))
        elif told:
            note += ". The chair said \"%s of %s\", as another member has that surname: check it's the right one" % (
                name.split()[-1], told[0])
    if mod is av and not given:      # ended at the chair's thanks, before the Assessore answers
        turns = [(n, url, words, (lo_, av.thanked(words, name, lo_, hi_))) for n, url, words, (lo_, hi_) in turns]
    got = [(t[1] - t[0], t, n, url) for n, url, _w, t in turns]
    if not got:
        raise ValueError("I couldn't hear %s recognised in %s. Send the times instead (\"from 1:02:10 to "
                         "1:05:00\")." % (name, label))
    if room and not given:                  # a turn that ran on past the next witnesses yields to one the chair ended
        got = [g for g in got if g[0] <= uc.LONGEST] or got
    _len, (lo, hi), part, url = max(got, key=lambda g: g[0])
    if room and not given and hi - lo > uc.LONGEST:
        hi = lo + uc.LONGEST
        note += ". I couldn't hear where it ends, so it's held to %d minutes" % (uc.LONGEST // 60)
    cfg = (src if src is not None else sources()).get(cc) or {}
    if montana and not given:
        if committee:
            note += ". In committee nobody calls a witness who answers, so the end may take in some of an answer: " \
                    "check it"
        if heard_as.get((part, lo, hi)):
            note += ". The name was heard as \"%s\": check it's the right member" % heard_as[(part, lo, hi)]
        if others:
            note += ". %s sat in that session too, and the chair often gives the surname alone: check it's the " \
                    "right one" % " and ".join(others)
    try:
        party = (party if montana else _ars_party(last, name, get or av._get) if mod is av
                 else _us_state_party(conn, cc, name) if conn is not None else "")
    except Exception:                                       # noqa: BLE001 - a store without the roster
        party = ""
    if cc in ("it-cam-com", "pl-kom", "mx-com", "pt-com"):       # 20 December 2026: "la collega Pastorella, la collega Casu, ..."
        note += ". In committee the chair often names several members at once and the next speaks without a handover, " \
                "so the end may run into the next speaker: check it"
    if mod is uv and cc == "us-nc-house":
        note += ". Sound only: the House keeps no picture of it, so the clip shows the sound's waveform"
    member = {"id": "", "name": name, "party": party or "", "seat": "", "house": "the " + house, "x": ""}
    clock = lambda s: "%d:%02d:%02d" % (int(s) // 3600, int(s) % 3600 // 60, int(s) % 60)
    req = {"kind": "isilive", "country": cc, "name": name, "member": member,
           "source": {"mp4": url}, "from_s": lo, "to_s": hi, "start_s": 0.0, "end_s": 0.0,
           "topics": cd.topic_words(text), "shapes": cd.shapes(text), "whole": cd.whole(text), "clean": cd.clean(text),
           "settings": settings(cc, cfg), "date": last.isoformat(),
           "link": uv.mt_page(url) if mod is uv and cc in uv.MT_FLOOR else url}
    tube = re.match(r"https://www\.youtube\.com/watch\?v=([\w-]{11})$", url)
    if tube:                                    # Pennsylvania's House committees; its Senate's are on Vimeo
        req.update({"kind": "es-youtube", "video": tube.group(1), "link": "%s&t=%ds" % (url, lo)})
    elif url.startswith("https://player.vimeo.com/"):
        req.update({"kind": "utleg", "source": {"vimeo": url}})
    elif "/playManifest/entryId/" in url:       # The Florida Channel's
        req.update({"kind": "flchannel", "source": {"entry": re.search(r"/entryId/(\w+)", url).group(1)}})
    if mod is uv and cc == "us-nc-house":       # the House's own sound, not its YouTube
        req["settings"]["post_credit"] = "Audio: " + house
    req["found"] = "%s in the %s, %s, %s to %s into the %s%s" % (
        name, house, last.strftime("%-d %B %Y"), clock(lo), clock(hi),
        ("sitting" if mod is not uv else "session") if len(parts) == 1
        else "%s's part %d" % ("sitting" if mod is not uv else "session", part + 1),
        " (%d turns: the longest)" % len(got) if len(got) > 1 else "") + note + warned(terms_warning(cfg))
    return req


def _times_given(text, parts):
    """(part, from, to) when the message gives the stretch's times into the session ("part 2 from 1:02:10 to
    1:05:00"), else None."""
    from src import es_video as ev
    times = [ev.offset(t) for t in re.findall(r"(?<![\d:])(\d{1,2}:\d\d(?::\d\d)?)(?![\d:])", text)]
    if len(times) < 2:
        return None
    lo, hi = times[:2]
    if not 0 < hi - lo <= 1800:
        raise ValueError("The end has to come after the start, and within half an hour of it.")
    m = re.search(r"\bpart (\d)\b", text, re.I)
    part = int(m.group(1)) if m else 1
    if not 1 <= part <= parts:
        raise ValueError("That session has %d part%s." % (parts, "" if parts == 1 else "s"))
    return part - 1, lo, hi


def _ars_party(day, name, get):
    """The member's group from the Sicilian Assembly's banca dati for the day's sitting (its speakers)."""
    from src import ars_video as av
    from src import es_video as ev
    got = av.find(day, get)
    if not got:
        return ""
    page = get(av.SCHEDA % (av.LEGISLATURE, got[0]))
    want = set(ev.fold(name).split()) - {"di", "la", "lo", "de"}
    for who, group in av.speakers(page):
        if want & set(ev.fold(who).split()):
            return group
    return ""


def council_floor(tag, conn, today=None, src=None, find=None, play=None, event=None):
    """A delegation's turn at a public session of the Council of the EU, from the Council's own video site
    (src/consilium.py): by the delegation and day ("clip Poland at the Competitiveness Council on 4
    December"), or the session's link with the times -> the request. None when the message isn't about the
    Council, or names no delegation that spoke (a minister by name goes to EbS's transcripts next)."""
    from src import clip_describe as cd
    from src import consilium as co
    text = tag.get("text") or ""
    if not co.asked(text) or not re.search(r"\bclip\b", text, re.I):
        return None
    today = today or datetime.date.today()
    public_id, span = co.linked(text), co.span(text)
    if public_id is not None and span is not None:
        try:
            ev = (event or co.event)(public_id)
        except (OSError, ValueError, KeyError) as e:
            raise ValueError("The Council's video site didn't give me session %s (%s)." % (public_id, e))
        who, item, (lo, hi), turns = "", "", span, 1
    else:
        day = None
        if public_id is None:
            first, day = cd.when(text, today)
            if first != day:
                raise ValueError("Which day? Give the session's date (\"clip Poland at the Competitiveness "
                                 "Council on 4 December\").")
        try:
            got = (find or co.find)(day, text, public_id=public_id)
        except (OSError, ValueError, KeyError) as e:
            raise ValueError("The Council's video site didn't answer (%s)." % e)
        if not got:
            if public_id is not None:
                raise ValueError("Which delegation, or which minutes? Name the country (\"clip Poland ...\") "
                                 "or give the times (\"from 20:00 to 23:10\").")
            return None                     # no delegation named that spoke: EbS's transcripts are tried next
        ev, who, turns = got[0]["event"], got[0]["who"], len(got[0]["turns"])
        item, a, b = max(got[0]["turns"], key=lambda t: (t[2] - t[1]).total_seconds())
    try:
        z = (play or co.renditions)(ev["play"], day=ev["day"], public_id=ev["publicId"])
    except (OSError, ValueError) as e:
        raise ValueError("The Council's stream for session %s didn't answer (%s)." % (ev["publicId"], e))
    if who:
        if z["zero"] is None:
            raise ValueError("The Council's stream for session %s has no clock to cut by." % ev["publicId"])
        lo = (a - z["zero"]).total_seconds()
        hi = min((b - z["zero"]).total_seconds(), lo + co.LONGEST)
    where = ev["category"] or "Council of the EU"
    found = "%s%s, %s (%s%s), %d:%02d to %d:%02d into the session%s" % (
        who + " at the " if who else "", where, ev["day"].strftime("%-d %B %Y"), item or ev["title"] or "session",
        ", session %s" % ev["publicId"], int(lo) // 60, int(lo) % 60, int(hi) // 60, int(hi) % 60,
        " (%d turns: the longest)" % turns if turns > 1 else "")
    cfg = (src if src is not None else sources()).get("eu-council") or {}
    sett = settings("eu-council", cfg)
    sett["credit"] = co.credit(ev["day"])
    link = co.PAGE % ev["publicId"]
    sett["post_credit"] = "%s. Clip edited and captioned by CitizenGO. Full session: %s" % (sett["credit"], link)
    person = _asked_name(text)
    if person and (co.named(person, [who]) or co.LINK.search(person)):
        person = ""                         # the asked "name" is the delegation itself
    member = {"id": "", "name": person or who, "party": who if person else "", "seat": "",
              "house": "the " + where, "x": ""}
    req = {"kind": "consilium", "country": "eu-council", "name": member["name"], "member": member,
           "source": {"video": z["video"], "audio": z["audio"]}, "from_s": lo, "to_s": hi, "start_s": 0.0,
           "end_s": 0.0, "topics": cd.topic_words(text), "shapes": cd.shapes(text), "whole": not who or cd.whole(text),
           "clean": cd.clean(text), "settings": sett, "link": link, "date": ev["day"].isoformat()}
    req["found"] = found + warned(terms_warning(cfg))
    return req


def ebs_floor(tag, conn, today=None, src=None, speeches=None, item=None):
    """A speech in one of the EU's chambers from EbS (src/ebs.py): the European Parliament's plenary, the
    Council's public sessions, the Committee of the Regions, the Commission and the European Council. By name
    and day (the portal's own statement items, else the chair's handover in the English interpretation's
    transcript), or from a portal link with the times -> the request. None when the message is about none of
    them, or when an EP speech isn't on EbS that day (the EP's YouTube channel is tried next)."""
    from src import clip_describe as cd
    from src import ebs
    text = tag.get("text") or ""
    link = ebs.linked(text)
    body = ebs.body_of(text)
    if link is None and (body is None or not re.search(r"\bclip\b", text, re.I)):
        return None
    today = today or datetime.date.today()
    name = _asked_name(text)
    if link is not None:
        ref, lo, hi = link
        try:
            media = (item or ebs.media)(ref)
        except (OSError, ValueError) as e:
            raise ValueError("The EU's Audiovisual Service didn't give me %s (%s)." % (ref, e))
        sitting = datetime.date.fromisoformat((media.get("startDateTime") or today.isoformat())[:10])
        house = ebs.institution(media) or "the EU"
        found = "%s (%s), %d:%02d to %d:%02d into the item" % (
            ebs.text_of(media.get("summaries")) or ebs.text_of(media.get("titles")), ref,
            lo // 60, lo % 60, hi // 60, hi % 60)
        whole = True
    else:
        house = ebs.BODY_NAMES[body]
        if not name:
            raise ValueError("Whose speech? Name the speaker (\"clip <name> at %s on 24 November\")." % house)
        first, last = cd.when(text, today)
        if first != last:
            raise ValueError("Which day? Give the sitting's date (\"clip %s at %s on 24 November\")."
                             % (name, house))
        try:
            got = (speeches or ebs.speeches)(body, last, name)
        except (OSError, ValueError) as e:
            raise ValueError("The EU's Audiovisual Service didn't answer for %s (%s)." % (last.strftime("%-d %B"), e))
        if not got:
            if body == "ep":
                return None              # not on EbS that day: the EP's own YouTube channel is tried next
            raise ValueError("I couldn't find %s speaking at %s on %s in EbS's programme. Send the item's link "
                             "on audiovisual.ec.europa.eu with the times instead." % (name, house,
                                                                                     last.strftime("%-d %B")))
        turn = got[0]
        media, lo, hi, sitting = turn["media"], turn["at"], turn["end"], last
        ref = media.get("reference")
        found = "%s at %s, %s (%s, %s), %d:%02d to %d:%02d into the item%s" % (
            name, house, last.strftime("%-d %B %Y"), ebs.text_of(media.get("titles")), ref,
            int(lo) // 60, int(lo) % 60, int(hi) // 60, int(hi) % 60,
            " (%d turns: the longest)" % len(got) if len(got) > 1 else "")
        whole = cd.whole(text) or turn.get("whole")
    ep = ebs.institution(media) == "European Parliament"
    cc = "eu" if ep else "eu-ebs"
    cfg = (src if src is not None else sources()).get(cc) or {}
    sett = settings(cc, cfg)
    sett["credit"] = ebs.credit_of(media)
    # CC BY: credit, and the changes said; the EP: the link to the complete item
    sett["post_credit"] = "%s. Clip edited and captioned by CitizenGO. Full item: %s" % (sett["credit"],
                                                                                       ebs.PAGE % ref)
    try:
        party = _yt_party(conn, "eu", name) if ep and name and conn is not None else ""
    except Exception:                                       # noqa: BLE001 - a store without the roster
        party = ""
    member = {"id": "", "name": name or "", "party": party or "",
              "seat": "", "house": house if house.startswith("the ") else "the " + house, "x": ""}
    req = {"kind": "ebs", "country": cc, "name": name, "member": member, "source": ebs.files(media),
           "from_s": lo, "to_s": hi, "start_s": 0.0, "end_s": 0.0, "topics": cd.topic_words(text),
           "shapes": cd.shapes(text), "whole": whole, "clean": cd.clean(text), "settings": sett,
           "link": ebs.PAGE % ref, "date": sitting.isoformat()}
    if not req["source"]:
        raise ValueError("EbS has no video file for %s yet. Try again later, or attach the video." % ref)
    req["found"] = found + warned(terms_warning(cfg))
    return req


def msps(conn):
    """Current MSPs as members ("Constance, Angela" read as "Angela Constance")."""
    try:
        rows = conn.execute("SELECT person_id, name, preferred_name, party, constituency FROM sp_members "
                            "WHERE is_current = 1").fetchall()
    except Exception:                                       # noqa: BLE001 - a store without the table
        return []
    out = []
    for pid, name, preferred, party, seat in rows:
        last, _c, first = (name or "").partition(", ")
        out.append({"id": str(pid), "name": ("%s %s" % (preferred or first, last)).strip() if _c else name,
                    "party": party or "", "seat": seat or "", "house": "Scottish Parliament", "x": ""})
    return out


def sct_floor(tag, conn, today=None, find_member=None, src=None, get=None, report=None, committees=None):
    """An MSP's speech in the chamber by name and day, found through the Official Report and cut from
    Scottish Parliament TV (src/sp_tv.py) -> the request, or None when the message isn't about Holyrood."""
    from src import clip_describe as cd
    from src import sp_tv
    text = tag.get("text") or ""
    if named_country(text) != "gb-sct":
        return None
    get = get or sp_tv._get
    today = today or datetime.date.today()
    member = (find_member or cd.find_member)(text, msps(conn))
    if not member:
        raise ValueError("Whose speech? Name the MSP (\"clip Angela Constance on 26 November, Holyrood\").")
    first, last = cd.when(text, today)
    if first != last:
        raise ValueError("Which day? Give the sitting's date (\"clip %s on 26 November, Holyrood\")." % member["name"])
    try:
        rows = sp_tv.day_rows((report or sp_tv.official_report)(last.year, get=get), last)
    except OSError as e:
        raise ValueError("The Parliament's Official Report didn't answer (%s)." % e)
    got = sp_tv.contribution(rows, member["id"])
    in_committee = False
    if not got:
        # not in the chamber that day: in one of the committees (their own Official Report, one video a meeting)
        if committees is None and report is None:
            committees = lambda y, get=None: sp_tv.official_report(y, get=get, committees=True)  # noqa: E731
        try:
            crows = sp_tv.day_rows(committees(last.year, get=get), last) if committees else []
        except OSError:
            crows = []
        got = sp_tv.contribution(crows, member["id"], whole_meeting=True)
        in_committee = bool(got)
        rows = rows or crows
    if not got:
        raise ValueError("I couldn't find %s speaking in the chamber's or the committees' Official Report for %s.%s"
                         % (member["name"], last.strftime("%-d %B"), "" if rows else
                            " The report for that day isn't out yet: try tomorrow, or attach the video."))
    row, frac = got
    said = sp_tv.text_of(row)
    head = sp_tv.committee(row) if in_committee else sp_tv.heading(row)
    try:
        slugs = sp_tv.ranked(head, sp_tv.items(last, get=get))[:3]
        if in_committee:          # the meeting itself, not a chamber debate about the committee's report
            slugs = [s for s in slugs if re.search(r"-committee-[a-z]+-\d+-\d{4}$", s)][:1]
        videos = [dict(m, slug=s) for s in slugs for m in [sp_tv.model(s, get=get)] if m and m.get("hlsStreamUrl")]
    except OSError as e:
        raise ValueError("Scottish Parliament TV didn't answer (%s)." % e)
    if not videos:
        raise ValueError("Scottish Parliament TV has no video of \"%s\" on %s yet. Attach the video instead."
                         % (head, last.strftime("%-d %B")))
    surname = member["name"].split()[-1].lower()
    # a split item ("General Questions (Part 1)"): the part whose listed questions name the member first
    videos.sort(key=lambda v: surname not in (v.get("eventDescription") or "").lower())
    party = ((row.get("Person") or {}).get("PartyName") or member.get("party") or "")
    member = dict(member, party=party, seat=((row.get("Person") or {}).get("ConstituencyRegion")
                                             or member.get("seat") or ""))
    req = {"kind": "sp-tv", "country": "gb-sct", "name": member["name"], "member": member,
           "videos": [{"hls": v["hlsStreamUrl"], "audio": v.get("audioOnlyHlsStreamUrl") or v["hlsStreamUrl"],
                       "title": v.get("eventTitle") or v["slug"]} for v in videos],
           "fraction": frac, "speech_text": said, "must_find": True,
           "start_s": 0.0, "end_s": sp_tv.speech_seconds(said),
           "topics": cd.topic_words(text, member), "whole": cd.whole(text), "shapes": cd.shapes(text),
           "clean": cd.clean(text), "settings": settings("gb-sct", (src if src is not None else sources()).get("gb-sct") or {}),
           "link": "https://www.scottishparliament.tv/meeting/%s" % videos[0]["slug"], "date": last.isoformat()}
    req["found"] = "%s in the Scottish Parliament%s, %s (%s, Official Report)" % (
        member["name"], ", %s" % head if in_committee else "", last.strftime("%-d %B %Y"),
        sp_tv.heading(row) if in_committee else head)
    return req


def wls_youtube(day, rows, list_fn=None, facts_fn=None, captions_fn=None):
    """The Senedd's English plenary stream on its own YouTube channel for `day`, with the offset from the
    Record's Senedd.tv second into it (src/senedd_tv.py) -> (video, title, offset), or None."""
    from src import es_youtube as yt
    from src import senedd_tv as st
    try:
        stream = st.yt_stream(day, list_fn=list_fn, facts_fn=facts_fn)
        if stream is None:
            return None
        with tempfile.TemporaryDirectory() as folder:
            words = (captions_fn or yt.captions)(stream[0], "en", folder)
    except (OSError, yt.CaptionsRefused):
        return None
    off = st.offset(rows, words)
    return None if off is None else (stream[0], stream[1], off)


def wls_floor(tag, conn, today=None, find_member=None, get=None, src=None, youtube=None):
    """A Member of the Senedd's speech by name and day: the Record places it to the second on Senedd.tv,
    whose player can't be fetched. Since 13 December 2026 the same plenary is cut from the Senedd's own
    YouTube stream, the Record's second moved by the stream's measured offset (wls_youtube) -> the request;
    where the stream or its captions are missing, the answer is the speech's own Senedd.tv link and times.
    None when the message isn't about the Senedd."""
    from src import clip_describe as cd
    from src import senedd_tv as st
    text = tag.get("text") or ""
    if named_country(text) != "gb-wls":
        return None
    get = get or st._get
    today = today or datetime.date.today()
    first, last = cd.when(text, today)
    if first != last:
        raise ValueError("Which day? Give the plenary's date (\"clip <name> on 2 December, Senedd\").")
    from src import us_committees as uc
    if uc.asked(text):
        return _wls_committee(text, last, get, find_member)
    try:
        rows = [c for mid in st.sittings(last, get=get)
                for c in [dict(r, meeting=mid) for r in st.contributions(get(st.TRANSCRIPT.format(mid)).decode(
                    "utf-8", "replace"))]]
    except OSError as e:
        raise ValueError("The Senedd's Record didn't answer (%s)." % e)
    if not rows:
        raise ValueError("The Senedd's Record has no plenary on %s yet. Attach the video and I'll cut it."
                         % last.strftime("%-d %B"))
    # the Record's own furniture ("Aelod o'r Senedd / Member of the Senedd") is nobody
    names = {c["name"]: c["member_id"] for c in rows if c["name"] and not re.search(r"senedd|/", c["name"], re.I)}
    member = (find_member or cd.find_member)(text, [{"id": i, "name": n, "party": "", "seat": "", "house": "Senedd",
                                                     "x": ""} for n, i in names.items()])
    if not member:
        raise ValueError("Whose speech? Name the Member of the Senedd who spoke on %s." % last.strftime("%-d %B"))
    got = st.speech(rows, member["name"])
    if not got:
        raise ValueError("I couldn't find %s speaking in the Senedd's Record for %s."
                         % (member["name"], last.strftime("%-d %B")))
    end = (" to %s" % st.clock(got["end"])) if got["end"] else ""
    sitting_rows = [r for r in rows if r.get("meeting") == got["meeting"]]
    on_yt = (youtube or wls_youtube)(last, sitting_rows)
    if on_yt is not None:
        video, title, off = on_yt
        lo = max(0, int(got["at"] + off))
        hi = int((got["end"] if got["end"] else got["at"] + 300) + off) + 2
        member_row = {"id": member.get("id", ""), "name": member["name"], "party": "", "seat": "",
                      "house": "Senedd", "x": ""}
        req = {"kind": "es-youtube", "country": "gb-wls", "name": member["name"], "member": member_row,
               "video": video, "from_s": lo, "to_s": hi, "start_s": 0.0, "end_s": 0.0,
               "topics": cd.topic_words(text), "shapes": cd.shapes(text), "whole": cd.whole(text),
               "clean": cd.clean(text),
               "settings": settings("gb-wls", (src if src is not None else sources()).get("gb-wls") or {}),
               "link": "https://www.youtube.com/watch?v=%s&t=%ds" % (video, lo), "date": last.isoformat()}
        req["found"] = "%s in the Senedd, %s (%s), %s to %s into the stream%s" % (
            member["name"], last.strftime("%-d %B %Y"), got["item"] or "plenary", st.clock(lo), st.clock(hi),
            " (the longest of %d turns)" % got["turns"] if got["turns"] > 1 else "")
        return req
    raise ValueError("Senedd.tv won't let me fetch its video, so here is the speech to clip there (\"Clip, share and "
                     "download\"): %s, %s, %s%s into the plenary of %s%s.\n%s\nOr attach the video and I'll cut it."
                     % (member["name"], got["item"] or "plenary", st.clock(got["at"]), end, last.strftime("%-d %B"),
                        " (the longest of %d turns)" % got["turns"] if got["turns"] > 1 else "",
                        st.TV.format(got["meeting"], got["at"])))


def _wls_committee(text, day, get, find_member):
    """A Member's turn in a Senedd committee by name and day (22 December 2026): the Record's "All" index names
    each meeting's committee, and its transcript places every contribution to the second on Senedd.tv. Answered
    with the Senedd.tv link and times, as the plenary is where its stream can't be used."""
    from src import clip_describe as cd
    from src import senedd_tv as st
    try:
        held = [(mid, name) for mid, name in st.meetings(day, get=get) if name.lower() != "plenary"]
    except OSError as e:
        raise ValueError("The Senedd's Record didn't answer (%s)." % e)
    if not held:
        raise ValueError("The Senedd's Record has no committee meeting on %s yet. Attach the video and I'll cut it."
                         % day.strftime("%-d %B"))
    named = st.committee_named(text, [n for _m, n in held])
    if named:
        held = [(m, n) for m, n in held if n == named]
    rows = []
    try:
        for mid, cname in held:
            rows += [dict(r, meeting=mid, committee=cname) for r in st.contributions(
                get(st.TRANSCRIPT.format(mid)).decode("utf-8", "replace"))]
    except OSError as e:
        raise ValueError("The Senedd's Record didn't answer (%s)." % e)
    names = {c["name"]: c["member_id"] for c in rows if c["name"] and not re.search(r"senedd|/", c["name"], re.I)}
    member = (find_member or cd.find_member)(text, [{"id": i, "name": n, "party": "", "seat": "", "house": "Senedd",
                                                     "x": ""} for n, i in names.items()])
    if not member:
        asked = _asked_name(text)
        day_s, which = day.strftime("%-d %B"), ", ".join(sorted({n for _m, n in held}))
        if asked:
            raise ValueError("I couldn't find %s speaking in the Record of %s on %s (that day: %s)." % (
                asked, named or "the Senedd's committees", day_s, which))
        raise ValueError("Whose turn? Name the Member who spoke at %s on %s (the day's committees: %s)." % (
            named or "the committee", day_s, which))
    best = None
    for mid, cname in held:
        got = st.speech([r for r in rows if r["meeting"] == mid], member["name"])
        if got and (best is None or len(got["text"]) > len(best[0]["text"])):
            best = (got, mid, cname)
    if not best:
        raise ValueError("I couldn't find %s speaking in the Record of %s on %s." % (
            member["name"], named or "the day's committees (%s)" % ", ".join(sorted({n for _m, n in held})),
            day.strftime("%-d %B")))
    got, mid, cname = best
    end = (" to %s" % st.clock(got["end"])) if got["end"] else ""
    raise ValueError("Senedd.tv won't let me fetch its video, so here is the turn to clip there (\"Clip, share and "
                     "download\"): %s, %s, %s%s into its meeting of %s%s.\n%s\nOr attach the video and I'll cut it."
                     % (member["name"], cname, st.clock(got["at"]), end, day.strftime("%-d %B"),
                        " (the longest of %d turns)" % got["turns"] if got["turns"] > 1 else "",
                        st.TV.format(mid, got["at"])))


# Chambers whose video James Bot fetches itself when a speech is asked for by name, in order.

def pt_floor(tag, conn, today=None, src=None, get=None, **_):
    """A member's speech in the Assembleia da República by name and day: the member's own intervention from
    the Assembleia's archive (src/pt_av.py), cut start to end by its server -> the request. None when the
    message is not about Portugal, or the archive has not indexed that day yet (the YouTube relay takes it)."""
    from src import clip_describe as cd
    from src import es_youtube as yt
    from src import pt_av
    text = tag.get("text") or ""
    from src import pt_artv_committees as ptc
    if (named_country(text) != "pt" or not re.search(r"\bclip\b", text, re.I) or yt.linked_quietly(text)
            or ptc.asked(text)):
        return None                     # a committee: us_heard_floor, from ARTV (20 December 2026)
    name = _asked_name(text)
    if not name:
        return None
    today = today or datetime.date.today()
    first, last = cd.when(text, today)
    if first != last:
        return None
    fetch = get or pt_av._get
    try:
        found = pt_av.sitting(last, get=fetch)
    except (OSError, ValueError):
        return None                          # the archive didn't answer: the relay is tried
    if not found:
        return None
    leg, sl, n, chaps = found
    mine = pt_av.pick(chaps, name)
    if not mine:
        raise ValueError("%s has no intervention in the Assembleia's archive of the sitting of %s (Reunião N.º %d)."
                         % (name, last.strftime("%-d %B"), n))
    num, lo, hi, speaker, party = max(mine, key=lambda c: c[2] - c[1])
    page = pt_av.intervention_page(leg, sl, n, num)
    try:
        mp4 = pt_av.clip_url(fetch(page))
    except OSError as e:
        raise ValueError("The Assembleia's video archive didn't answer (%s)." % e)
    if not mp4:
        return None
    cfg = (src if src is not None else sources()).get("pt") or {}
    who = speaker.title() if speaker.isupper() else speaker
    member = {"id": "", "name": who, "party": party, "seat": "", "house": "Assembleia da República", "x": ""}
    clock = lambda s: "%d:%02d:%02d" % (int(s) // 3600, int(s) % 3600 // 60, int(s) % 60)
    req = {"kind": "isilive", "country": "pt", "name": who, "member": member,
           "source": {"mp4": pt_av.sitting_mp4(mp4)}, "from_s": lo, "to_s": hi, "start_s": 0.0, "end_s": 0.0,
           "topics": cd.topic_words(text), "shapes": cd.shapes(text), "whole": cd.whole(text), "clean": cd.clean(text),
           "settings": settings("pt", cfg), "link": page, "date": last.isoformat()}
    # the archive's own video, not the relay's: credited to ARTV with a link to the intervention
    req["settings"]["credit"] = pt_av.CREDIT
    req["settings"]["post_credit"] = "%s (%s), used for reporting and comment." % (pt_av.CREDIT, page)
    req["found"] = "%s (%s) in the Assembleia da República, %s, intervention %d of the sitting (Reunião N.º %d), %s to %s%s" % (
        who, party, last.strftime("%-d %B %Y"), num, n, clock(lo), clock(hi),
        " (%d interventions: the longest)" % len(mine) if len(mine) > 1 else "") + warned(terms_warning(cfg))
    return req



FR_AN = re.compile(r"\b(assembl[ée]e nationale|french (national )?assembly|national assembly of france)\b(?!\s+du qu[ée]bec)", re.I)
FR_ROOM = re.compile(r"\b(committee|commission|commissions|table ronde|audition|hearing|inquiry)\b", re.I)


def fr_an_com_floor(tag, conn, today=None, src=None, find=None, **_):
    """A deputy's turn in an Assemblée nationale committee by name and day, from the Assemblée's own video portal
    (src/fr_an_committees.py, 20 December 2026): each speaker's chapter, timed to the millisecond, cut from the
    meeting's MP4 -> the request. None when the message isn't about an Assemblée committee (the plenary is
    clipped as before)."""
    from src import clip_describe as cd
    from src import fr_an_committees as fa
    text = tag.get("text") or ""
    if not FR_AN.search(text) or not FR_ROOM.search(text) or not re.search(r"\bclip\b", text, re.I):
        return None
    name = _asked_name(text)
    if not name:
        raise ValueError("Whose speech? Name the deputy (\"clip Pouria Amirshahi at the Assemblée nationale's "
                         "commission des lois on 17 December\").")
    first, last = cd.when(text, today or datetime.date.today())
    if first != last:
        raise ValueError("Which day? Give the meeting's date (\"clip %s at the Assemblée nationale's commission des "
                         "lois on 17 December\")." % name)
    try:
        got = (find or fa.find)(last, name)
    except (OSError, ValueError, SyntaxError) as e:
        raise ValueError("The Assemblée's video portal didn't answer for %s (%s)." % (last.strftime("%-d %B"), e))
    got = [g for g in got if g.get("mp4")]
    if not got:
        raise ValueError("I couldn't find %s in the Assemblée nationale's committee videos of %s. Send the video "
                         "file instead." % (name, last.strftime("%-d %B")))
    best = max(got, key=lambda g: max(b - a for a, b, _l in g["turns"]))
    lo, hi, label = max(best["turns"], key=lambda t: t[1] - t[0])
    who, role = fa.who(label)
    cfg = (src if src is not None else sources()).get("fr") or {}
    member = {"id": "", "name": who, "party": "", "seat": "", "house": "the Assemblée nationale", "x": ""}
    clock = lambda s: "%d:%02d:%02d" % (int(s) // 3600, int(s) % 3600 // 60, int(s) % 60)
    n = sum(len(g["turns"]) for g in got)
    req = {"kind": "fr-an-com", "country": "fr", "name": who, "member": member, "source": {"mp4": best["mp4"]},
           "from_s": lo, "to_s": hi, "start_s": 0.0, "end_s": 0.0,
           "topics": cd.topic_words(text), "shapes": cd.shapes(text), "whole": cd.whole(text), "clean": cd.clean(text),
           "settings": settings("fr", cfg),
           "link": "%svideo.%s.%s?timecode=%d" % (fa.PORTAL, best["uid"], best["slug"], int(lo * 1000)),
           "date": last.isoformat()}
    req["found"] = "%s%s in the Assemblée nationale, %s (%s), %s to %s%s" % (
        who, ", " + role if role else "", last.strftime("%-d %B %Y"), best["title"][:140], clock(lo), clock(hi),
        " (%d turns that day: the longest)" % n if n > 1 else "") + warned(terms_warning(cfg))
    req["found"] += (". The Assemblée's written consent of 12 October 2026 names plenary clips; this committee clip is "
                     "cut on the same terms (trimmed only, its credit on screen and in the post)")
    return req


def fr_sen_floor(tag, conn, today=None, src=None, get=None, **_):
    """A senator's turn in the Sénat by name and day from the Sénat's own video site (src/senat_video.py): a
    tagged chapter (questions to the Government), start to end, from the sitting's MP4 -> the request. None
    when the message is not about the Sénat or no tagged turn is found (the YouTube route hears the chair)."""
    from src import clip_describe as cd
    from src import es_youtube as yt
    from src import senat_video as sv
    text = tag.get("text") or ""
    if named_country(text) != "fr-senat" or not re.search(r"\bclip\b", text, re.I) or yt.linked_quietly(text):
        return None
    name = _asked_name(text)
    if not name:
        return None
    today = today or datetime.date.today()
    first, last = cd.when(text, today)
    if first != last:
        return None
    try:
        got = sv.find(name, last, get=get or sv._fetch)
    except OSError:
        return None                          # the site didn't answer: the YouTube route is tried
    if not got:
        return None
    mp4, lo, hi, site_name, label, page = got
    who = sv.name_of(site_name)
    cfg = (src if src is not None else sources()).get("fr-senat") or {}
    member = {"id": "", "name": who, "party": "", "seat": "", "house": "Sénat", "x": ""}
    clock = lambda s: "%d:%02d:%02d" % (int(s) // 3600, int(s) % 3600 // 60, int(s) % 60)
    req = {"kind": "isilive", "country": "fr-senat", "name": who, "member": member,
           "source": {"mp4": mp4}, "from_s": lo, "to_s": hi, "start_s": 0.0, "end_s": 0.0,
           "topics": cd.topic_words(text), "shapes": cd.shapes(text), "whole": cd.whole(text), "clean": cd.clean(text),
           "settings": settings("fr-senat", cfg), "link": "%s?timecode=%d" % (page, int(lo * 1000)),
           "date": last.isoformat()}
    req["settings"]["credit"] = sv.CREDIT
    req["settings"]["post_credit"] = "%s (videos.senat.fr)" % sv.CREDIT
    req["found"] = "%s in the Sénat, %s, %s to %s (%s)" % (
        who, last.strftime("%-d %B %Y"), clock(lo), clock(hi), label[:120]) + warned(terms_warning(cfg))
    return req



def _probe_seconds(url):
    """The length of a remote video by ffprobe, or None."""
    import shutil
    import subprocess
    from src.es_video import user_agent
    ff = shutil.which("ffprobe") or "/opt/homebrew/bin/ffprobe"
    try:
        got = subprocess.run([ff, "-v", "error", "-user_agent", user_agent(), "-show_entries", "format=duration",
                              "-of", "csv=p=0", url], stdin=subprocess.DEVNULL, capture_output=True, text=True,
                             timeout=120)
        return float(got.stdout.strip())
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def regional_floor(tag, conn, today=None, src=None, get=None, probe=None, **_):
    """A speech by name and day from the Bundesrat's Mediathek, the Hamburgische Bürgerschaft's Mediathek, the
    Assembleia Legislativa da Madeira, the Landtag von Baden-Württemberg's Mediathek or the Landtag von
    Sachsen-Anhalt's video archive (src/regional_video.py):
    the chamber's own index names and times it ->
    the request. None when the message is about none of them, or (the Bundesrat) the Mediathek has no such
    speech, which the YouTube route then tries."""
    from src import clip_describe as cd
    from src import es_youtube as yt
    from src import regional_video as rv
    text = tag.get("text") or ""
    cc = named_country(text)
    if cc not in ("de-br", "de-hh", "pt-ma", "pt-az", "de-bw", "de-st", "it-er", "de-nw", "de-sn", "at-vb", "at-ti", "at-sb", "it-pu", "ch-ge", "it-tn") or not re.search(r"\bclip\b", text, re.I) or yt.linked_quietly(text):
        return None
    house = NAMES.get(cc, cc).replace("the ", "", 1)
    name = _asked_name(text)
    if not name:
        if cc == "de-br":
            return None
        raise ValueError("Whose speech? Name the member (\"clip <name> in the %s on 5 May\")." % house)
    today = today or datetime.date.today()
    first, last = cd.when(text, today)
    if first != last:
        if cc == "de-br":
            return None
        raise ValueError("Which day? Give the sitting's date (\"clip %s in the %s on 5 May\")." % (name, house))
    fetch = get or rv._fetch
    link = ""
    try:
        if cc == "de-br":
            got = rv.br_find(name, last, get=fetch)
            if not got:
                return None
            s = got[0]
            seconds = (probe or _probe_seconds)(s["url"])
            if not seconds:
                return None
            pick = {"name": s["name"], "party": s["party"], "url": s["url"], "from_s": 0.0, "to_s": seconds,
                    "count": len(got)}
        elif cc == "pt-az":
            found = rv.az_find(name, last, get=fetch)
            if found is None:
                raise ValueError("The Assembleia's video site has nothing dated %s." % last.strftime("%-d %B"))
            got, link = found
            if not got:
                raise ValueError("%s has no intervention in the Assembleia's videos of %s." % (name, last.strftime("%-d %B")))
            for s in got:
                s["seconds"] = (probe or _probe_seconds)(s["url"]) or 0.0
            s = max(got, key=lambda s: s["seconds"])
            if not s["seconds"]:
                raise ValueError("The Assembleia's video of %s didn't answer." % s["name"])
            link = s["link"]
            pick = {"name": s["name"], "party": s["party"], "url": s["url"], "from_s": 0.0, "to_s": s["seconds"],
                    "count": len(got)}
        elif cc == "de-st":
            found = rv.st_find(name, last, get=fetch)
            if found is None:
                raise ValueError("The Landtag's video archive has no plenary sitting on %s." % last.strftime("%-d %B"))
            got, link = found
            if not got:
                raise ValueError("%s has no speech in the Landtag's sitting of %s." % (name, last.strftime("%-d %B")))
            s = max(got, key=lambda s: s["seconds"])
            pick = {"name": s["name"], "party": s["party"], "url": s["url"], "from_s": 0.0, "to_s": s["seconds"],
                    "count": len(got)}
        elif cc == "de-hh":
            found = rv.hh_find(name, last, get=fetch)
            if found is None:
                raise ValueError("The Bürgerschaft's Mediathek has no sitting on %s." % last.strftime("%-d %B"))
            got, link = found
            if not got:
                raise ValueError("%s has no speech in the Bürgerschaft's sitting of %s." % (name, last.strftime("%-d %B")))
            s = max(got, key=lambda s: s["seconds"])
            pick = {"name": s["name"], "party": s["party"], "url": s["url"], "from_s": 0.0, "to_s": s["seconds"],
                    "count": len(got)}
        else:
            if cc in ("de-bw", "it-er", "de-nw", "de-sn", "at-vb", "at-ti", "at-sb", "it-pu", "ch-ge", "it-tn"):
                found = {"de-bw": rv.bw_find, "it-er": rv.er_find, "de-nw": rv.nw_find, "de-sn": rv.sn_find,
                         "at-vb": rv.vb_find, "at-ti": rv.ti_find, "at-sb": rv.sb_find, "it-pu": rv.pu_find, "it-tn": rv.tn_find,
                         "ch-ge": lambda *a, **k: rv.ge_find(*a, probe=probe or _probe_seconds, **k)}[cc](
                    name, last, get=fetch)
                if found is None:
                    raise ValueError("The %s has no plenary sitting on %s." % (
                        "Assemblea's video archive" if cc == "it-er" else "Consiglio's SeduteOnline" if cc == "it-pu" else "Grand Conseil's video archive" if cc == "ch-ge" else "Consiglio's own film archive" if cc == "it-tn" else "Landtag's Mediathek", last.strftime("%-d %B")))
                got, link = found
                if not got:
                    raise ValueError("%s has no speech in the %s's sitting of %s." % (
                        name, "Assemblea" if cc == "it-er" else "Consiglio" if cc in ("it-pu", "it-tn") else "Grand Conseil" if cc == "ch-ge" else "Landtag", last.strftime("%-d %B")))
            else:
                got = rv.ma_find(name, last, get=fetch)
            if not got:
                raise ValueError("%s has no intervention in the Assembleia's sittings of %s." % (name, last.strftime("%-d %B")))
            for s in got:
                if s["to_s"] is None:
                    end = (probe or _probe_seconds)(s["url"])
                    s["to_s"] = end if end and end > s["from_s"] else s["from_s"] + 300.0
            s = max(got, key=lambda s: s["to_s"] - s["from_s"])
            pick = {"name": s["name"], "party": s["party"], "url": s["url"], "from_s": s["from_s"], "to_s": s["to_s"],
                    "count": len(got)}
            link = s.get("link") or link or s["url"]
    except OSError as e:
        if cc == "de-br":
            return None
        raise ValueError("The %s's video archive didn't answer (%s)." % (house, e))
    cfg = (src if src is not None else sources()).get(cc) or {}
    member = {"id": "", "name": pick["name"], "party": pick["party"], "seat": "", "house": house, "x": ""}
    clock = lambda s: "%d:%02d:%02d" % (int(s) // 3600, int(s) % 3600 // 60, int(s) % 60)
    req = {"kind": "isilive", "country": cc, "name": pick["name"], "member": member,
           "source": {"mp4": pick["url"]}, "from_s": pick["from_s"], "to_s": pick["to_s"], "start_s": 0.0, "end_s": 0.0,
           "topics": cd.topic_words(text), "shapes": cd.shapes(text), "whole": cd.whole(text), "clean": cd.clean(text),
           "settings": settings(cc, cfg), "link": link or pick["url"], "date": last.isoformat()}
    req["settings"]["credit"] = cfg.get("credit") or rv.CREDITS[cc]
    req["settings"]["post_credit"] = "Video: %s, used for reporting and comment." % rv.CREDITS[cc]
    req["found"] = "%s (%s) in the %s, %s, %s to %s%s" % (
        pick["name"], pick["party"] or "-", house, last.strftime("%-d %B %Y"), clock(pick["from_s"]), clock(pick["to_s"]),
        " (%d speeches: the longest)" % pick["count"] if pick["count"] > 1 else "") + warned(terms_warning(cfg))
    return req


FETCHERS = ("es_link_floor", "council_floor", "sct_floor", "wls_floor", "us_floor", "ca_floor", "mx_sen_floor", "mx_floor", "pl_floor", "nl_ek_floor", "nl_dd_floor", "es_floor", "es_cb_floor", "es_reg_floor",
            "be_floor", "us_ca_floor", "wa_floor", "ut_floor", "fl_floor", "oh_floor", "mi_floor", "us_sc_floor", "recapp_floor", "nds_floor", "isilive_floor", "qc_com_floor", "us_la_floor", "tas_floor", "us_heard_floor", "pt_floor", "fr_an_com_floor", "fr_sen_floor", "regional_floor", "it_floor", "it_sen_floor", "hu_floor", "un_floor", "ebs_floor", "us_state_floor", "es_yt_floor")


def fetched(tag, conn, **kw):
    """The first chamber that takes the message -> its request, or None (not a fetched chamber)."""
    for name in FETCHERS:
        req = globals()[name](tag, conn, **kw)
        if req is not None:
            return with_brand(req, tag.get("text"))
    return None
