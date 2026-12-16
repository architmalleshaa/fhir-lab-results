# Cedar Clinic implementation guide

## Recording HbA1c as a UCUM percentage

Cedar Clinic requires every final HbA1c Observation in this exchange to carry the UCUM percent code. In FHIR R4 JSON, `Observation.valueQuantity.system` must be `http://unitsofmeasure.org` and `Observation.valueQuantity.code` must be `%`. Together, the system and code let the receiving software recognize a percentage without interpreting a display label. The numeric value comes from the lab and can vary.

In the [Day 3 lab message](../examples/hl7v2/final-hba1c.hl7), OBX-5 supplies the number `6.8` and OBX-6 supplies `%^percent^UCUM`. The [mapped Observation](../examples/fhir-r4/expected-final-hba1c.json) represents the quantity as follows.

```json
{
  "valueQuantity": {
    "value": 6.8,
    "unit": "%",
    "system": "http://unitsofmeasure.org",
    "code": "%"
  }
}
```

The profile also requires the lab's measured number in `Observation.valueQuantity.value`. In FHIR R4, a primitive element can carry an extension explaining why its value is missing. Requiring the element alone would allow that case. The clinic's `hba1c-1` rule applies `hasValue()` to the decimal itself. A final result must contain a number, which can be 6.8, 7.2, or another value reported by the lab. [FHIR R4 primitive values](https://hl7.org/fhir/R4/json.html#primitive) · [FHIR R4 FHIRPath functions](https://hl7.org/fhir/R4/fhirpath.html)

### Why use an existing field for the percent unit?

The chart can display **6.8%** using `valueQuantity.value` and `valueQuantity.unit`. The clinic also needs software to recognize the unit. FHIR R4 defines `Quantity.code` for exactly that purpose and `Quantity.system` for the coding system that gives the code its meaning. The lab's `%^percent^UCUM` therefore fits the existing fields. Base FHIR R4 makes the unit code optional. The clinic profile requires it on every final HbA1c and fixes it to `%`, with UCUM as the required system. A custom extension would give implementers a second place to look for the same fact. [FHIR R4 Quantity field definitions](https://hl7.org/fhir/R4/datatypes-definitions.html#Quantity.code) · [Clinic Observation profile](../conformance/StructureDefinition-final-hba1c.json)

For a new requirement, first compare its meaning with the definition of the standard field. If the field fits, use the profile to specify what the clinic requires. If the requirement adds information the standard fields cannot express, look for a published extension with the same meaning, an allowed location on the resource, and a compatible value type. Define a new extension only if that search leaves a gap. [FHIR R4 guidance on defining extensions](https://hl7.org/fhir/R4/defining-extensions.html)

### Expected Day 8 validator outcomes

Validate each complete Observation against Cedar Clinic's Final HbA1c Observation profile, version `0.1.0` (canonical URL `https://example.org/cedar-clinic/fhir/StructureDefinition/final-hba1c`). The excerpts show the quantity being compared.

- **Expected pass.** Validate the complete Day 3 Observation with its quantity as shown above.
- **Expected fail.** Use the same Observation with the quantity below. The only edit is the removal of `valueQuantity.code`. The expected diagnostic is a missing required code at that path. The display still reads **6.8%**.

```json
{
  "valueQuantity": {
    "value": 6.8,
    "unit": "%",
    "system": "http://unitsofmeasure.org"
  }
}
```

### Day 8 validator results

On December 16, 2026, HL7 validator 7.0.10 applied the clinic's `final-hba1c|0.1.0` profile to both complete FHIR R4 Observations. Both inputs contained the same patient reference, numeric value, display unit, and UCUM system. Removing the percent code was the only change.

| Input | Result | Errors | Warnings | Evidence |
| --- | --- | ---: | ---: | --- |
| [Original 6.8% Observation](../evidence/profile-validation/valid.json) | Passed (exit 0) | 0 | 3 | [OperationOutcome](../evidence/profile-validation/valid.OperationOutcome.json) · [Console log](../evidence/profile-validation/valid.log) |
| [Copy with the unit code removed](../evidence/profile-validation/missing-code.json) | Failed (exit 1) | 1 | 2 | [OperationOutcome](../evidence/profile-validation/missing-code.OperationOutcome.json) · [Console log](../evidence/profile-validation/missing-code.log) |

The copy still displays **6.8%**. Its only error names the clinic profile and reports `Observation.value[x].code: minimum required = 1, but only found 0`. This confirms that a display unit alone cannot satisfy the clinic's coded-unit requirement.

Both reports recommend adding a narrative and a performer. The original has one additional warning because the run used `-tx n/a` and the validator could not independently verify the UCUM code with a terminology service. The logs record package-registry lookup failures followed by successful loading of cached packages and the clinic profile.

The linked OperationOutcome files are the validator's raw reports. In the published console logs, placeholders replace the local paths to Java, the project directory, and the two caches.

#### Prepare the two inputs

Start in the repository root in one Bash session with `jq` available. For the Day 8 run, use Java 17 on your path and download `validator_cli.jar` from the pinned release. The validator needs network access on its first run to cache FHIR packages. [HL7 validator release 7.0.10](https://github.com/hapifhir/org.hl7.fhir.core/releases/tag/7.0.10)

```bash
# Keep each run's inputs and evidence together in a fresh directory.
run_dir=$(mktemp -d "./hba1c-run.XXXXXX")
bundle=examples/fhir-r4/expected-final-hba1c.json
profile=conformance/StructureDefinition-final-hba1c.json

# Extract the complete Observation, including its patient reference.
jq -e '.entry[].resource | select(.resourceType == "Observation" and .id == "obs-a1c-001")' \
  "$bundle" > "$run_dir/valid.json"

# Derive the second input from the first by dropping just the coded unit.
jq 'del(.valueQuantity.code)' "$run_dir/valid.json" > "$run_dir/missing-code.json"

# Expect true. Compare both complete resources after accounting for that one deletion.
jq -se 'length == 2 and .[0].valueQuantity.code == "%" and
  ((.[0] | del(.valueQuantity.code)) == .[1])' \
  "$run_dir/valid.json" "$run_dir/missing-code.json"
```

#### Run the comparison on Day 8

Set `validator_jar` to the downloaded file. The `-ig` option loads the local rules. The `-profile` option explicitly applies Cedar Clinic's version `0.1.0` to each input. The `-tx n/a` option disables requests to an external terminology server for this structural test.

```bash
validator_jar="$HOME/Downloads/validator_cli.jar"
profile_target='https://example.org/cedar-clinic/fhir/StructureDefinition/final-hba1c|0.1.0'

# Save a separate OperationOutcome, console log and exit code for each input.
for case_name in valid missing-code; do
  exit_code=0
  java -jar "$validator_jar" "$run_dir/$case_name.json" \
    -version 4.0.1 -ig "$profile" -profile "$profile_target" -tx n/a \
    -output "$run_dir/$case_name.OperationOutcome.json" \
    > "$run_dir/$case_name.log" 2>&1 || exit_code=$?
  printf '%s\n' "$exit_code" > "$run_dir/$case_name.exit-code"
done
```

Keep both raw `*.OperationOutcome.json` files and both logs alongside the inputs. Check the exit codes and the issues in each report. The passing case should exit successfully with zero error or fatal issues. In the missing-code report, read the error detail for the required code. The validator can spell the path `Observation.value[x].code` and locate the issue on the parent quantity because the child is absent. A missing report, an unavailable profile, or an unrelated error leaves the comparison unproven.

## Finding the same HbA1c in a C-CDA Results Section

If Cedar Clinic shared a Continuity of Care Document, a clinician could open its **Results** section and read **HbA1c 6.8% (final)**. That line belongs in the section narrative (`section/text`). LOINC `30954-2` identifies the Results Section as a whole. [C-CDA Results Section](https://hl7.org/cda/us/ccda/4.0.0/StructureDefinition-ResultsSection.html)

To find the measurement in the structured data, follow `section/entry/organizer/component/observation`. The **Result Organizer** groups the results. The **Result Observation** identifies this particular test with LOINC `4548-4`. Its value element would read `<value xsi:type="PQ" value="6.8" unit="%"/>`. The `PQ` (physical quantity) type carries the number and its unit together. [Result Organizer](https://hl7.org/cda/us/ccda/4.0.0/StructureDefinition-ResultOrganizer.html) · [Result Observation](https://hl7.org/cda/us/ccda/4.0.0/StructureDefinition-ResultObservation.html)

For example, give the narrative row the ID `hba1c-result`. The observation's `text/reference` can point to `#hba1c-result`. Following that link lets a reviewer check that the coded test, number, and unit agree with the line the clinician reads. [HL7 guidance on narrative linking](https://www.hl7.org/cda/us/ccda/4.0.0/supportingguidance.html)

## Reading the same result from an EHR-launched SMART app

Suppose a Cedar Clinic clinician opens a results viewer from the test patient's chart. In this SMART App Launch 2.2 example, the viewer needs to know which patient the clinician selected and whether it has permission to search and read that patient's Observations.

1. **Open the viewer.** The EHR supplies `iss`, its FHIR base URL, and `launch`, an opaque identifier for this launch. The viewer appends `/.well-known/smart-configuration` to the base URL to discover the authorization and token endpoints. [SMART EHR launch and discovery](https://hl7.org/fhir/smart-app-launch/STU2.2/app-launch.html)
2. **Request access.** The viewer sends back the launch identifier and requests two scopes. The `launch` scope asks for chart context. The `patient/Observation.rs` scope asks to read and search this patient's Observations. The viewer includes a random `state` value and a PKCE challenge derived from a verifier using SHA-256. The authorization server decides what to grant under the clinician's permissions and clinic policy. [SMART scopes and launch context](https://hl7.org/fhir/smart-app-launch/STU2.2/scopes-and-launch-context.html)
3. **Identify the chart and the granted permissions.** The viewer checks that the returned `state` matches what it sent. It then sends the original verifier with the authorization code to obtain an access token. In this example the token response includes `patient` set to `patient-001` and a granted `scope` that includes `patient/Observation.rs`. If the patient context or the needed permission is missing, the viewer leaves the result undisplayed. [SMART authorization code and token exchange](https://hl7.org/fhir/smart-app-launch/STU2.2/app-launch.html)

The viewer would send an HTTPS GET to the EHR's FHIR base URL with the following relative search URL. It supplies the access token in the Authorization header as a bearer credential. The patient ID comes from the token response. The code filter selects HbA1c by its LOINC system and code, and the status filter selects final results.

```text
Observation?patient=patient-001&code=http%3A%2F%2Floinc.org%7C4548-4&status=final
```

The FHIR server enforces the granted access and would return a Bundle of type `searchset` for a successful search. The project example is a `collection` Bundle that illustrates the expected match. Its `Observation/obs-a1c-001` has subject `Patient/patient-001` and value **6.8%**. [Project FHIR example](../examples/fhir-r4/expected-final-hba1c.json) · [FHIR R4 Observation search parameters](https://hl7.org/fhir/R4/observation.html#search) · [FHIR R4 Bundle types](https://hl7.org/fhir/R4/codesystem-bundle-type.html)
