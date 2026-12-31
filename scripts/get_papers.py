"""Download open full texts for gate G7 to data/raw/papers/ (never committed) and log them in the manifest."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.fetch.cache import get

PAPERS = {
    "swz2007_nber12073": "https://www.nber.org/system/files/working_papers/w12073/w12073.pdf",
    "swz2011_nber16949": "https://www.nber.org/system/files/working_papers/w16949/w16949.pdf",
    "glp2015_nber18467": "https://www.nber.org/system/files/working_papers/w18467/w18467.pdf",
    "bgr2010_ecb966": "https://www.ecb.europa.eu/pub/pdf/scpwps/ecbwp966.pdf",
    "kaenzig2021_mpra106249": "https://mpra.ub.uni-muenchen.de/106249/1/MPRA_paper_106249.pdf",
    "dkw2026_feds010": "https://www.federalreserve.gov/econres/feds/files/2026010pap.pdf",
    "arxiv2607.09951": "https://arxiv.org/pdf/2607.09951",
    "bbe2005_nber10220": "https://www.nber.org/system/files/working_papers/w10220/w10220.pdf",
    "bbe2005_feds200403": "https://www.federalreserve.gov/pubs/feds/2004/200403/200403pap.pdf",
    "wz2006_nber12200": "https://www.nber.org/system/files/working_papers/w12200/w12200.pdf",
    "arxiv2606.31675": "https://arxiv.org/pdf/2606.31675",
    "arxiv2610.29578": "https://arxiv.org/pdf/2610.29578",
    # Not core: a paper that cannot be opened is left out of the reference list.
    "gebele2026_arxiv2601.01706": "https://arxiv.org/pdf/2601.01706",
    "manski2006": "https://faculty.wcas.northwestern.edu/cfm754/prediction_markets.pdf",
    "manski2006_b": "https://www.nber.org/system/files/working_papers/w10359/w10359.pdf",
    "kilian2009": "https://cepr.org/system/files/publication-files/DP5994.pdf",
    "caldara2022": "https://www.matteoiacoviello.com/gpr_files/GPR_PAPER.pdf",
    "caldara2022_b": "https://www.federalreserve.gov/econres/ifdp/files/ifdp1222r1.pdf",
    "sw2002": "https://www.princeton.edu/~mwatson/papers/Stock_Watson_JASA_2002.pdf",
    "bai_ng2002": "http://www.columbia.edu/~sn2294/pub/ecta02.pdf",
    "jorda2005": "https://econwpa.ub.uni-muenchen.de/econ-wp/mac/papers/0403/0403016.pdf",
    "politis_romano1994": "https://statistics.stanford.edu/sites/g/files/sbiybj33946/files/media/file/EFS%20NSF%20365.pdf",
    "clark_west2007": "https://www.kansascityfed.org/documents/5368/pdf-RWP05-05.pdf",
    "dm1995": "https://www.sas.upenn.edu/~fdiebold/papers/paper68/pa.dm.pdf",
    "zou_hastie2005": "https://hastie.su.domains/Papers/elasticnet.pdf",
    "breiman2001": "https://www.stat.berkeley.edu/~breiman/randomforest2001.pdf",
    "pedregosa2011": "https://www.jmlr.org/papers/volume12/pedregosa11a/pedregosa11a.pdf",
    "boc2020_39": "https://www.bankofcanada.ca/wp-content/uploads/2020/09/swp2020-39.pdf",
    "sw2002b_macro": "https://www.princeton.edu/~mwatson/papers/Stock_Watson_JBES_2002.pdf",
    "hln1997": "https://www.sciencedirect.com/science/article/pii/S0169207096007194/pdf",
    "campbell_thompson2008": "https://dash.harvard.edu/bitstream/handle/1/2622619/campbell_predictingexcess.pdf",
    "kilian_murphy2014": "https://cepr.org/system/files/publication-files/DP7753.pdf",
    "politis_white2004": "https://mathweb.ucsd.edu/~politis/SBblock-revER.pdf",
    "dark_shipping2025": "https://users.ox.ac.uk/~wadh4073/research_files/Dark_Shipping.pdf",
    "clark_mccracken2011": "https://s3.amazonaws.com/real.stlouisfed.org/wp/2011/2011-025.pdf",
    "akv2011": "https://www.federalreserve.gov/pubs/ifdp/2011/1022/ifdp1022.pdf",
    "ryan_michieka2024": "https://arxiv.org/pdf/2409.00769",
    "imf2026_218": "https://www.imf.org/-/media/files/publications/wp/2026/english/wpiea2026218-print-pdf.pdf",
    "oxford1115": "https://users.ox.ac.uk/~wadh4073/research_files/GeoPol_OilPrices_GV_FZ.pdf",
    "arslanalp2021": "https://www.elibrary.imf.org/downloadpdf/journals/001/2021/225/001.2021.issue-225-en.pdf",
    "ng2026": "https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5331995",
}

if __name__ == "__main__":
    for k, u in PAPERS.items():
        try:
            b = get(u, f"papers/{k}.pdf", tries=3, pause=1)
            print("OK  ", k, len(b), b[:5])
        except Exception as e:
            print("FAIL", k, repr(e)[:160])
