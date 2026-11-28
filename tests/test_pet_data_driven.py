"""YAML 数据驱动用例：从 data/pet_cases.yaml 读取并参数化执行。"""
import os

import pytest
import yaml

DATA_FILE = os.path.join(os.path.dirname(__file__), "..", "data", "pet_cases.yaml")


def _load_cases():
    with open(DATA_FILE, "r", encoding="utf-8-sig") as f:  # utf-8-sig 去掉 BOM
        return yaml.safe_load(f)["cases"]


CASES = _load_cases()


@pytest.mark.parametrize("case", CASES, ids=[c["name"] for c in CASES])
def test_data_driven(client, case):
    method = case["method"].upper()
    path = case["path"]
    params = case.get("params")
    body = case.get("body")

    status, resp = client._request(method, path, params=params, json=body)

    assert status == case["expect_status"], f"期望 {case['expect_status']}，实际 {status}: {resp}"
    if "expect_json" in case:
        for key, value in case["expect_json"].items():
            assert resp is not None
            if isinstance(resp, dict):
                assert resp.get(key) == value, f"{key} 期望 {value}，实际 {resp.get(key)}"
