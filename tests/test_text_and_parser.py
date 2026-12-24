from datetime import date

from abrade.arxiv_client import category_query, date_clause, in_stratum, parse_feed
from abrade.corpus import EXPLANATION_CUES, check, quarter_starts
from abrade.text import (
    clean_abstract,
    content_bigrams,
    drop_sentence,
    locate_quote,
    looks_english,
    math_share,
    sentences,
)

FEED = b"""<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom" xmlns:opensearch="http://a9.com/-/spec/opensearch/1.1/"
      xmlns:arxiv="http://arxiv.org/schemas/atom">
  <opensearch:totalResults>41</opensearch:totalResults>
  <entry>
    <id>http://arxiv.org/abs/1901.00001v3</id>
    <updated>2019-05-01T00:00:00Z</updated>
    <published>2019-01-01T10:00:00Z</published>
    <title>A  title
      on two lines</title>
    <summary>  First sentence of the
      abstract. Second one. </summary>
    <author><name>Somebody</name></author>
    <author><name>Else</name></author>
    <arxiv:primary_category term="cond-mat.soft"/>
    <category term="cond-mat.soft"/><category term="physics.bio-ph"/>
  </entry>
</feed>"""

TEXT = (
    "Dense suspensions thicken under stress, e.g. in cornstarch. The onset stress varies between systems by "
    "a factor of 50 (see Fig. 2). We show that friction sets in when particles are pushed through their "
    "repulsive layer. Simulations with J. Smith's model agree within 5%."
)


def test_parse_feed():
    papers, total = parse_feed(FEED)
    assert total == 41
    paper = papers[0]
    assert (paper.id, paper.version, paper.published) == ("1901.00001", 3, "2019-01-01")
    assert paper.title == "A title on two lines"
    assert paper.abstract == "First sentence of the abstract. Second one."
    assert paper.primary == "cond-mat.soft" and paper.n_authors == 2
    assert "Somebody" not in str(paper.to_dict())


def test_queries():
    assert category_query(["cs.CL", "cs.LG"]) == "(cat:cs.CL OR cat:cs.LG)"
    assert date_clause(date(2018, 1, 5), date(2018, 1, 9)) == "submittedDate:[201801050000 TO 201801092359]"


def test_in_stratum():
    assert in_stratum("cond-mat.soft", ["cond-mat.*"])
    assert in_stratum("astro-ph", ["astro-ph.*"])
    assert not in_stratum("math-ph", ["math.*"])


def test_quarters():
    assert quarter_starts(date(2018, 2, 1), date(2018, 12, 31)) == [
        date(2018, 1, 1),
        date(2018, 4, 1),
        date(2018, 7, 1),
        date(2018, 10, 1),
    ]


def test_sentences_survive_abbreviations_and_initials():
    parts = sentences(TEXT)
    assert len(parts) == 4
    assert parts[1].endswith("(see Fig. 2).")
    assert "J. Smith's" in parts[3]


def test_clean_abstract_unwraps_latex():
    raw = "We study \\emph{dense}   {\\it wet} grains~\\cite{a,b}.\nA 5\\% change ``matters''."
    assert clean_abstract(raw) == 'We study dense wet grains. A 5% change "matters".'


def test_headings_and_references_are_not_sentences():
    text = (
        "Context. Oscillations are common in pulsars. Aims. We ask why the period drifts. Results. It follows the disc. "
        "This agrees with M. Angelo, Phys. Rev. Lett. 112, 40005 (2015). Nothing else is needed."
    )
    assert sentences(text) == [
        "Context. Oscillations are common in pulsars.",
        "Aims. We ask why the period drifts.",
        "Results. It follows the disc.",
        "This agrees with M. Angelo, Phys. Rev. Lett. 112, 40005 (2015).",
        "Nothing else is needed.",
    ]


def test_locate_quote():
    assert locate_quote("friction sets in when particles are pushed through", TEXT) == (2, 1.0)
    index, quality = locate_quote("The onset stress varies between the systems by a factor of 50", TEXT)
    assert index == 1 and quality >= 0.88
    assert locate_quote("magnetic order appears below the critical temperature of the sample", TEXT)[0] == -1


def test_drop_sentence():
    assert "factor of 50" not in drop_sentence(TEXT, 1)
    assert "cornstarch" in drop_sentence(TEXT, 1)


def test_bigrams_ignore_order_and_stopwords():
    assert content_bigrams("friction of the particles") == content_bigrams("particles friction")


def test_language_and_math():
    assert looks_english(TEXT)
    assert not looks_english("Nous montrons que les suspensions denses " * 8)
    assert math_share("a $x$ b") == 3 / 7


def test_filters():
    papers, _ = parse_feed(FEED)
    rules = {"min_words": 110, "max_words": 280, "min_sentences": 5, "max_math_share": 0.06}
    assert check(papers[0], ["cs.CL"], rules) == "primary category outside stratum"
    assert EXPLANATION_CUES.search("We attribute the drop to screening")
    assert not EXPLANATION_CUES.search("We present a data set of images")
