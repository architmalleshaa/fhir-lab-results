# Roles and handoffs

One outside lab sends one finalized HbA1c result to a fictional clinic. The workflow starts when the lab finalizes the result. It ends when the clinic can see the result on the matched test chart, the result is held for review, or the system recognizes an exact resend. All test data are fictional.

| Actor | Current workflow | Proposed workflow |
| --- | --- | --- |
| External lab | Finalizes the result and sends a report to the clinic. | Finalizes the result and sends it in an HL7 v2 message. Confirms source details if the clinic requests them. |
| Clinic staff | Checks registration records, sets aside a report if a single chart cannot be identified, and manually enters verified results. | Uses the result on the matched chart after the system files it. |
| Clinic receiving system | Holds the registration records and chart used by clinic staff. | Matches the patient ID and issuer, checks result data, detects exact resends, and saves valid first deliveries as FHIR records. Records the reason and routes each hold. |
| Patient identity specialist | | Receives holds when the system finds zero or multiple charts. Reviews the ID and issuer against clinic registration records and contacts the lab if source details need checking. |
| Clinic interface team | | Receives holds for missing or invalid result data. Reviews how the lab message was received and read. |
| Clinician | Can see results after clinic staff enter them. | Can see the delivered result on the matched test chart. |

## Handoff rules

- **Lab to clinic.** The current handoff is a report received by staff. The proposed handoff is an HL7 v2 message received by the clinic system.
- **Receiving system to review queue.** Zero or multiple matching charts go to the patient identity specialist with the specific match count reason. Missing or invalid result data go to the interface team after exactly one patient matches.
- **Receiving system to chart.** A valid first delivery goes to the one matched test chart. An exact resend after successful delivery leaves the original result in place. Holds stay off the chart.

The workflow records who receives each hold. Any decision to release a held result belongs to a future workflow. Role assignments describe this case study and are assumptions for discovery.

[Project scope and acceptance criteria](../../README.md)
