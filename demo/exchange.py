"""Local receiver for the fictional four-segment HbA1c interface (Python 3.10+)."""

import argparse
import json
import math
import re
import sqlite3
from contextlib import closing
from datetime import datetime
from decimal import Decimal
from pathlib import Path


MRN_SYSTEM = "https://example.org/cedar-clinic/mrn"
IDENTITY_TEAM = "Patient identity specialist"
INTERFACE_TEAM = "Clinic interface team"


class Hold(Exception):
    def __init__(self, reason, queue=INTERFACE_TEAM):
        super().__init__(reason)
        self.queue = queue


def connect(path):
    db = sqlite3.connect(path, isolation_level=None)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    db.executescript("""
        CREATE TABLE IF NOT EXISTS patients (
            id TEXT PRIMARY KEY, system TEXT NOT NULL, value TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS filings (
            seq INTEGER PRIMARY KEY, app TEXT NOT NULL, facility TEXT NOT NULL,
            control_id TEXT NOT NULL, patient TEXT NOT NULL REFERENCES patients(id),
            payload BLOB NOT NULL, observation TEXT NOT NULL, report TEXT NOT NULL,
            UNIQUE(app, facility, control_id)
        );
        CREATE TABLE IF NOT EXISTS holds (
            queue TEXT NOT NULL, reason TEXT NOT NULL, payload BLOB NOT NULL
        );
    """)
    return db


def segments(payload):
    """Read the delimiter and segment conventions agreed for this one interface."""
    try:
        lines = payload.decode("ascii").split("\r")
    except UnicodeDecodeError:
        raise Hold("Expected an ASCII message") from None
    if len(lines) != 5 or lines[-1] or "\n" in "".join(lines):
        raise Hold("Expected four carriage-return-terminated segments")
    msh, pid, obr, obx = [line.split("|") for line in lines[:-1]]
    if [s[0] for s in (msh, pid, obr, obx)] != ["MSH", "PID", "OBR", "OBX"]:
        raise Hold("Expected MSH, PID, OBR and OBX in order")
    # MSH-1 is the separator itself. Include it so all indices equal field numbers.
    msh.insert(1, "|")
    if (field(msh, 2), field(msh, 9), field(msh, 12)) != (
        "^~\\&", "ORU^R01^ORU_R01", "2.5.1"
    ):
        raise Hold("Unsupported delimiters, message type or HL7 version")
    if msh[3:7] != ["ASTER-LIS", "ASTERLAB", "CEDAR-EHR", "CEDARCLINIC"] or not msh[10]:
        raise Hold("Unexpected sender, recipient or missing message control ID")
    return msh, pid, obr, obx


def field(segment, number):
    return segment[number] if number < len(segment) else ""


def match_patient(db, pid):
    identifier = field(pid, 3)
    if "~" in identifier:
        raise Hold("Multiple inbound identifiers require review", IDENTITY_TEAM)
    cx = identifier.split("^")
    if not field(cx, 0) or not field(cx, 3):
        raise Hold("Missing patient ID or issuer", IDENTITY_TEAM)
    if cx[3] != "CEDARCLINIC" or field(cx, 4) != "MR":
        raise Hold("Unrecognized patient issuer or ID type", IDENTITY_TEAM)
    rows = db.execute(
        "SELECT id FROM patients WHERE system = ? AND value = ?", (MRN_SYSTEM, cx[0])
    ).fetchall()
    if len(rows) != 1:
        raise Hold("Zero matches" if not rows else "Multiple matches", IDENTITY_TEAM)
    return rows[0]["id"]


def timestamp(value, label):
    if not re.fullmatch(r"[0-9]{14}[+-][0-9]{4}", value):
        raise Hold(f"{label}: expected timestamp with UTC offset")
    try:
        return datetime.strptime(value, "%Y%m%d%H%M%S%z").isoformat()
    except ValueError:
        raise Hold(f"{label}: invalid timestamp") from None


def test_code(source, label):
    parts = source.split("^")
    if len(parts) != 3 or parts[0] != "4548-4" or parts[2] != "LN":
        raise Hold(f"{label}: expected LOINC 4548-4")
    coding = {"system": "http://loinc.org", "code": parts[0]}
    if parts[1]:
        coding["display"] = parts[1]
    return {"coding": [coding]}


def make_resources(obr, obx, patient, seq):
    if field(obr, 25) != "F" or field(obx, 11) != "F":
        raise Hold("OBR-25 and OBX-11 must both be final")
    if field(obx, 2) != "NM" or not re.fullmatch(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)", field(obx, 5)):
        raise Hold("Nonnumeric value (OBX-5) or nonnumeric type (OBX-2)")
    number = Decimal(obx[5])
    value = float(number)
    if not math.isfinite(value) or Decimal(str(value)) != number:
        raise Hold("OBX-5 exceeds supported numeric precision")
    units = field(obx, 6).split("^")
    if not units[0]:
        raise Hold("Missing unit (OBX-6)")
    if units[0] != "%" or field(units, 2) != "UCUM":
        raise Hold("Unsupported unit (OBX-6)")
    accession = field(obr, 3).split("^")
    if not accession[0] or field(accession, 1) != "ASTERLAB" or field(obr, 24) != "CH":
        raise Hold("Missing or unsupported lab accession or service")

    subject = {"reference": f"Patient/{patient}"}
    observation = {
        "resourceType": "Observation", "id": f"obs-a1c-{seq:03d}",
        "status": "final", "code": test_code(field(obx, 3), "OBX-3"),
        "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/observation-category", "code": "laboratory"}]}],
        "subject": subject, "effectiveDateTime": timestamp(field(obx, 14), "OBX-14"),
        "valueQuantity": {"value": value, "unit": units[0], "system": "http://unitsofmeasure.org", "code": units[0]},
    }
    report = {
        "resourceType": "DiagnosticReport", "id": f"report-a1c-{seq:03d}",
        "status": "final", "code": test_code(field(obr, 4), "OBR-4"),
        "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/v2-0074", "code": obr[24]}]}],
        "subject": subject, "identifier": [{"system": "https://example.org/aster-lab/accessions", "value": accession[0]}],
        "effectiveDateTime": timestamp(field(obr, 7), "OBR-7"), "issued": timestamp(field(obr, 22), "OBR-22"),
        "result": [{"reference": f"Observation/{observation['id']}"}],
    }
    return observation, report


def receive(db, payload):
    # One locked transaction covers identity lookup, resend checking and filing.
    with db:
        db.execute("BEGIN IMMEDIATE")
        try:
            msh, pid, obr, obx = segments(payload)
            patient = match_patient(db, pid)
            seq = db.execute("SELECT COALESCE(MAX(seq), 0) + 1 FROM filings").fetchone()[0]
            observation, report = make_resources(obr, obx, patient, seq)
            key = (msh[3], msh[4], msh[10])
            old = db.execute("SELECT payload, patient FROM filings WHERE (app, facility, control_id) = (?, ?, ?)", key).fetchone()
            if old:
                if old["payload"] == payload and old["patient"] == patient:
                    return {"outcome": "resend", "patient": patient}
                raise Hold("Conflicting prior filing under the same message key")
            # A successful filing contains the original bytes and both linked resources.
            db.execute(
                "INSERT INTO filings (seq, app, facility, control_id, patient, payload, observation, report) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (seq, *key, patient, payload, json.dumps(observation), json.dumps(report)),
            )
            return {"outcome": "filed", "patient": patient}
        except Hold as hold:
            db.execute("INSERT INTO holds VALUES (?, ?, ?)", (hold.queue, str(hold), payload))
            return {"outcome": "held", "queue": hold.queue, "reason": str(hold)}


def chart(db, patient):
    if not db.execute("SELECT 1 FROM patients WHERE id = ?", (patient,)).fetchone():
        raise ValueError(f"Unknown chart: {patient}")
    rows = db.execute("SELECT observation, report FROM filings WHERE patient = ? ORDER BY seq", (patient,))
    return [json.loads(resource) for row in rows for resource in row]


def holds(db):
    return [dict(row) for row in db.execute("SELECT queue, reason FROM holds ORDER BY rowid")]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, required=True, help="Path to a local demo database")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("seed", help="Register the fictional patient-001")
    commands.add_parser("receive").add_argument("message", type=Path)
    commands.add_parser("chart").add_argument("patient_id")
    commands.add_parser("holds")
    args = parser.parse_args()
    with closing(connect(args.db)) as db:
        if args.command == "seed":
            db.execute("INSERT INTO patients VALUES (?, ?, ?) ON CONFLICT(id) DO NOTHING", ("patient-001", MRN_SYSTEM, "SYN-01042"))
            result = dict(db.execute("SELECT * FROM patients WHERE id = 'patient-001'").fetchone())
        elif args.command == "receive":
            result = receive(db, args.message.read_bytes())
        elif args.command == "chart":
            result = chart(db, args.patient_id)
        else:
            result = holds(db)
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
