"""Regression: identifiers must come from the article itself, never from its reference list."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from cardiotitan.pubmed import parse_articles  # noqa: E402

XML = """<PubmedArticleSet><PubmedArticle>
<MedlineCitation><PMID>111</PMID><Article><Journal><Title>J</Title><JournalIssue><PubDate><Year>2020</Year></PubDate></JournalIssue></Journal>
<ArticleTitle>Own trial</ArticleTitle><Abstract><AbstractText>Registered as NCT01111111.</AbstractText></Abstract>
<AuthorList><Author><LastName>Own</LastName><Initials>A</Initials></Author></AuthorList>
<PublicationTypeList><PublicationType>Randomized Controlled Trial</PublicationType></PublicationTypeList>
<DataBankList><DataBank><DataBankName>ClinicalTrials.gov</DataBankName><AccessionNumberList><AccessionNumber>NCT01111111</AccessionNumber></AccessionNumberList></DataBank></DataBankList>
</Article></MedlineCitation>
<PubmedData><ArticleIdList><ArticleId IdType="pubmed">111</ArticleId><ArticleId IdType="doi">10.1/own</ArticleId></ArticleIdList>
<ReferenceList><Reference><Citation>Cited trial NCT09999999 ISRCTN12345678</Citation>
<ArticleIdList><ArticleId IdType="doi">10.1/cited</ArticleId></ArticleIdList></Reference></ReferenceList></PubmedData>
</PubmedArticle></PubmedArticleSet>"""


def test_ids_from_article_not_reference_list():
    r = parse_articles(XML)[0]
    assert r["doi"] == "10.1/own"
    assert r["nct"] == ["NCT01111111"]
    assert r["isrctn"] == []
