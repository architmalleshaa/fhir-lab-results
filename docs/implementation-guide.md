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

A reader sees **6.8%** because the chart can display `value` alongside `unit`. A receiving system checks `system` and `code` to identify the unit consistently. Base FHIR R4 allows the quantity code to be omitted. The clinic's profile makes it mandatory and fixes its value to `%`. [FHIR R4 Quantity](https://hl7.org/fhir/R4/datatypes.html#Quantity)

The profile also requires the lab's measured number in `Observation.valueQuantity.value`. In FHIR R4, a primitive element can carry an extension explaining why its value is missing. Requiring the element alone would allow that case. The clinic's `hba1c-1` rule applies `hasValue()` to the decimal itself. A final result must contain a number, which can be 6.8, 7.2, or another value reported by the lab. [FHIR R4 primitive values](https://hl7.org/fhir/R4/json.html#primitive) · [FHIR R4 FHIRPath functions](https://hl7.org/fhir/R4/fhirpath.html)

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

On Day 8, save the validator output for each complete Observation. The original should have zero errors. The copy should have one error identifying the missing required `Observation.valueQuantity.code` under the clinic profile. Both inputs contain the same numeric value, so both should satisfy `hba1c-1`.
