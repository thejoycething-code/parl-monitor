"""Council of the EU votes from the archived open dataset (17 December 2026)."""

import os
import sqlite3
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, turtle  # noqa: E402
import eu_council_votes as ev  # noqa: E402

OLD = r'''@base <> .
@prefix ns1:	<http://data.consilium.europa.eu/data/public_voting/qb/dimensionproperty/> .
@prefix ns2:	<http://purl.org/linked-data/cube#> .
@prefix skos:	<http://www.w3.org/2004/02/skos/core#> .
@prefix xsd:	<http://www.w3.org/2001/XMLSchema#> .
@prefix c:	<http://data.consilium.europa.eu/data/public_voting/consilium/> .
@prefix m:	<http://data.consilium.europa.eu/data/public_voting/qb/measureproperty/> .
<http://data.consilium.europa.eu/data/public_voting/consilium/act/1>	skos:definition	"Directive on combating the sexual abuse of children (\"first\" reading)"^^xsd:string .
@prefix o5:	<http://data.consilium.europa.eu/data/public_voting/qb/observation/5/> .
o5:AT	ns1:act	<http://data.consilium.europa.eu/data/public_voting/consilium/act/1> ;
		ns1:country	<http://data.consilium.europa.eu/data/public_voting/consilium/country/at> ;
		ns1:actdate	"2011-11-15T00:00:00" ;
		m:vote	<http://data.consilium.europa.eu/data/public_voting/consilium/vote/votedinfavour> ;
		ns1:docnrinterinst	<http://data.consilium.europa.eu/data/public_voting/consilium/docnrinterinst/20100064cod> ;
		ns1:actionbycouncil	<http://data.consilium.europa.eu/data/public_voting/consilium/actionbycouncil/a> ,
			<http://data.consilium.europa.eu/data/public_voting/consilium/actionbycouncil/b> .
o5:UK	ns1:act	<http://data.consilium.europa.eu/data/public_voting/consilium/act/1> ;
		ns1:country	<http://data.consilium.europa.eu/data/public_voting/consilium/country/uk> ;
		ns1:actdate	"2011-11-15T00:00:00" ;
		m:vote	<http://data.consilium.europa.eu/data/public_voting/consilium/vote/abstained> .
<http://data.consilium.europa.eu/data/public_voting/consilium/docnrinterinst/20100064cod>	skos:prefLabel	"2010/0064 (COD)" .
'''

NEW = '''@prefix ns1:	<http://data.consilium.europa.eu/def/codi/> .
@prefix dct:	<http://purl.org/dc/terms/> .
@prefix skos:	<http://www.w3.org/2004/02/skos/core#> .
<http://data.consilium.europa.eu/id/votingprocedure/9>	ns1:forInterInstitutionalCode	"2010/0064 (COD)" ;
		ns1:hasVoteOutcome	<http://data.consilium.europa.eu/id/votingdecision/9> .
<http://data.consilium.europa.eu/id/votingdecision/9>	dct:dateAccepted	"2011-11-15" ;
		ns1:hasVotingPosition	<http://data.consilium.europa.eu/id/votingposition/9/AT> .
<http://data.consilium.europa.eu/id/votingposition/9/AT>	ns1:country	<http://publications.europa.eu/resource/authority/country/AUT> ;
		ns1:votingposition	<http://data.consilium.europa.eu/id/taxonomy/votingposition/votedagainst> .
<http://publications.europa.eu/resource/authority/country/AUT>	skos:notation	"AT" .
<http://data.consilium.europa.eu/id/votingprocedure/10>	ns1:forInterInstitutionalCode	"" ;
		ns1:hasVoteOutcome	<http://data.consilium.europa.eu/id/votingdecision/10> .
<http://data.consilium.europa.eu/id/votingdecision/10>	dct:dateAccepted	"2017-04-03" .
'''


def test_turtle_reads_prefixes_continuations_and_escapes():
    t = list(turtle.triples(OLD))
    defs = [o for s, p, o in t if p.endswith("#definition")]
    assert defs == [("lit", 'Directive on combating the sexual abuse of children ("first" reading)')]
    actions = [o for s, p, o in t if p.endswith("/actionbycouncil")]
    assert len(actions) == 2


def test_proc_key():
    assert ev.proc_key("2016/0185 (COD)") == ev.proc_key("2016/0185(COD)") == "2016/0185(COD)"
    assert ev.proc_key("") is None


def test_old_new_merge_and_store():
    old = ev.old_votes(ev.graph(OLD))
    assert old["CV1-1"]["positions"] == {"AT": "favor", "UK": "abstention"}
    assert old["CV1-1"]["council_action"] == "a, b"
    bare = ev.merge(old, ev.new_votes(ev.graph(NEW), {}))
    assert [v for v in bare if v["act_id"] == "CV2-9"][0]["title"].startswith(
        "Directive on combating")                    # old act's title where Parltrack has none
    new = ev.new_votes(ev.graph(NEW), {"2010/0064(COD)": "Combating sexual abuse, sexual "
                                       "exploitation of children and child pornography"})
    assert new["CV2-9"]["positions"] == {"AT": "against"}
    assert new["CV2-10"]["title"] is None
    votes = ev.merge(old, new)
    ids = sorted(v["act_id"] for v in votes)
    assert ids == ["CV2-10", "CV2-9"]                # the old twin folds into the new record
    twin = [v for v in votes if v["act_id"] == "CV2-9"][0]
    assert twin["title"].startswith("Combating sexual abuse")
    conn = db.init_db(sqlite3.connect(":memory:"))
    conn.row_factory = sqlite3.Row
    stored, positions, untitled = ev.run(conn, votes, "2026-12-17", log=lambda *a: None)
    assert (stored, positions, untitled) == (1, 1, 1)
    row = conn.execute("SELECT * FROM eu_council_acts").fetchone()
    assert row["act_id"] == "CV2-9" and row["date"] == "2011-11-15"
    assert conn.execute("SELECT position FROM eu_council_positions").fetchone()[0] == "against"
