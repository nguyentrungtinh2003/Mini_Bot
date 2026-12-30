"""Sync Markdown files into a Gemini File Search store, uploading only the delta."""
import hashlib
import math
import os
import time

from google import genai
from google.genai import errors

STORE_NAME = os.getenv("STORE_NAME", "kb-bot-store")
CHUNK_SIZE = 400  # tokens per chunk
CHUNK_OVERLAP = 40


def get_client():
    return genai.Client(api_key=os.environ["API_KEY"])


def get_store(client):
    """Find the store by display name, or create it on the first run."""
    for store in client.file_search_stores.list():
        if store.display_name == STORE_NAME:
            return store
    return client.file_search_stores.create(config={"display_name": STORE_NAME})


def metadata_of(document):
    return {m.key: m.string_value for m in (document.custom_metadata or [])}


def classify(new_hash, old_hashes):
    """Decide what to do with an article, given the hashes already stored."""
    if not old_hashes:
        return "added"
    return "skipped" if new_hash in old_hashes else "updated"


def estimate_chunks(text):
    """The API does not report chunk counts, so estimate from the word count."""
    step = CHUNK_SIZE - CHUNK_OVERLAP
    return max(1, math.ceil((len(text.split()) - CHUNK_OVERLAP) / step))


def upload(client, store, record, digest, attempts=5):
    """Upload one file and wait until it is indexed. Retries on rate limits."""
    config = {
        "display_name": record["path"].name,
        "mime_type": "text/markdown",
        "custom_metadata": [
            {"key": "article_id", "string_value": record["id"]},
            {"key": "url", "string_value": record["url"]},
            {"key": "hash", "string_value": digest},
        ],
        "chunking_config": {"white_space_config": {
            "max_tokens_per_chunk": CHUNK_SIZE,
            "max_overlap_tokens": CHUNK_OVERLAP,
        }},
    }
    for attempt in range(1, attempts + 1):
        try:
            operation = client.file_search_stores.upload_to_file_search_store(
                file=str(record["path"]),
                file_search_store_name=store.name,
                config=config,
            )
            while not operation.done:
                time.sleep(3)
                operation = client.operations.get(operation)
            if operation.error:
                raise RuntimeError(operation.error)
            return
        except errors.APIError as error:
            if attempt == attempts or error.code not in (429, 500, 503):
                raise
            print(f"Error {error.code}, retrying in {30 * attempt}s...")
            time.sleep(30 * attempt)


def sync(records):
    """Upload new and changed articles. Return the counts."""
    client = get_client()
    store = get_store(client)

    existing = {}  # article_id -> documents already in the store
    for doc in client.file_search_stores.documents.list(parent=store.name):
        existing.setdefault(metadata_of(doc).get("article_id"), []).append(doc)

    counts = {"added": 0, "updated": 0, "skipped": 0, "failed": 0}
    chunks = 0
    for record in records:
        text = record["path"].read_text(encoding="utf-8")
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
        old_docs = [d for d in existing.get(record["id"], [])
                    if "FAILED" not in str(d.state)]
        action = classify(digest, [metadata_of(d).get("hash") for d in old_docs])
        if action != "skipped":
            try:
                upload(client, store, record, digest)
                # Remove the old version only after the new one is in place
                for doc in existing.get(record["id"], []):
                    client.file_search_stores.documents.delete(
                        name=doc.name, config={"force": True})
                chunks += estimate_chunks(text)
                print(f"{action}: {record['path'].name}")
            except Exception as error:  # keep going; the next run retries it
                print(f"failed: {record['path'].name}: {error}")
                action = "failed"
        counts[action] += 1

    print(f"Files embedded: {counts['added'] + counts['updated']}, "
          f"chunks (estimated): {chunks}")
    print(", ".join(f"{key}: {value}" for key, value in counts.items()))
    return counts
