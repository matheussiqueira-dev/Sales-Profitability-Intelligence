import re
from pathlib import Path

import pytest

TABLES = Path("powerbi/project/SalesProfitability.SemanticModel/definition/tables")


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
