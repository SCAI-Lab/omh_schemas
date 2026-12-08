# Validates the ROS4HC test data. ROS4HC schemas only exist as wildcard (*-1.x.json) files that use relative
# $refs, so they are resolved from the local file system instead of through the w3id-based resolver store.
#
# Test data is matched to schemas by file name:
#   test-data/ros4hc/<name>-sample-body-data.json                     -> schema/ros4hc/<name>-1.x.json
#   test-data/ros4hc/full-sample-data/<name>-full-sample-data*.json   -> schema/ros4hc/<name>-info-1.x.json
# Files under test-data/ros4hc/deprecated are skipped.
#
# Every signal, i.e. every <name> with a schema/ros4hc/<name>-info-1.x.json, must have both a body sample and a
# full sample; a missing one counts as a failure.
import json
import os
import pathlib
import re
import sys

from jsonschema import Draft7Validator, FormatChecker, RefResolver

ros4hc_namespace = "ros4hc"

body_data_pattern = re.compile(r"^(?P<name>.+)-sample-body-data\.json$")
full_data_pattern = re.compile(r"^(?P<name>.+)-full-sample-data.*\.json$")


def _load_local_schema(uri: str) -> dict:
    with open(pathlib.Path(uri[len("file://"):])) as file:
        return json.load(file)


def _schema_path_for(data_path: pathlib.Path, schema_dir: pathlib.Path):
    body_match = body_data_pattern.match(data_path.name)
    if body_match:
        return schema_dir / "{}-1.x.json".format(body_match.group("name"))

    full_match = full_data_pattern.match(data_path.name)
    if full_match:
        return schema_dir / "{}-info-1.x.json".format(full_match.group("name"))

    return None


def _validate(data_path: pathlib.Path, schema_path: pathlib.Path) -> bool:
    with open(schema_path) as file:
        schema = json.load(file)
    with open(data_path) as file:
        data = json.load(file)

    resolver = RefResolver(schema_path.as_uri(), schema, handlers={"file": _load_local_schema})
    validator = Draft7Validator(schema, resolver=resolver, format_checker=FormatChecker())
    errors = sorted(validator.iter_errors(data), key=lambda e: list(e.absolute_path))

    if not errors:
        return True

    print("Error: The data file '{}' should have passed validation against schema '{}', but failed with the "
          "following errors:".format(data_path, schema_path), file=sys.stderr)
    for error in errors:
        location = "/".join(str(segment) for segment in error.absolute_path) or "<root>"
        print("  - {}: {}".format(location, error.message), file=sys.stderr)
    print(file=sys.stderr)
    return False


def _check_sample_coverage(schema_dir: pathlib.Path, data_dir: pathlib.Path) -> int:
    """
    :return: the number of signals missing a body sample or a full sample
    """
    signals = sorted(p.name[:-len("-info-1.x.json")] for p in schema_dir.glob("*-info-1.x.json"))
    body_samples = {m.group("name") for m in (body_data_pattern.match(p.name) for p in data_dir.glob("*.json")) if m}
    full_samples = {m.group("name") for m in
                    (full_data_pattern.match(p.name) for p in (data_dir / "full-sample-data").glob("*.json")) if m}

    failures = 0
    for signal in signals:
        missing = []
        if signal not in body_samples:
            missing.append("test-data/{}/{}-sample-body-data.json".format(ros4hc_namespace, signal))
        if signal not in full_samples:
            missing.append("test-data/{}/full-sample-data/{}-full-sample-data.json".format(ros4hc_namespace, signal))
        if missing:
            print("Error: The ROS4HC signal '{}' has no test data: missing {}.".format(signal, ", ".join(missing)),
                  file=sys.stderr)
            failures += 1

    print("Checked test data coverage of {} ROS4HC signals.".format(len(signals)))
    return failures


def validate_ros4hc_data_files(schema_base_dir: str, test_data_base_dir: str) -> int:
    """
    :return: the number of validation failures
    """
    schema_dir = pathlib.Path(schema_base_dir, ros4hc_namespace).resolve()
    data_dir = pathlib.Path(test_data_base_dir, ros4hc_namespace).resolve()

    total_validated = 0
    total_failures = 0

    for path, dirnames, filenames in os.walk(data_dir):
        dirnames[:] = sorted(d for d in dirnames if d != "deprecated")

        for filename in sorted(filenames):
            if not filename.endswith(".json"):
                continue

            data_path = pathlib.Path(path, filename)
            schema_path = _schema_path_for(data_path, schema_dir)

            if schema_path is None or not schema_path.exists():
                print("Error: No ROS4HC schema found for data file '{}'.".format(data_path), file=sys.stderr)
                total_failures += 1
                continue

            total_failures += 0 if _validate(data_path, schema_path) else 1
            total_validated += 1

    print("Validated {} ROS4HC test data files.".format(total_validated))
    return total_failures + _check_sample_coverage(schema_dir, data_dir)
