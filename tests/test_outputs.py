"""The paper, dashboard, README and card must show the same numbers, and those must follow from results/."""
import hashlib
import json
import re
import shutil
import subprocess

import pytest

from src.fetch.cache import ROOT
from src.report.numbers import numbers, p, two
from src.report.site import fill, rows
from src.report.tables import tex

N = json.loads((ROOT / "results/numbers.json").read_text())


def test_numbers_follow_from_the_results():
    assert numbers() == N


def test_paper_macros():
    t = (ROOT / "report/generated/numbers.tex").read_text()
    for k, v in N.items():
        assert f"\\newcommand{{\\{k}}}{{{tex(v)}}}\n" in t


@pytest.mark.parametrize("template,output", [("index.html", "site/index.html"), ("README.md", "README.md"), ("card.html", "docs/portfolio_card.html")])
def test_filled_templates(template, output):
    t = (ROOT / "src/report/templates" / template).read_text()
    assert fill(t, N | {"ForecastRows": rows(N)}) == (ROOT / output).read_text()


def test_site_data_equals_results():
    s = json.loads((ROOT / "site/data/results.json").read_text())
    m = json.loads((ROOT / "results/main.json").read_text())
    f = json.loads((ROOT / "results/forecast.json").read_text())
    for a in ("political", "portwatch"):
        for q in ("early", "late"):
            assert s["arms"][a][q] == pytest.approx([m["arms"][a][q][k] for k in ("est", "lo", "hi")], abs=1e-4)
    assert s["tests"][0]["h1"][0] == pytest.approx(m["main"]["theta1"], abs=1e-4)
    assert [x["r2"][2] for x in s["forecast"]] == pytest.approx([100 * x["r2_C"] for x in f["table"]], abs=0.01)


def test_no_number_is_typed_by_hand_in_the_result_sections():
    """Estimates in the text have the form 0.xxx. In the result sections they must come from macros."""
    for n in ("abstract", "results", "robustness", "favar", "forecasts", "conclusion"):
        t = (ROOT / f"report/sections/{n}.tex").read_text()
        assert not [x for x in re.findall(r"(?<![\w.])\d\.\d{3}(?!\d)", t)], n


def test_every_macro_in_the_paper_exists():
    known = set(re.findall(r"\\newcommand\{\\(\w+)\}", (ROOT / "report/generated/numbers.tex").read_text()))
    for f in (ROOT / "report/sections").glob("*.tex"):
        used = set(re.findall(r"\\((?:Main|Match|Yard|PwAlone|Arm|Rob|Loo|Placebo|Power|False|Cut|Gap|Drop|Sd|Vis|Tank|Transit|MaxWeek|Share|Var|Irf|Lp|Fc|Htwo)\w*)", f.read_text()))
        assert used <= known, (f.name, used - known)


def test_preregistration_is_unchanged():
    h = hashlib.sha256((ROOT / "PREREGISTRATION.md").read_bytes()).hexdigest()
    assert h == json.loads((ROOT / "results/main.json").read_text())["meta"]["preregistration_sha256"]


def test_pdf_on_the_site_is_the_paper():
    assert (ROOT / "site/report.pdf").read_bytes() == (ROOT / "report/report.pdf").read_bytes()


@pytest.mark.skipif(not shutil.which("pdftotext"), reason="needs pdftotext")
def test_pdf_has_the_current_numbers():
    t = subprocess.run(["pdftotext", ROOT / "report/report.pdf", "-"], capture_output=True, text=True).stdout
    t = re.sub(r"\s+", " ", t)
    for k in ("MainHoneEst", "MainHoneCI", "MainHtwoCI", "YardEst", "GapSix", "VarOnePolCI", "FcBestFive", "RobWtiHtwo", "PlaceboShare"):
        assert N[k] in t, k


def test_the_change_after_august_always_has_both_p_values():
    """Wherever a text gives the p-value of H2, the value after the correction for two tests stands next to it."""
    m = json.loads((ROOT / "results/main.json").read_text())["main"]
    assert abs(two(m) - m["p2_holm"]) < 1e-12
    files = [*(ROOT / "report/sections").glob("*.tex"), ROOT / "src/report/templates/README.md", ROOT / "src/report/templates/index.html"]
    seen = 0
    for path in files:
        text = path.read_text()
        for x in re.finditer(r"(\w+Htwo)Cal\b", text):
            seen += 1
            assert x[1] + "Holm" in text[x.end():x.end() + 40], (path.name, x[0])
    assert seen >= 10


def test_the_dashboard_rounds_like_the_paper():
    """The page rounds the values in results.json itself. It must arrive at the numbers in the paper's tables."""
    site = json.loads((ROOT / "site/data/results.json").read_text())
    main, rob = [json.loads((ROOT / f"results/{x}.json").read_text()) for x in ("main", "robustness")]
    raw = [main["main"], main["matched"], *rob["variants"]]
    assert len(raw) == len(site["tests"])
    for e, s in zip(raw, site["tests"]):
        assert [f"{x:.3f}" for x in s["h1"] + s["h2"]] == [f"{e[k]:.3f}" for k in ("theta1", "theta1_lo", "theta1_hi", "b2", "b2_lo", "b2_hi")], s["name"]
        assert [p(x) for x in (s["h1_p"], s["h2_p"], s["h2_two"])] == [p(x) for x in (e["p1"], e["p2_calibrated"], two(e))], s["name"]


def test_the_power_figure_always_has_its_condition():
    """Outside the registered sentence, "times out of 10" is said of the registered test and stands next to the cap."""
    registered = "The test would have found a gap of the size in G6 about 9 times out of 10"
    seen = 0
    for path in [*(ROOT / "report/sections").glob("*.tex"), ROOT / "README.md", ROOT / "site/index.html", ROOT / "docs/portfolio_card.html"]:
        text = path.read_text().replace(r"\PowerTimes{}", "9")
        for x in re.finditer(r"9 times out of 10", text.replace(registered, "")):
            near = text.replace(registered, "")[max(0, x.start() - 250):x.end() + 200]
            assert "registered test" in near and re.search(r"\bcaps?\b|limits the weight", near), path.name
            seen += 1
    assert seen >= 6


def test_the_second_audit_changed_no_registered_estimate():
    a, m = [json.loads((ROOT / f"results/{x}.json").read_text()) for x in ("after_second_audit", "main")]
    assert a["registered"] is False
    assert all(a["main"][k] == pytest.approx(m["main"][k], abs=1e-12) for k in ("theta1", "theta1_lo", "theta1_hi", "b2", "b2_lo", "b2_hi", "p1", "p2"))
    assert a["visibility"]["registered_late"] == pytest.approx(float(N["VisLateR"]), abs=5e-4)
