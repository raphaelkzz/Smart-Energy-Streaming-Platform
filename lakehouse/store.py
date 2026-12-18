"""Local MinIO is private. Only the build process needs write access."""
import os
import secrets
import subprocess

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError
from pyiceberg.catalog.sql import SqlCatalog

from api.data import ROOT

WORK = ROOT / 'artifacts/lakehouse'
ENV = ROOT / 'artifacts/api/lake.env'
BUCKET = 'smart-energy-h1'
IN_BATCH = os.getenv('ENERGY_BATCH') == '1'
ENDPOINT = 'http://lake-minio:9000' if IN_BATCH else 'http://127.0.0.1:19000'


def storage():
    WORK.mkdir(parents=True, exist_ok=True)
    if not IN_BATCH:
        ENV.parent.mkdir(parents=True, exist_ok=True)
    if not IN_BATCH and not ENV.exists():
        with ENV.open('x', encoding='ascii') as f:
            f.write('LAKE_PASSWORD=' + secrets.token_hex(24))
        if os.name != 'nt':
            ENV.chmod(0o600)
    if IN_BATCH:
        password = os.environ['LAKE_PASSWORD']
    else:
        password = ENV.read_text('ascii').strip().split('=', 1)[1]
        subprocess.run(['docker','compose','-p','smart-energy-lake','--env-file',str(ENV),
                        '-f','compose.lake.yaml','up','-d','--wait'], cwd=ROOT, check=True,
                       env={**os.environ, 'LAKE_PASSWORD':password})
    s3 = boto3.client('s3', endpoint_url=ENDPOINT, region_name='us-east-1',
                      aws_access_key_id='energy_lake', aws_secret_access_key=password,
                      config=Config(s3={'addressing_style':'path'}))
    try:
        s3.head_bucket(Bucket=BUCKET)
    except ClientError as exc:
        if exc.response['ResponseMetadata']['HTTPStatusCode'] != 404:
            raise
        s3.create_bucket(Bucket=BUCKET)
    catalog = SqlCatalog('uci', **{
        'uri': 'sqlite:///' + (WORK/'catalog.db').as_posix(),
        'warehouse': f's3://{BUCKET}/warehouse',
        's3.endpoint':ENDPOINT, 's3.region':'us-east-1',
        's3.access-key-id':'energy_lake','s3.secret-access-key':password,
        'py-io-impl':'pyiceberg.io.pyarrow.PyArrowFileIO'})
    catalog.create_namespace_if_not_exists('energy')
    return s3, catalog


if __name__ == '__main__':
    storage()
