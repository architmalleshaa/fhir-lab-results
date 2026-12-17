# Workflow review

The current model shows the staff member checking the patient before entering the report. It has two endings. A result is available after entry on one identified chart, or the report is set aside before any chart entry. [Current workflow preview](current-workflow.png)

The proposed model shows the system matching a patient, checking the result fields, and checking for an exact resend before saving. The table traces the six acceptance scenarios to their paths in the model. [Proposed workflow preview](proposed-workflow.png) · [Day 1 acceptance criteria](../../README.md#first-user-story-and-acceptance-criteria)

| Scenario | Decisions and actions in the proposed workflow | Expected outcome for implementation testing |
| --- | --- | --- |
| **LAB-01 · First delivery** | One patient match → valid fields → first delivery → create FHIR records → save once to matched chart | The matched chart gains one final HbA1c result of 6.8%. Every other chart retains its prior result count. |
| **LAB-02 · No match** | Zero matches → record zero-match reason → queue for patient identity specialist | The identity specialist receives the hold. No chart gains a result. |
| **LAB-02 · Multiple matches** | Multiple matches → record multiple-match reason → queue for patient identity specialist | The identity specialist receives a hold with the multiple-match reason. No chart gains a result. |
| **LAB-03 · Exact resend** | One patient match → valid fields → exact prior successful delivery → keep original result | The matched chart retains the single original entry and its original values. No other chart gains a result. |
| **LAB-04 · Missing unit** | One patient match → missing or invalid field → record missing unit → queue for interface team | The interface team receives the hold with the missing-unit reason. No chart gains a result. |
| **LAB-04 · Invalid value** | One patient match → missing or invalid field → record nonnumeric value → queue for interface team | The interface team receives the hold with the nonnumeric-value reason. No chart gains a result. |

The two LAB-04 scenarios share a workflow path and record different reasons. The two LAB-02 paths record different reasons and reach the same review queue. The first-delivery path is the only one that saves to the chart.

## Verification

- Validated both editable models against the OMG BPMN 2.0.2 XML schema and confirmed that both previews render. [Official BPMN schema files](https://www.omg.org/spec/BPMN/machine-readable)
- Checked that both lab messages cross from the lab pool to the clinic pool and that every drawn flow connects to a defined model element.
- Traced both current paths and all five proposed paths to their expected endings. Each proposed path reaches the intended chart outcome or review queue.
- The exchange tests compared chart and hold records before and after all six deliveries. Only the valid first delivery added a result. Each hold recorded the reason and the team responsible for review. [First delivery](../../evidence/exchange/first-delivery.json) · [Resend and four holds](../../evidence/exchange/resend-and-holds.json)
