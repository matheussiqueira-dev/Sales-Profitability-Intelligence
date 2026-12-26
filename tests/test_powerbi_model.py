import json
import re
from pathlib import Path

import pytest

from scripts.generate_powerbi import COLUMN_LABELS, MEASURES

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


PAGES = ["executive", "products", "customers", "channels", "simulator"]
FILTERS = {
    "filter_period": ("dim_date", "full_date", "'Between'"),
    "filter_channel": ("dim_channel", "channel_name", "'Dropdown'"),
    "filter_category": ("dim_product", "category", "'Dropdown'"),
}


@pytest.mark.parametrize("page", PAGES)
@pytest.mark.parametrize("name", FILTERS)
def test_every_page_has_the_same_synchronized_filters(page, name):
    entity, column, mode = FILTERS[name]
    container = load(f"definition/pages/{page}/visuals/{name}/visual.json")
    slicer = container["visual"]
    assert slicer["visualType"] == "slicer"
    field = slicer["query"]["queryState"]["Values"]["projections"][0]["field"]["Column"]
    assert field["Expression"]["SourceRef"]["Entity"] == entity
    assert field["Property"] == column
    assert literal(slicer["objects"]["data"][0]["properties"]["mode"]) == mode
    assert slicer["syncGroup"] == {
        "groupName": name,
        "fieldChanges": True,
        "filterChanges": True,
    }
    assert slicer["visualContainerObjects"]["general"][0]["properties"]["altText"]


@pytest.mark.parametrize("page", PAGES)
def test_visuals_fit_the_page_without_overlapping(page):
    size = load(f"definition/pages/{page}/page.json")
    boxes = []
    for path in sorted((REPORT / f"definition/pages/{page}/visuals").glob("*/visual.json")):
        p = json.loads(path.read_text(encoding="utf-8"))["position"]
        box = (p["x"], p["y"], p["x"] + p["width"], p["y"] + p["height"])
        assert box[0] >= 0 and box[1] >= 0, path
        assert box[2] <= size["width"] and box[3] <= size["height"], path
        for other in boxes:
            separate = (
                box[2] <= other[0] or other[2] <= box[0] or box[3] <= other[1] or other[3] <= box[1]
            )
            assert separate, path
        boxes.append(box)


def visuals(page):
    folder = REPORT / f"definition/pages/{page}/visuals"
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(folder.glob("*/visual.json"))]


@pytest.mark.parametrize("page", PAGES)
def test_columns_are_shown_with_readable_names(page):
    for container in visuals(page):
        for role in container["visual"]["query"]["queryState"].values():
            for item in role["projections"]:
                if "Column" in item["field"]:
                    label = item.get("displayName", item["field"]["Column"]["Property"])
                    assert label in COLUMN_LABELS.values(), (container["name"], label)


@pytest.mark.parametrize("page", PAGES)
def test_every_visual_has_its_own_alternative_text(page):
    texts = []
    for container in visuals(page):
        general = container["visual"]["visualContainerObjects"].get("general")
        assert general, container["name"]
        texts.append(literal(general[0]["properties"]["altText"]).strip("'"))
    assert all(20 <= len(text) <= 250 for text in texts), texts
    assert len(set(texts)) == len(texts)


@pytest.mark.parametrize("page", PAGES)
def test_keyboard_order_follows_the_reading_order(page):
    positions = [container["position"] for container in visuals(page)]
    reading = sorted(positions, key=lambda p: (p["y"], p["x"]))
    # no Power BI o maior tabOrder recebe o foco primeiro
    tab_orders = [p["tabOrder"] for p in reading]
    assert tab_orders == sorted(set(tab_orders), reverse=True)


@pytest.mark.parametrize("page", PAGES)
def test_every_visual_has_a_place_in_the_mobile_layout(page):
    boxes = []
    for folder in sorted((REPORT / f"definition/pages/{page}/visuals").iterdir()):
        path = folder / "mobile.json"
        assert path.exists(), path
        p = json.loads(path.read_text(encoding="utf-8"))["position"]
        box = (p["x"], p["y"], p["x"] + p["width"], p["y"] + p["height"])
        assert box[0] >= 0 and box[1] >= 0 and box[2] <= 324, path
        for other, _ in boxes:
            separate = (
                box[2] <= other[0] or other[2] <= box[0] or box[3] <= other[1] or other[3] <= box[1]
            )
            assert separate, path
        boxes.append((box, p["tabOrder"]))
    tables = (REPORT / f"definition/pages/{page}/visuals").glob("*/visual.json")
    for path in tables:
        visual = json.loads(path.read_text(encoding="utf-8"))["visual"]
        if visual["visualType"] != "tableEx":
            continue
        mobile = json.loads(path.with_name("mobile.json").read_text(encoding="utf-8"))
        widths = {
            c["selector"]["metadata"]: float(
                c["properties"]["value"]["expr"]["Literal"]["Value"].rstrip("D")
            )
            for c in mobile["objects"]["columnWidth"]
        }
        columns = [p["queryRef"] for p in visual["query"]["queryState"]["Values"]["projections"]]
        assert sum(widths[c] for c in columns) <= 300, path
    tab_orders = [order for _, order in sorted(boxes, key=lambda b: (b[0][1], b[0][0]))]
    assert tab_orders == sorted(set(tab_orders), reverse=True)
