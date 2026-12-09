# Read the incoming HbA1c message

Aster Lab sends Cedar Clinic one final HbA1c measurement for an existing test patient. Both organizations, the patient, and all identifiers and dates in the example are fictional. The clinic sees a result of **6.8%** in the lab's message. [Download the source message](../../examples/hl7v2/final-hba1c.hl7)

The lab uses HL7 v2.5.1 message type `ORU^R01^ORU_R01` to send the result. In this encoding, a pipe separates fields, a caret separates components within a field, and a carriage return ends each segment. Adjacent pipes preserve an empty field's position.

| Segment | What it says |
| --- | --- |
| MSH — message header | The lab application `ASTER-LIS` at `ASTERLAB` sends to `CEDAR-EHR` at `CEDARCLINIC`. Its message control ID is `MSG-A1C-0001` (MSH-10). MSH-11 is `T` for training. |
| PID — patient identification | PID-3 is `SYN-01042^^^CEDARCLINIC^MR`. The clinic issued medical record number `SYN-01042` and the lab returns it with its issuer. PID-5 and PID-7 carry the fictional name Casey Example and birth date March 14, 1976. |
| OBR — report details | OBR-2 carries the clinic's order number and OBR-3 the lab's accession number. OBR-4 names the ordered HbA1c test. The specimen was collected at 8:15 a.m. (OBR-7) and the report reached final status at 9:30 a.m. (OBR-22 and OBR-25). |
| OBX — individual measurement | OBX-2 is `NM` (numeric). OBX-3 identifies HbA1c in blood with LOINC `4548-4`. OBX-5 gives `6.8`, OBX-6 gives `%^percent^UCUM`, and OBX-11 is `F` (final). OBX-14 records the observation time. |

All three event times use December 9, 2026 and the UTC offset −05:00. The 8:15 a.m. observation belongs to the collected specimen. The lab finalized the report at 9:30 a.m. and generated the message at 9:35 a.m. (MSH-7).

For testing, use the downloaded file as the input. It contains four ASCII segments, each terminated by a single carriage return. The example passed strict message-structure validation with HL7apy 1.3.5 for base v2.5.1 and a byte-for-byte parse/serialize round trip after restoring the final segment terminator.

[HL7 v2.5.1 observation reporting](https://www.hl7.eu/HL7v2x/v251/std251/ch07.html) · [Patient identification fields](https://www.hl7.eu/HL7v2x/v251/std251/ch03.html) · [LOINC 4548-4](https://loinc.org/4548-4/)
