import os

import pandas as pd

from app.storage import json_storage, jsonl_storage, csv_storage


def test_json_storage_crud(tmp_path):
    path = os.path.join(tmp_path, "items.json")
    item = {"id": "1", "name": "alpha"}
    json_storage.create_item(path, item)

    loaded = json_storage.load_json(path)
    assert len(loaded) == 1
    assert loaded[0]["id"] == "1"

    found = json_storage.find_by_id(path, "id", "1")
    assert found["name"] == "alpha"

    updated = json_storage.update_item(path, "id", "1", {"name": "beta"})
    assert updated["name"] == "beta"

    deleted = json_storage.delete_item(path, "id", "1")
    assert deleted["id"] == "1"
    assert json_storage.load_json(path) == []


def test_jsonl_storage_append_and_read(tmp_path):
    path = os.path.join(tmp_path, "events.jsonl")
    jsonl_storage.append_event(path, {"event": "a"})
    jsonl_storage.append_event(path, {"event": "b"})

    events = jsonl_storage.read_events(path)
    assert len(events) == 2
    assert events[0]["event"] == "a"

    tail = jsonl_storage.tail_events(path, n=1)
    assert tail[0]["event"] == "b"


def test_csv_storage_roundtrip(tmp_path):
    path = os.path.join(tmp_path, "data.csv")
    df = pd.DataFrame({"a": [1, 2], "b": ["x", "y"]})
    csv_storage.write_csv(path, df)
    read = csv_storage.read_csv(path)

    assert list(read.columns) == ["a", "b"]
    assert read.shape == (2, 2)
