This directory holds ClinVarSCV, the `clinvarscv` Cloud Function that the web service calls through `SCV_SERVICE_URL` to look up an SCV accession by VCI local key.

How it fits with the clinvar-ingest pipeline, which writes the `clingen-dev.clinvar_submitter.scv_lookup` table it reads, and how it is deployed and configured, are described in [SCV lookup service (ClinVarSCV)](../../README.md#scv-lookup-service-clinvarscv) in the top-level README.

Pushing changes here to `master` no longer deploys the function: the Cloud Build triggers that did so are disabled or removed.
