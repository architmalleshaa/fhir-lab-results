# Match the chart and recognize a resend

Cedar Clinic issued the medical record number in this fictional exchange. Aster Lab returns the number and its issuer in PID-3. The clinic also receives an order number, an accession number and a message control ID. Each answers a different question. [Annotated source](source-message.md) · [Original message](../../examples/hl7v2/final-hba1c.hl7)

| Question | HL7 v2.5.1 field and incoming value | Receiving rule |
| --- | --- | --- |
| Which existing patient? | PID-3.1 = `SYN-01042`; PID-3.4.1 = `CEDARCLINIC`; PID-3.5 = `MR` | Treat this as a medical record number. Translate the issuing authority to the agreed FHIR identifier system and look for the exact system and value together on one `Patient.identifier`. |
| Which clinic order? | OBR-2 = `C-ORD-0001^CEDARCLINIC` | The placer order number identifies Cedar Clinic's order. Retain it as source context. The demo does not create or look up an order. |
| Which lab report? | OBR-3 = `L-ACC-0001^ASTERLAB` | In this one-order, one-report example, Aster Lab's filler order number is its accession. Map it to `DiagnosticReport.identifier` with system `https://example.org/aster-lab/accessions` and value `L-ACC-0001`. |
| Which incoming message? | MSH-3 = `ASTER-LIS`; MSH-4 = `ASTERLAB`; MSH-10 = `MSG-A1C-0001` | Use the sending application, sending facility and control ID together to find the delivery record. Compare the received message bytes before classifying a resend as exact. |

## Patient lookup

For this interface, `CEDARCLINIC` maps to `https://example.org/cedar-clinic/mrn`. A matching test chart might have `Patient.id` equal to `patient-001` and an identifier with that system and value `SYN-01042`. The receiver obtains `patient-001` from its existing FHIR record. Both the report and the measurement will refer to `Patient/patient-001`.

| Matching existing charts | Decision |
| --- | --- |
| Zero | Record a no-match hold for the patient identity specialist. This includes the case where the number exists only under another issuer. No chart receives a result. |
| One | Carry that chart's FHIR reference into result validation. |
| More than one | Record an ambiguous-match hold for the patient identity specialist. No chart receives a result. |

A missing number or an unrecognized or missing issuer prevents a reliable lookup. Record the specific missing or unrecognized detail for identity review. Name and birth date can support that review. They do not select a chart automatically.

## Exact resend after successful filing

For a valid, uniquely matched result, look up the three-part message key above. On first delivery, record success only when the linked report and measurement have been saved. A subsequent message with the same key and identical payload bytes, including the segment terminators, leaves that successful filing in place. Both resource references and the chart result count stay the same.

A prior hold or failed save does not establish a successful delivery. If a sender reuses a control ID with changed content, the comparison fails the exact-resend check. Flag the conflict for interface review before writing to a chart. Processing corrected reports is outside this demo.

The URI assignments and resend policy are agreements for this fictional interface. Field definitions are in [HL7 v2.5.1 control](https://www.hl7.eu/HL7v2x/v251/std251/ch02.html), [patient administration](https://www.hl7.eu/HL7v2x/v251/std251/ch03.html), and [observation reporting](https://www.hl7.eu/HL7v2x/v251/std251/ch07.html). For the FHIR distinction between a business identifier and a record's logical ID, see [R4 Identifier](https://hl7.org/fhir/R4/datatypes.html#Identifier) and [R4 resource identity](https://hl7.org/fhir/R4/resource.html#id).
