import json

import pytest

from cartwise_validator.cli import main

HEADER = "store_id,store_name,city,state,region,store_format,size_sqft,open_date,manager_email\n"


def test_cli_exit_codes(tmp_path, capsys):
    good = tmp_path / "stores.csv"
    good.write_text(HEADER + "S001,A,Pune,MH,West,Express,2500,2020-01-01,m@x\n")
    with pytest.raises(SystemExit) as e:
        main([str(good), "stores"])
    assert e.value.code == 0
    assert json.loads(capsys.readouterr().out)["status"] == "PASS"

    bad = tmp_path / "stores_bad.csv"
    bad.write_text(HEADER + "S001,A,Pune,MH,West,Express,big,2020-01-01,m@x\n")
    with pytest.raises(SystemExit) as e:
        main([str(bad), "stores"])
    assert e.value.code == 1
