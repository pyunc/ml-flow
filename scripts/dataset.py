import os
import requests
import json
import pandas as pd
from sklearn.datasets import make_regression
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Generate sample data for prediction
X_new, _ = make_regression(n_features=13, n_informative=1, random_state=42, shuffle=False)

# Digital Ocean Spaces Configuration from environment
DO_SPACES_ACCESS_KEY = os.getenv('DO_SPACES_ACCESS_KEY')
DO_SPACES_SECRET_KEY = os.getenv('DO_SPACES_SECRET_KEY')
DO_SPACES_REGION = os.getenv('DO_SPACES_REGION', 'fra1')
DO_SPACES_BUCKET = os.getenv('DO_SPACES_BUCKET', 'breast-cancer-detection-ml')

# ENDPOINT = 'https://breast-cancer-detection-ml.fra1.digitaloceanspaces.com'

ENDPOINT = os.getenv('DO_SPACES_ENDPOINT_URL', 'https://fra1.digitaloceanspaces.com')
BUCKET = DO_SPACES_BUCKET
PREFIX = 'models/'

DIGITALOCEAN_ACCESS_TOKEN = os.getenv('DIGITALOCEAN_ACCESS_TOKEN')


for i in range(25):
 
    import uuid
    unique_id = str(uuid.uuid4())[:8]
    
    # Create a DataFrame 
    df = pd.DataFrame(X_new, columns=[f"feature_{i}" for i in range(13)])
    csv_file = f"data_{unique_id}.csv"
    # df.to_csv(csv_file, index=False)
    # s3 put csv to digital ocean spaces
    # upload this dataframe to digital ocean spaces without saving locally

    endpoint_url = f'https://{DO_SPACES_REGION}.digitaloceanspaces.com'

    # import boto3
    # s3 = boto3.client(
    #         's3',
    #         endpoint_url=endpoint_url,
    #         aws_access_key_id=DO_SPACES_ACCESS_KEY,
    #         aws_secret_access_key=DO_SPACES_SECRET_KEY
    #     )
    # s3.upload_file(csv_file, BUCKET, f'input/raw/{csv_file}')

    import boto3
    from io import BytesIO
    s3 = boto3.client(
            's3',
            endpoint_url=endpoint_url,
            aws_access_key_id=DO_SPACES_ACCESS_KEY,
            aws_secret_access_key=DO_SPACES_SECRET_KEY
        )
    
    # Convert DataFrame to CSV in memory
    csv_buffer = BytesIO()
    df.to_csv(csv_buffer, index=False)
    csv_buffer.seek(0)  # Reset buffer position to the beginning
    
    # Upload from memory
    # today
    import datetime
    today = datetime.date.today().strftime("%Y-%m-%d")
    s3.put_object(
        Bucket=BUCKET,
        Key=f'input/raw/{today}/{csv_file}',
        Body=csv_buffer.getvalue()
    )