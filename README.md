# External Lab Results to FHIR

## Business problem

At fictional Cedar Clinic, staff look up a patient and re-enter each outside lab result by hand. This case study follows one final **6.8% HbA1c** from Aster Lab's HL7 v2.5.1 message to the clinic's existing test chart. The local exchange filed the result on `patient-001`, recognized a byte-for-byte resend, and routed four exceptions for review. All six acceptance scenarios passed.

## Follow the 6.8% result

| Question | What the case shows | Evidence |
| --- | --- | --- |
| Which chart should receive it? | Two test charts had the number `SYN-01042`. Only one carried that number under Cedar Clinic's identifier system. | [Acceptance criteria](#first-user-story-and-acceptance-criteria) · [Proposed BPMN diagram](docs/workflows/proposed-workflow.png) · [Patient matching rule](docs/mapping/identifiers.md) |
| What does the clinic file? | The measurement becomes a FHIR R4 Observation. A DiagnosticReport links to it, and both records reference the matched patient. | [Source message](docs/mapping/source-message.md) · [Field mapping](docs/mapping/clinical-result.md) |
| How is the percent unit checked? | The original Observation passed the clinic profile. Removing only `valueQuantity.code` produced one error for the missing code, even though the display unit still read `%`. | [Observation profile](conformance/StructureDefinition-final-hba1c.json) · [Validator outputs and warnings](docs/implementation-guide.md#day-8-validator-results) |
| What actually appeared on the charts? | The first delivery added one final 6.8% result and its report. The resend added zero records. Each of the four holds recorded a reason and a review team, with zero chart writes. | [First delivery](evidence/exchange/first-delivery.json) · [Resend and four holds](evidence/exchange/resend-and-holds.json) |

## Project scope

The exchange begins when one outside lab sends one final HbA1c result to the clinic in an HL7 v2 message. All patient records, identifiers, messages, and results are fictional. The exchange runs in a test environment.

- **Successful delivery.** When the patient identifier and its issuer match exactly one existing clinic patient and the result data are valid, the receiving system maps the result to FHIR. The measurement appears on that patient's test chart with the same test, value, unit, and final status as the lab message.
- **Held result.** If the clinic finds zero or multiple patient matches, or required data are missing or invalid, the system records the reason and holds the result for review. It does not post the result to any chart.
- **Exact resend.** If the lab sends the identical message again after successful delivery, the chart still shows one result.

The demo ends when the result is available on the chart, an exact resend is recognized, or a hold is recorded for staff review. Ordering the test, creating a patient chart, correcting a previously delivered result, releasing a held result, and clinical follow-up are outside this demo.

## Current workflow

The current workflow and staff responsibilities are assumptions to review with the roles below.

1. The outside lab finalizes the HbA1c result and sends the report to the clinic.
2. A clinic staff member compares the patient details on the report with the clinic's registration records. If they cannot identify one existing chart, they set the report aside for review before entering anything.
3. Once the chart is identified, the staff member opens it, enters the test name, value, unit, and final status from the report, and saves the entry.
4. The clinician can now see the result on that patient's chart.

## Proposed workflow

1. The lab finalizes and sends the result in an HL7 v2 message.
2. The receiving system uses the patient identifier and the organization that issued it to look for an existing patient.
3. If there are zero or multiple matches, the system records the specific reason and routes the held result to the clinic's patient identity specialist. The result stays off every chart.
4. If exactly one patient matches, the system checks the result data. It routes a result with missing or invalid data to the clinic's interface team, which supports the connection to the lab. The result stays off the chart.
5. For a valid, uniquely matched result, the system checks whether the exact message was already delivered. If so, the chart keeps its existing result. Otherwise, the system converts the message to FHIR records and makes the result available on the matched patient's test chart.

FHIR is a standard for exchanging healthcare information. In this workflow, a FHIR Observation represents the individual measurement and a DiagnosticReport links to it. See [HL7's explanation of laboratory observations and reports](https://hl7.org/fhir/R4/observation.html) and the [HL7 v2-to-FHIR mapping guide](https://hl7.org/fhir/uv/v2mappings/implementation_considerations.html).

### Who reviews a patient identity hold

In this fictional clinic, the **patient identity specialist** owns each held result with zero or multiple patient matches. The hold reason tells the specialist where to start.

| Hold reason | What the specialist checks |
| --- | --- |
| No matching chart | Compare the identifier and its issuing organization on the lab message with the clinic's registration records. If either detail is missing or conflicts with the clinic's records, ask the lab to confirm what it sent. |
| Multiple matching charts | Review the registration records that share the identifier and issuer. Compare the name and date of birth, when available, as supporting details. If more than one chart remains plausible, keep the hold open. |

The specialist keeps ownership while the lab checks its source details or the clinic's interface team checks how the receiving system read the message. The result stays off every chart during review. The demo ends at the documented hold. For background on patient matching, see the [federal SAFER Guide on patient identification](https://healthit.gov/resources/2025-safer-guide-patient-identification/).

## Workflow diagrams

Open a preview to zoom in, or download the editable file to inspect it in a BPMN modeler.

| Model | Preview | Editable BPMN |
| --- | --- | --- |
| Current manual workflow | [View diagram](docs/workflows/current-workflow.png) | [Download BPMN](docs/workflows/current-workflow.bpmn) |
| Proposed HL7 v2-to-FHIR exchange | [View diagram](docs/workflows/proposed-workflow.png) | [Download BPMN](docs/workflows/proposed-workflow.bpmn) |

[Roles and handoffs](docs/workflows/roles-and-handoffs.md) · [Workflow review and acceptance criteria mapping](docs/workflows/workflow-review.md)

## Message and field mapping

Start with the [annotated HbA1c message](docs/mapping/source-message.md) or [download the HL7 v2.5.1 test input](examples/hl7v2/final-hba1c.hl7).

The [identifier mapping](docs/mapping/identifiers.md) shows how Cedar Clinic finds the patient chart and distinguishes an exact resend from a first delivery.

The [clinical result mapping](docs/mapping/clinical-result.md) traces the HbA1c value, unit, statuses, timestamps and chart links into the FHIR R4 measurement and report.

The [worked example](docs/mapping/worked-example.md) follows one delivery into the [expected FHIR R4 records](examples/fhir-r4/expected-final-hba1c.json) and reviews the chart or hold outcome for all six acceptance scenarios.

## Implementation guide

The guide explains why an existing FHIR field fits the percent-unit requirement and how the clinic tested it. Two worked examples show where the same result would appear in a clinical document and how an EHR-launched viewer would request permission to read it. [Field or extension decision](docs/implementation-guide.md#why-use-an-existing-field-for-the-percent-unit) · [C-CDA Results Section](docs/implementation-guide.md#finding-the-same-hba1c-in-a-c-cda-results-section) · [SMART on FHIR launch](docs/implementation-guide.md#reading-the-same-result-from-an-ehr-launched-smart-app)

## Run the local exchange

From the repository root, use Python 3.10 or later in a macOS or Linux shell. The receiver uses Python's built-in SQLite library. The `chart` command reads the FHIR resources stored for a test patient. [Exchange demo](demo/exchange.py)

```sh
# Use a fresh temporary database for this run.
demo_db="$(mktemp -d)/exchange.sqlite3"
# Register the existing fictional patient, then read the empty chart.
python3 demo/exchange.py --db "$demo_db" seed
python3 demo/exchange.py --db "$demo_db" chart patient-001
# Deliver the lab message, then read the chart again.
python3 demo/exchange.py --db "$demo_db" receive examples/hl7v2/final-hba1c.hl7
python3 demo/exchange.py --db "$demo_db" chart patient-001
# Resend the same file and inspect the chart one more time.
python3 demo/exchange.py --db "$demo_db" receive examples/hl7v2/final-hba1c.hl7
python3 demo/exchange.py --db "$demo_db" chart patient-001
```

The chart starts as `[]`. The first delivery returns `filed` and the chart contains `Observation/obs-a1c-001` and its linked report. The second delivery returns `resend`. The final chart contains the same two records.

## First user story and acceptance criteria

As a clinic staff member, I want a finalized external lab result to appear on the correct patient's chart so I can review it without re-entering it.

Each scenario uses fictional test records. A patient match uses both the identifier and its issuing organization. Compare the test charts before and after delivery to see whether the message added a result.

| Requirement and scenario | Given | When | Expected outcome |
| --- | --- | --- | --- |
| LAB-01 · First delivery | Exactly one chart matches. The lab's final report gives an HbA1c of 6.8%. | The clinic receives the valid message for the first time. | The matched chart gains one HbA1c result with value 6.8, unit %, and final status. Every other chart keeps its prior result count. |
| LAB-02 · No match | A chart has the same identifier but a different issuer. No chart matches both. | The clinic receives an otherwise valid result. | The hold records zero matches and routes to the patient identity specialist. No chart gains a result. |
| LAB-02 · Multiple matches | Two test charts share the identifier and issuer. | The clinic receives an otherwise valid result. | The hold records multiple matches and routes to the patient identity specialist. No chart gains a result. |
| LAB-03 · Exact resend | LAB-01 has succeeded. | The lab sends the identical message a second time. | The matched chart still shows exactly one result from that message, with the original test, value, unit, and status. No other chart gains a result. |
| LAB-04 · Missing unit | One chart matches and the final HbA1c message contains a numeric value but no unit. | The clinic receives the incomplete message. | The hold identifies the missing unit and routes to the clinic's interface team. No chart gains a result. |
| LAB-04 · Invalid value | One chart matches and the HbA1c message gives the value as “unknown” with unit %. | The clinic receives the message. | The hold identifies the nonnumeric measurement and routes to the clinic's interface team. No chart gains a result. |

## Questions for discovery

- **Clinic operations.** What evidence and approval would be required before releasing a held result in a future workflow?
- **Lab interface team (resolved for this case).** Cedar Clinic issues the medical record number. Aster Lab returns its issuer as `CEDARCLINIC` in PID-3.4.1.
- **Receiving system team (verified in the demo).** The chart read returned the Observation and linked report under `patient-001`. Both resources reference that patient, and the two comparison charts stayed empty. [Before-and-after chart evidence](evidence/exchange/first-delivery.json)
