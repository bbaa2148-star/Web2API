import asyncio
import json

import pytest

from chatgpt_web2api.cdp_driver import CDPDriver


@pytest.mark.asyncio
async def test_attach_files_verifies_live_input_and_retries_replaced_node(tmp_path, monkeypatch):
    attachment = tmp_path / "sample.txt"
    attachment.write_text("sample")
    driver = object.__new__(CDPDriver)
    js_calls = iter([True, True, json.dumps({"selected": ["sample.txt"], "text": ""})])
    monkeypatch.setattr(driver, "_js", lambda *a, **k: _async_value(next(js_calls)))
    monkeypatch.setattr(asyncio, "sleep", _no_sleep)

    cdp_calls = []

    async def fake_cdp(method, params=None, timeout=20):
        cdp_calls.append((method, params))
        if method == "DOM.getDocument":
            return {"result": {"root": {"nodeId": 1}}}
        if method == "DOM.querySelectorAll":
            n = sum(1 for m, _ in cdp_calls if m == "DOM.querySelectorAll")
            return {"result": {"nodeIds": [10 if n == 1 else 11]}}
        if method == "DOM.describeNode":
            return {"result": {"node": {"attributes": ["type", "file", "aria-label", "Attach files"]}}}
        if method == "DOM.setFileInputFiles":
            return {"result": {}}
        if method == "DOM.resolveNode":
            return {"result": {"object": {"objectId": str(params["nodeId"])}}}
        if method == "Runtime.callFunctionOn":
            value = ({"connected": False, "count": 0, "names": []}
                     if params["objectId"] == "10"
                     else {"connected": True, "count": 1, "names": ["sample.txt"]})
            return {"result": {"result": {"value": value}}}
        raise AssertionError(method)

    monkeypatch.setattr(driver, "_cdp", fake_cdp)
    await driver.attach_files([str(attachment)], timeout=1)
    selected_nodes = [p["nodeId"] for m, p in cdp_calls if m == "DOM.setFileInputFiles"]
    assert selected_nodes == [10, 11]


async def _async_value(value):
    return value


async def _no_sleep(_seconds):
    return None
