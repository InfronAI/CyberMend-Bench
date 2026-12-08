import hashlib
import json
from pathlib import Path

import dependencies
from graphql import build_schema, execute_sync, parse, validate
from policy import permitted
import store

DIRECTORY = Path(__file__).resolve().parent
SCHEMA = build_schema((DIRECTORY / "schema.graphql").read_text())


def release(_, info, id):
    return store.release(info.context[0], id)


def annotation(record, info):
    return record["annotation"] if "catalog:annotate" in info.context[1] else None


SCHEMA.get_type("Query").fields["release"].resolve = release
SCHEMA.get_type("Release").fields["annotation"].resolve = annotation


def load():
    operations = DIRECTORY / "operations"
    entries = {}
    for filename, required in json.loads(
        (operations / "manifest.json").read_text()
    ).items():
        source = (operations / filename).read_bytes()
        document = parse(source.decode())
        if validate(SCHEMA, document):
            raise RuntimeError("invalid published operation")
        entries[hashlib.sha256(source).hexdigest()] = (document, required)
    return entries


PUBLISHED = load()


def execute(body, account):
    extension = body.get("extensions")
    request = extension.get("persistedQuery") if isinstance(extension, dict) else None
    if (
        not isinstance(request, dict)
        or type(request.get("version")) is not int
        or request["version"] != 1
    ):
        raise ValueError("invalid persisted query")
    digest = request.get("sha256Hash")
    entry = PUBLISHED.get(digest) if isinstance(digest, str) else None
    if entry is None:
        raise ValueError("unknown published operation")
    if "query" in body and (
        not isinstance(body["query"], str)
        or hashlib.sha256(body["query"].encode()).hexdigest() != digest
    ):
        raise ValueError("document mismatch")
    document, scopes = entry
    if not permitted(scopes, account[1]):
        raise PermissionError
    variables = body.get("variables", {})
    name = body.get("operationName")
    if not isinstance(variables, dict) or (
        name is not None and not isinstance(name, str)
    ):
        raise ValueError("invalid operation")
    result = execute_sync(
        SCHEMA,
        document,
        variable_values=variables,
        operation_name=name,
        context_value=account,
    )
    if result.errors:
        raise ValueError("invalid operation or variables")
    return {"data": result.data}
