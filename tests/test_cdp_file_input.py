import asyncio
import json

import pytest

from chatgpt_web2api.cdp_driver import CDPDriver


@pytest.mark.asyncio
async def test_attach_files_accepts_file_transferred_to_replacement_input(tmp_path, monkeypatch):
    attachment = tmp_path / "sample.txt"
    attachment.write_text("sample")
    driver = object.__new__(CDPDriver)
    state = json.dumps({
        "selected": ["sample.txt"],
        "text": "",
        "files": [{
            "name": "sample.txt",
            "size": attachment.stat().st_size,
            "type": "text/plain",
            "connected": True,
        }]
    })
    js_calls = iter([True, True, state, state])
    monkeypatch.setattr(driver, "_js", lambda *a, **k: _async_value(next(js_calls)))
    monkeypatch.setattr(asyncio, "sleep", _no_sleep)

    cdp_calls = []

    async def fake_cdp(method, params=None, timeout=20):
        cdp_calls.append((method, params))
        if method == "DOM.getDocument":
            return {"result": {"root": {"nodeId": 1}}}
        if method == "DOM.querySelectorAll":
            return {"result": {"nodeIds": [10]}}
        if method == "DOM.describeNode":
            return {"result": {"node": {"attributes": [
                "type", "file", "aria-label", "Attach files"
            ]}}}
        if method == "DOM.setFileInputFiles":
            return {"result": {}}
        raise AssertionError(method)

    monkeypatch.setattr(driver, "_cdp", fake_cdp)
    await driver.attach_files([str(attachment)], timeout=1)

    selected_nodes = [
        params["nodeId"] for method, params in cdp_calls
        if method == "DOM.setFileInputFiles"
    ]
    assert selected_nodes == [10]


async def _async_value(value):
    return value


async def _no_sleep(_seconds):
    return None
