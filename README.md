# External Lab Results to FHIR

## Business problem

In this fictional U.S. clinic, staff receive reports from an external lab, look up the patient, and enter the result into the clinic's electronic health record. The clinic wants to reduce re-entry and make the result available on the correct chart.

## Project scope

The exchange begins when one outside lab sends one final HbA1c result to the clinic in an HL7 v2 message. All patient records, identifiers, messages, and results are fictional. The exchange runs in a test environment.

- **Successful delivery.** When the patient identifier and its issuer match exactly one existing clinic patient and the result data are valid, the receiving system maps the result to FHIR. The measurement appears on that patient's test chart with the same test, value, unit, and final status as the lab message.
- **Held result.** If the clinic finds zero or multiple patient matches, or required data are missing or invalid, the system records the reason and holds the result for review. It does not post the result to any chart.
- **Exact resend.** If the lab sends the identical message again after successful delivery, the chart still shows one result.

The demo ends when the result is available on the chart or the system has recorded a hold for staff review. Ordering the test, creating a new patient chart, and clinical follow-up are outside the scope of this exchange.

## Current workflow

The current workflow and staff responsibilities are assumptions to review with the roles below.

1. The outside lab finalizes the HbA1c result and sends the report to the clinic.
2. A clinic staff member compares the patient details on the report with the clinic's registration records. If they cannot identify one existing chart, they set the report aside for review before entering anything.
3. Once the chart is identified, the staff member opens it, enters the test name, value, unit, and final status from the report, and saves the entry.
4. The clinician can now see the result on that patient's chart.

## Proposed workflow

1. The outside lab sends the final HbA1c result to the clinic in an HL7 v2 message.
2. The clinic's receiving system looks up the patient using the identifier in the message and the organization that issued it. If it finds zero or multiple matching charts, it records which happened and holds the message for staff review. Nothing is filed on a chart.
3. With one matching chart, the system checks the result data. If a required value is missing or invalid, such as a missing unit, the system records the specific issue and holds the result for review. Nothing is filed on the matched chart.
4. For a valid result, the system checks whether it already delivered this exact message. If it did, processing ends with the original result still on the chart.
5. On first delivery, the system converts the measurement to a FHIR Observation and links it from a DiagnosticReport. The clinician can see the final HbA1c result on the matched patient's test chart.

FHIR is a standard for exchanging healthcare information. In this workflow, a FHIR Observation represents the individual measurement and a DiagnosticReport links to it. See [HL7's explanation of laboratory observations and reports](https://hl7.org/fhir/R4/observation.html) and the [HL7 v2-to-FHIR mapping guide](https://hl7.org/fhir/uv/v2mappings/implementation_considerations.html).

## First user story and acceptance criteria

As a clinic staff member, I want a finalized external lab result to appear on the correct patient's chart so I can review it without re-entering it.

| ID | Given | Expected outcome |
| --- | --- | --- |
| LAB-01 | A valid final result with exactly one patient match | The test chart shows one result with the same test, value, unit, and final status as the source message. |
| LAB-02 | A result with zero or multiple patient matches | The system records the reason for the hold and adds the result to no patient chart. |
| LAB-03 | The lab resends the exact message after successful delivery | The test chart continues to show a single result. |
| LAB-04 | A result has one patient match but the required unit is missing | The system records the validation issue and keeps the incomplete result off the chart. |

## Questions for discovery

- **Clinic operations.** Who owns the held results and decides when they can be released?
- **Lab interface team.** Who issues the patient ID, and what value identifies that issuer in the message?
- **Receiving system team.** How can we verify that a stored result is available under the same patient record used for the match?
