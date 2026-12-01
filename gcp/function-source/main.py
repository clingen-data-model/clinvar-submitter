# Find SCV by Submitter Local Key
from google.cloud import bigquery
import json

def findByLocalKey(request):

    request_json = request.get_json()
    if request.args and 'local_key' in request.args:
        local_key = request.args.get('local_key')
    elif request_json and 'local_key' in request_json:
        local_key = request_json['local_key']
    else:
        return ("required argument 'local_key' missing",400)
    
    client = bigquery.Client()

    # Perform a query. scv_lookup is rebuilt on each ClinVar release by the
    # clinvar-ingest pipeline (clinvar_ingest.refresh_scv_lookup).
    QUERY = ("SELECT id FROM `clingen-dev.clinvar_submitter.scv_lookup`"
             " WHERE prefix_key = @local_key")
    job_config = bigquery.QueryJobConfig(
        query_parameters=[bigquery.ScalarQueryParameter("local_key", "STRING", local_key)]
    )

    print(f"{QUERY} [local_key={local_key!r}]")

    query_job = client.query(QUERY, job_config=job_config)  # API request
    rows = query_job.result()  # Waits for query to finish

    if rows.total_rows != 1:
        return ("no exact match found for local_key",400)
  
    return serialize_bq_row_iterator(rows)[0]['id']

def serialize_bq_row_iterator(row_iterator:bigquery.table.RowIterator): 
    df = row_iterator.to_dataframe()
    j = df.to_json(orient="records")
    return json.loads(j)
