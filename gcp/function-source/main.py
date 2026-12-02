# Find SCV by Submitter Local Key
import re

from google.cloud import bigquery

# The VCI submits with a local_key that starts with the interpretation's UUID;
# scv_lookup.prefix_key holds that UUID, always lowercase.
LOCAL_KEY_PATTERN = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")

# scv_lookup is rebuilt on each ClinVar release by the clinvar-ingest
# pipeline (clinvar_ingest.refresh_scv_lookup).
QUERY = ("SELECT id FROM `clingen-dev.clinvar_submitter.scv_lookup`"
         " WHERE prefix_key = @local_key")

_client = None


def _bigquery_client():
    global _client
    if _client is None:
        _client = bigquery.Client()
    return _client


def findByLocalKey(request):
    request_json = request.get_json(silent=True)
    if request.args and 'local_key' in request.args:
        local_key = request.args.get('local_key')
    elif isinstance(request_json, dict) and 'local_key' in request_json:
        local_key = request_json['local_key']
    else:
        return ("required argument 'local_key' missing", 400)

    if not isinstance(local_key, str) or not LOCAL_KEY_PATTERN.fullmatch(local_key):
        return ("local_key must be a lowercase UUID", 400)

    print(f"{QUERY} [local_key={local_key}]")

    job_config = bigquery.QueryJobConfig(
        query_parameters=[bigquery.ScalarQueryParameter("local_key", "STRING", local_key)]
    )
    # query_and_wait runs a short query in one API call, where query() and
    # result() take several.
    rows = list(_bigquery_client().query_and_wait(QUERY, job_config=job_config))
    if len(rows) != 1:
        return ("no exact match found for local_key", 400)
    return rows[0]["id"]
