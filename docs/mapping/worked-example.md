# Trace the first HbA1c delivery to the test chart

**Expected first delivery:** Cedar Clinic's existing chart `Patient/patient-001` gains one final HbA1c measurement of **6.8%** and a report that links to it. Open the [original HL7 message](../../examples/hl7v2/final-hba1c.hl7) and the [expected FHIR R4 collection](../../examples/fhir-r4/expected-final-hba1c.json) to follow the same result from left to right.

## Follow the values

| Checkpoint | Evidence in the lab message | Expected evidence in FHIR or the delivery record |
| --- | --- | --- |
| Select the chart | PID-3 contains `SYN-01042`, issuer `CEDARCLINIC`, type `MR`. | One existing Patient has identifier system `https://example.org/cedar-clinic/mrn` and value `SYN-01042`. Its logical ID is `patient-001`. Both result resources reference that Patient. |
| Read the measurement | OBX-3 gives LOINC `4548-4`. OBX-2 is numeric, OBX-5 is `6.8`, OBX-6 gives UCUM `%`, and OBX-11 is `F`. | `Observation/obs-a1c-001` has status `final`, LOINC code `4548-4`, and a quantity with JSON number `6.8` and UCUM code `%`. |
| Identify the report | OBR-3 gives accession `L-ACC-0001` from `ASTERLAB`; OBR-4 names the single HbA1c test and OBR-25 is `F`. | `DiagnosticReport/report-a1c-001` has the lab-scoped accession, HbA1c code and `final` status. Its single `result` reference resolves to `Observation/obs-a1c-001`. |
| Place it in time | OBR-7 and OBX-14 give 08:15 on December 9, 2026. OBR-22 gives 09:30. All carry the −05:00 offset. | Both resources have effective time `2026-12-09T08:15:00-05:00`. Under the lab agreement the report was released at `2026-12-09T09:30:00-05:00`. |
| Recognize the delivery | MSH-3, MSH-4 and MSH-10 give `ASTER-LIS`, `ASTERLAB` and `MSG-A1C-0001`. MSH-7 is 09:35. | The delivery record uses the sender and message ID to locate a prior filing, then compares the payload bytes. Message creation time stays with the envelope. |

The collection includes the existing Patient as lookup context. Its other two entries show the expected outputs. To check the links, follow the report's `result` to the Observation, then follow each resource's `subject` to the Patient. Both paths must reach the same chart. The example uses a fictional FHIR service base and fixed local resource IDs to make the references inspectable. [FHIR R4 Bundle](https://hl7.org/fhir/R4/bundle.html)

## Review the six acceptance scenarios

Start each row with an independent test state, except the resend, which starts immediately after the successful first delivery. Counts below are changes caused by the incoming message. The measurement and its containing report represent one clinical result.

| Scenario | Arrange the test | Expected chart change and review outcome |
| --- | --- | --- |
| LAB-01 · First delivery | Use the source file, one matching chart and no prior successful filing. | On that chart, add one Observation and one linked DiagnosticReport. Add nothing to other charts. |
| LAB-02 · No match | Keep the source file. The only chart with `SYN-01042` has an identifier system belonging to another issuer. | Add zero results anywhere. Hold for the patient identity specialist with reason **zero matches**. |
| LAB-02 · Multiple matches | Give two distinct test charts the same clinic identifier system and value. | Add zero results anywhere. Hold for the patient identity specialist with reason **multiple matches**. |
| LAB-03 · Exact resend | After LAB-01, deliver the original file again, byte for byte. | Add zero resources. The matched chart still has its one original Observation and linked report, with the same IDs and values. |
| LAB-04 · Missing unit | Use one matched chart and clear OBX-6 while keeping the numeric value. | Add zero results anywhere. Hold for the interface team with reason **missing unit**. |
| LAB-04 · Invalid value | Use one matched chart and replace OBX-5 with `unknown`, keeping OBX-2 as `NM` and the original unit. | Add zero results anywhere. Hold for the interface team with reason **nonnumeric value**. |

## Review evidence

The design check parsed the example JSON and compared it with fields read directly from the source message. Checks covered both identifier systems, both LOINC codings and statuses, the decimal value and UCUM unit, category codes, offset-aware timestamps, and all three relative references. Each reference resolved to exactly one entry in the collection.

All six scenarios passed in the local exchange. For LAB-01, compare `before.charts` and `after.charts`. Only `patient-001` gained records, and both match the expected FHIR resources. For LAB-03, the same records appear before and after the resend. For each LAB-02 and LAB-04 case, `after.holds` gives the reason and review team, and every chart matches its starting state. [First delivery](../../evidence/exchange/first-delivery.json) · [Resend and four holds](../../evidence/exchange/resend-and-holds.json)

[Identifier mapping](identifiers.md) · [Clinical field mapping](clinical-result.md) · [Day 1 acceptance criteria](../../README.md#first-user-story-and-acceptance-criteria)
