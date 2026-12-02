# clinvar-submitter

Clojure (java) application for parsing the ClinGen Variant Pathogenicity Interpretation msessages in JSON-LD form and transforming it into a ClinVar Variant submission record. The primary benefits are to improve consistency and reduce time to draft a ClinVar Submission *Variant* sheet. It has features for error checking and warnings, as well as, consistent evidence summary description generation containing the ACMG ISV criterion rules. 

This project consists of

* project.clj - Clojure project and build options.
* [Source code](src) 
  * ld.clj - A linked-data utility for providing XPath-like queries agains json-ld input files
  * form.clj - A set of ClinVar submssion specific form parsing functions 
  * core.clj - A set of input/output procedures for orchestrating the transformation
  * report.clj - The functions for writing out the output and run report.
  * variant.clj - Functions that operate on the the submitted variants
  * web_service.clj -Functions to provide REST API web service.
* [Unit Tests](test/clinvar-submitter) 
* [Data files](data)
  * Example json files - input interpretation data files 
  * Clinvar Submission Template - A copy of the ClinVar Submission Template spreadsheet on which this version of the application is aligned. Also available at the ClinVar website.
  * Postman - This file contains importable files for the Postman (free program for testing REST APIs - https://www.getpostman.com/) program that will allow testing of the Web Service.
* [Developer Documentation](doc)
* combineall.sh - an optional script to combine multiple interpretation json files into a single json file. 
* gcp - Google Cloud Function and BigQuery artifacts

## Setup Environment
This project is managed using [Leiningen](https://leiningen.org/), a tool and style that focuses on project automation and declarative configuration.  See the [tutorial](https://github.com/technomancy/leiningen/blob/stable/doc/TUTORIAL.md) for more information.

This project can be downloaded and run using the `lein run` command-line tool or it can used to build a stand-alone executable file for distribution. In order to perform either of these steps, you must first install the tool following the instructions in the Install section found at [Leiningen](https://leiningen.org/). 

This project runs as a webserver.

#### Environment Variables
CLINVAR_SUBMITTER_PORT - The port to run the service on. Defaults to 3000.
SCV_SERVICE_URL - The URL for the SCV cloud function. Must be provided. 
SCV_SERVICE_AUDIENCE - The audience of the ID token sent to the SCV cloud function. Defaults to SCV_SERVICE_URL.


#### Error Handling
To handle general exceptions, standard clojure exception handling methods are used using try catch block.
But in some cases since we don’t want to jump out of our function with an exception, for example when an element of a json file does not exists,this app is returning either an error message, or a value. If there is an error, value is nil and error is a string error message. If no error occurred, the error message is nil.

#### Generating an Executable Jar.
To build an executable jar, run

```
$ lein uberjar
Compiling clinvar-submitter.core
Compiling clinvar-submitter.form
Compiling clinvar-submitter.ld
Created .../clinvar-submitter/target/uberjar/clinvar-submitter-1.0.0.jar
Created .../clinvar-submitter/target/uberjar/clinvar-submitter-1.0.0-standalone.jar
```

### Combining Multiple Input Files into a Single Conversion
The bash script file called combineall.sh is helpful if multiple json files containing single
interpretation records need to be combined into a single input file prior to running a 
conversion. Doing this will output all records at once to a single CSV output file if helpful.

WARNING: this bash script is a draft and as such ...
1. presumes all files to be combined live in the same directory and match the pattern dmwg*.json...
2. overwrite the hardcoded output filename to be allinput.json

To run...
```
$ ./combineall.sh
````
This will take all files in the same directory that match the pattern dmwg*.json and
write them to an output file called allinput.json.

## SCV lookup service (ClinVarSCV)

When the web service needs an interpretation's SCV accession, it POSTs `{"local_key": "<VCI interpretation UUID>"}` to `SCV_SERVICE_URL` (`find-scv` in `src/clinvar_submitter/ols.clj`). That URL is ClinVarSCV, the Cloud Function in [`gcp/function-source/`](gcp/function-source), deployed as `clinvarscv` (gen2, `us-central1`) in the `clingen-dx` production project. It looks the key up in `clingen-dev.clinvar_submitter.scv_lookup` and returns the SCV accession when exactly one row's `prefix_key` matches, or a 400 otherwise.

This repo does not maintain that table. Step 06 of the clinvar-ingest pipeline's dataset preparation rebuilds it from each ClinVar release; see [Step 06: the SCV lookup table](https://github.com/clingen-data-model/clinvar-ingest#step-06-the-scv-lookup-table) in clinvar-ingest.

```mermaid
flowchart TB
    subgraph DEV["clingen-dev"]
        SCHED["Cloud Scheduler<br/>every 15 minutes"] --> JOB["Cloud Run job<br/>stored-procedures"]
        PH[("processing_history")] -- "releases ready" --> JOB
        JOB -- "CALL dataset_preparation(dataset)" --> S0105
        subgraph PREP["dataset_preparation, from clinvar-ingest-bq-tools"]
            S0105["steps 01 to 05"] --> S06["step 06<br/>refresh_scv_lookup"]
        end
        S06 == "CREATE OR REPLACE TABLE<br/>from the release's clinical_assertion<br/>and submitter tables" ==> TBL[("clinvar_submitter.scv_lookup")]
    end

    subgraph DX["clingen-dx: production"]
        FN["ClinVarSCV<br/>function clinvarscv"]
        WEB["clinvar-submitter<br/>web service"]
    end

    WEB -- "POST local_key" --> FN
    TBL -- "SELECT id<br/>WHERE prefix_key = local_key" --> FN
    FN -. "SCV accession, or 400" .-> WEB

    classDef focus stroke-width:3px
    class S06,TBL,FN focus
```

### Deploying and configuring ClinVarSCV

The function's code and build are here: `gcp/function-source/main.py`, and `gcp/function-source/cloudbuild.yaml`, which runs `gcloud functions deploy clinvarscv --gen2 --region=us-central1 ...` with `--service-account=clinvarscv-runtime@clingen-dx.iam.gserviceaccount.com`.

Its infrastructure is configured in the ClinGen [architecture](https://github.com/clingen-data-model/architecture) repo's Terraform. That repo is private to ClinGen members.

- [`terraform/prod/main.tf`](https://github.com/clingen-data-model/architecture/blob/master/terraform/prod/main.tf)
  - creates the function's runtime service account, `clinvarscv-runtime` (`clinvarscv_runtime`), and lets it run BigQuery jobs in `clingen-dx` (`clinvarscv_runtime_bq_user`);
  - lets the `clingen-dx` Cloud Build service account deploy functions (`cloudbuild_cloudfunctions_grant`, `cloudbuild_cloudrun_admin_grant`) and deploy them as `clinvarscv-runtime` (`cloudbuild_actas_clinvarscv_runtime`);
  - lets the service account that the web service runs as in `prod-cluster` call the function (`clinvarscv_invoker_submitter`).
- [`terraform/dev/bigquery.tf`](https://github.com/clingen-data-model/architecture/blob/master/terraform/dev/bigquery.tf) creates the `clingen-dev.clinvar_submitter` dataset and gives `clinvarscv-runtime` read access to it (`clinvar_submitter_clinvarscv_viewer`).
- [`terraform/shared/iam/main.tf`](https://github.com/clingen-data-model/architecture/blob/master/terraform/shared/iam/main.tf)
  - defines the `cloudbuildFunctionIamManager` custom role, which lets Cloud Build set the function's IAM policy;
  - grants the `clingen-dx` Cloud Build service account `cloudfunctions.developer` (`prod_cloudbuild_cloudfunc_developer`, `prod_cloudbuild_cloudfunc_binding`).
- [`terraform/stage/cloudbuild_triggers.tf`](https://github.com/clingen-data-model/architecture/blob/master/terraform/stage/cloudbuild_triggers.tf) defines `clinvar-scv-gcp-function-push`. On pushes to `master` that change `gcp/function-source/**`, it ran `cloudbuild.yaml` in `clingen-stage`, deploying the **stage** function. It is disabled in Terraform as of November 2026. The production trigger, `ClinVarSCVChange`, had already been disabled and has been removed from Terraform.

Pushing to `master` no longer deploys ClinVarSCV. A production deploy runs `cloudbuild.yaml` with Cloud Build in `clingen-dx` by hand, for example from the repo root:

```
gcloud builds submit --project clingen-dx --config gcp/function-source/cloudbuild.yaml .
```

## Import output to a ClinVar Submitter Form
After generating converted clinvar submitter output take the output file (in the examples above called myoutput.csv)
and either copy and past it or import it into the Variant Sheet of of the [ClinVarSubmissionTemplate.xlsx](ftp://ftp.ncbi.nlm.nih.gov/pub/clinvar/submission_templates/SubmissionTemplate.xlsx) file 
(a snapshot of which may be found in the data folder). 

## RELEASE NOTES 
Not supported in this release
1.	Phenotypes in Condition.
2.	Does not handle multiple codings in condition.disease.
3.	No validation of terms used for criteria rules or strength. 
4.	Assumes a two-term space separated value for strength.
5.	No sorting of summarized met strength codes.
6.  No support yet for multiple file or directory input.

### 11.Sep.2025
#### (fixed) Update ClinVar template column mappings to match current template
*these are the specific column changes*
* Mode of inheritance: AK → AL
* Classification citations: AL → AM  
* Citations or URLs for classification: AM → AN
* Comment on classification: AN → AK

### 08.Aug.2025
#### (fixed) Remove functional consequence columns to match current ClinVar submission template format
*these are the specific column changes*
* (remove) Functional consequence (AQ)
* (remove) Comment on functional consequence (AR)
* All subsequent columns shifted left by 2 positions to align with updated SubmissionTemplate.xlsx

### 10.Nov.2022
#### (fixed) #43 Remove 2 assertion method columns to match Nov 2022 ClinVar submission file changes.
*these are the specific column changes*
* (remove) Assertion method (AK)
* (remove) Assertion method citation (AL)

### 06.May.2022
#### (fixed) #21 Modified the output to match March 2022 ClinVar submission excel file format column changes
*these are the specific column changes*
* (remove) Trace or probe data (V)
* (remove) Official allele name (AA)
* (remove) Condition category (AH)
* (added) Assertion score  (between Clin Sig & Date Last Eval)
* (remove) Number of chromosomes with variant (BQ)
* (remove) Citations or URLs that cannot be represented in evidence citations column (CA)
#### (fixed) #22 Clinvar Submitter Service is returning 400 error
Root cause: When calling the with variant that has no b38 or preferred name the clinvar-submitter service was throwing an uncaught exception
Resolution: Added capability to grab the b37 hgvs and refseq accession if b38 and preferred name is not available. As well, as embedded a new ERROR code *E-203 to handle exceptional situations when neither b38, b37 or preferred names exist. The new error code will be embedded in the output that is pasted in the corresponding `hgvs` and `refseq` columns if this occurs.
#### (fixed) #24 Some mode of inheritance values not compatible with ClinVar format
Root cause: in the VCI there is the option to choose inheritance pattern 'adjectives' which are currently added within parantheses at the end of the inheritance term selected. When an 'adjective' suffix is selected in VCI
it breaks the format expected in the ClinVar submission. 
Resolution: While there is not a perfect alignment between all of the VCI moi terms and clinvar's allowed terms, we can alleviate this issue by dropping the paranthesed 'adjective' selection when it exists on a MOI term other than 'Other'. When 'Other' is selecte with an moi 'adjective' we will use the 'adjective'. This will allow almost all combinations from VCI to work with ClinVar. For those that don't align there would need to be a request to change the VCI selections or ClinVar allowed terms or to define a finer mapping to be incorporated in this service's translation.
