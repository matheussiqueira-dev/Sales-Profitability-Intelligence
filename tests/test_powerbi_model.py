import json
import re
from pathlib import Path

import pytest

from scripts.generate_powerbi import MEASURES

TABLES = Path("powerbi/project/SalesProfitability.SemanticModel/definition/tables")
REPORT = Path("powerbi/project/SalesProfitability.Report")


def decimal_columns(tmdl: str) -> set[str]:
    return set(re.findall(r"^\tcolumn (\w+)\n\t\tdataType: decimal$", tmdl, re.MULTILINE))


@pytest.mark.parametrize("step", ["Snapshot", "SqlTyped"])
def test_both_sources_load_money_as_fixed_decimal(step):
    tmdl = (TABLES / "fact_sales.tmdl").read_text(encoding="utf-8")
    expected = decimal_columns(tmdl)
    assert "gross_revenue" in expected

    line = re.search(rf"^\s*{step} = Table\.TransformColumnTypes\(.*$", tmdl, re.MULTILINE)
    assert line, f"{step} sem conversão de tipos"
    assert set(re.findall(r'\{"(\w+)",Currency\.Type\}', line.group())) == expected


def test_postgresql_mode_uses_the_typed_step():
    tmdl = (TABLES / "fact_sales.tmdl").read_text(encoding="utf-8")
    assert 'if SourceMode = "PostgreSQL" then SqlTyped else Snapshot' in tmdl


def test_return_rate_is_formatted_as_percentage():
    tmdl = (TABLES / "fact_sales.tmdl").read_text(encoding="utf-8")
    assert re.search(r"measure 'Taxa de Devolução' = .*\n\t\tformatString: 0\.00%\n", tmdl)


def literal(value):
    return value["expr"]["Literal"]["Value"]


def load(path):
    return json.loads((REPORT / path).read_text(encoding="utf-8"))


def test_simulator_discount_is_single_choice_and_always_visible():
    objects = load("definition/pages/simulator/visuals/discount/visual.json")["visual"]["objects"]
    assert literal(objects["selection"][0]["properties"]["strictSingleSelect"]) == "true"
    assert literal(objects["data"][0]["properties"]["mode"]) == "'Dropdown'"


def test_simulator_states_when_the_scenario_is_not_viable():
    card = load("definition/pages/simulator/visuals/kpi3/visual.json")["visual"]
    field = card["query"]["queryState"]["Values"]["projections"][0]["field"]
    assert field["Measure"]["Property"] == "Volume Necessário"

    tmdl = (TABLES / "fact_sales.tmdl").read_text(encoding="utf-8")
    expression = re.search(r"measure 'Volume Necessário' = (.*)\n", tmdl)
    assert expression
    assert expression.group(1) == MEASURES["Volume Necessário"]
    assert '[Margem Simulada]<=0,"Inviável"' in expression.group(1)


def test_project_theme_is_registered_in_the_report():
    report = load("definition/report.json")
    theme = report["themeCollection"]["customTheme"]
    assert theme["type"] == "RegisteredResources"
    package = next(p for p in report["resourcePackages"] if p["name"] == theme["type"])
    item = next(i for i in package["items"] if i["name"] == theme["name"])
    assert item["type"] == "CustomTheme"

    registered = REPORT / "StaticResources/RegisteredResources" / item["path"]
    source = json.loads(Path("powerbi/theme.json").read_text(encoding="utf-8"))
    assert json.loads(registered.read_text(encoding="utf-8")) == source
