# Map one final HbA1c result to FHIR R4

Aster Lab reports a measurement of **6.8%**. Cedar Clinic files one FHIR R4 (4.0.1) `Observation` for the measurement and one `DiagnosticReport` that points to it. The system first resolves the existing patient and checks the incoming fields. Only a valid first delivery creates these records. [Source message](../../examples/hl7v2/final-hba1c.hl7) · [Patient and delivery identifiers](identifiers.md)

## Measurement

| Source in HL7 v2.5.1 | FHIR R4 destination | Transformation and check |
| --- | --- | --- |
| OBX-3 = `4548-4^Hemoglobin A1c/Hemoglobin.total in Blood^LN` | `Observation.code.coding[0].system`, `.code`, `.display` | Translate `LN` to `http://loinc.org`, keep code `4548-4`, and copy the supplied display. The system and code together identify the supported blood HbA1c test. |
| OBX-2 = `NM`; OBX-5 = `6.8` | `Observation.valueQuantity.value` | Parse a decimal and emit the JSON number `6.8`. A blank value or text such as `unknown` triggers a validation hold. |
| OBX-6 = `%^percent^UCUM` | `Observation.valueQuantity.system`, `.code`, `.unit` | Map `UCUM` to `http://unitsofmeasure.org`. Use `%` for the code and display unit. Preserve the magnitude 6.8. A missing or unsupported unit triggers a hold. |
| OBX-11 = `F` | `Observation.status` | Translate the final flag to `final`. The receiver checks measurement status independently of report status. |
| ORU laboratory feed carrying this HbA1c test | `Observation.category[0].coding[0].system`, `.code` | The interface assigns `http://terminology.hl7.org/CodeSystem/observation-category` and `laboratory` to this measurement. |

## Report and chart links

| Source in HL7 v2.5.1 | FHIR R4 destination | Transformation and check |
| --- | --- | --- |
| OBR-4 = `4548-4^Hemoglobin A1c/Hemoglobin.total in Blood^LN` | `DiagnosticReport.code.coding[0].system`, `.code`, `.display` | Map the ordered service to LOINC using the same coding transformation as OBX-3. The two source codes coincide because this report contains one test. |
| OBR-3 = `L-ACC-0001^ASTERLAB` | `DiagnosticReport.identifier[0].system`, `.value` | Translate the lab namespace to `https://example.org/aster-lab/accessions` and preserve `L-ACC-0001`. |
| OBR-24 = `CH` | `DiagnosticReport.category[0].coding[0].system`, `.code` | Keep the chemistry service code `CH` under `http://terminology.hl7.org/CodeSystem/v2-0074`. |
| OBR-25 = `F` | `DiagnosticReport.status` | Translate the report's final flag to `final`. Both OBR-25 and OBX-11 must be final for this case. |
| PID-3 = `SYN-01042^^^CEDARCLINIC^MR` | `Observation.subject.reference` and `DiagnosticReport.subject.reference` | Use the same previously resolved reference, `Patient/patient-001` in this example. Zero or multiple matching charts lead to identity review before filing. |
| The OBX measurement belongs to this OBR report | `DiagnosticReport.result[0].reference` | Reference the receiver's Observation ID, for example `Observation/obs-a1c-001`. This link must resolve to the measurement whose subject is the report's patient. |

## Three times in the same message

| Source and meaning | Destination | Value for this message |
| --- | --- | --- |
| OBX-14 = `20261209081500-0500`, observation time | `Observation.effectiveDateTime` (dateTime) | `2026-12-09T08:15:00-05:00` |
| OBR-7 = `20261209081500-0500`, specimen collection | `DiagnosticReport.effectiveDateTime` (dateTime) | `2026-12-09T08:15:00-05:00`. Collection is the clinically relevant time for this single-specimen report. |
| OBR-22 = `20261209093000-0500`, status changed to final | `DiagnosticReport.issued` (instant) | `2026-12-09T09:30:00-05:00`. In this fictional interface, finalization is when the lab releases this report version. |
| MSH-7 = `20261209093500-0500`, message created | Delivery metadata | `2026-12-09T09:35:00-05:00`. This timestamp belongs to the message envelope. |

For a uniquely matched patient, required clinical inputs that fail validation go to the clinic interface team with the field and reason. A hold creates no chart result. After a successful first delivery, an exact resend retains the original report and linked measurement. These decisions follow the [acceptance criteria](../../README.md#first-user-story-and-acceptance-criteria).

The source field definitions come from [HL7 v2.5.1 observation reporting](https://www.hl7.eu/HL7v2x/v251/std251/ch07.html). Destination paths and code systems follow [R4 Observation](https://hl7.org/fhir/R4/observation-definitions.html), [R4 DiagnosticReport](https://hl7.org/fhir/R4/diagnosticreport-definitions.html), [observation categories](https://hl7.org/fhir/R4/codesystem-observation-category.html), [diagnostic service codes](https://hl7.org/fhir/R4/v2/0074/index.html), [LOINC 4548-4](https://loinc.org/4548-4/), and [UCUM](https://ucum.org/ucum).
