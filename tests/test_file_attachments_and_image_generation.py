"""Coverage for browser-backed file upload and image-generation interfaces."""

import base64
import shutil

import pytest

from chatgpt_web2api.api_server import APIServer
from chatgpt_web2api.mcp_server import (
    ChatCompletionInput,
    GenerateImageInput,
    _build_tools,
    _materialize_mcp_attachments,
)


def _item(data=b"sample", filename="sample.txt", mime="text/plain"):
    return {
        "filename": filename,
        "mime_type": mime,
        "content_base64": base64.b64encode(data).decode("ascii"),
    }


def test_rest_attachment_decoder_materializes_and_cleans_files():
    paths, root, error = APIServer._decode_attachments({"attachments": [_item()]})
    try:
        assert error is None
        assert len(paths) == 1
        with open(paths[0], "rb") as f:
            assert f.read() == b"sample"
    finally:
        if root:
            shutil.rmtree(root, ignore_errors=True)


def test_rest_attachment_decoder_rejects_bad_base64():
    paths, root, error = APIServer._decode_attachments(
        {"attachments": [{"filename": "bad.txt", "mime_type": "text/plain", "content_base64": "%%%"}]}
    )
    assert paths == []
    assert root is None
    assert "base64" in error.lower()


def test_rest_attachment_decoder_accepts_empty_attachment_list():
    paths, root, error = APIServer._decode_attachments({})
    assert paths == []
    assert root is None
    assert error is None


def test_mcp_attachment_materializer_creates_file():
    paths, root = _materialize_mcp_attachments([_item()])
    try:
        assert len(paths) == 1
        with open(paths[0], "rb") as f:
            assert f.read() == b"sample"
    finally:
        if root:
            shutil.rmtree(root, ignore_errors=True)


def test_mcp_schemas_and_tool_catalog_expose_new_capabilities():
    assert "attachments" in ChatCompletionInput.model_json_schema()["properties"]
    assert "prompt" in GenerateImageInput.model_json_schema()["properties"]
    assert "generate_image" in {tool.name for tool in _build_tools()}
