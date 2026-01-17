"""
Production-grade batch inference service for MLflow model on Kubernetes.
Fetches data from Digital Ocean Spaces, sends parallel batch requests, 
and writes results back to object storage.
"""

import os
import requests
import json
import pandas as pd
import boto3
import logging
import datetime
import uuid
import time
from io import BytesIO
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Digital Ocean Spaces Configuration
DO_SPACES_ACCESS_KEY = os.getenv('DO_SPACES_ACCESS_KEY')
DO_SPACES_SECRET_KEY = os.getenv('DO_SPACES_SECRET_KEY')
DO_SPACES_REGION = os.getenv('DO_SPACES_REGION', 'fra1')
DO_SPACES_BUCKET = os.getenv('DO_SPACES_BUCKET', 'breast-cancer-detection-ml')
ENDPOINT_URL = os.getenv('DO_SPACES_ENDPOINT_URL', f'https://{DO_SPACES_REGION}.digitaloceanspaces.com')

# MLflow Inference Configuration
MLFLOW_INFERENCE_URL = os.getenv('MLFLOW_INFERENCE_URL', 'http://165.227.244.37:8501/invocations')
REQUEST_TIMEOUT = int(os.getenv('REQUEST_TIMEOUT', '30'))  # seconds
MAX_RETRIES = int(os.getenv('MAX_RETRIES', '3'))
MAX_WORKERS = int(os.getenv('MAX_WORKERS', '10'))  # Parallel request workers


@dataclass
class BatchJob:
    """Represents a single batch inference job."""
    job_id: str
    input_key: str
    data: pd.DataFrame
    timestamp: str


class S3Client:
    """Thread-safe S3 client wrapper for Digital Ocean Spaces."""
    
    def __init__(self):
        self.client = boto3.client(
            's3',
            endpoint_url=ENDPOINT_URL,
            aws_access_key_id=DO_SPACES_ACCESS_KEY,
            aws_secret_access_key=DO_SPACES_SECRET_KEY
        )
    
    def list_files(self, prefix: str) -> List[str]:
        """List all files with given prefix in bucket."""
        try:
            response = self.client.list_objects_v2(
                Bucket=DO_SPACES_BUCKET,
                Prefix=prefix
            )
            
            if 'Contents' not in response:
                logger.warning(f"No files found with prefix: {prefix}")
                return []
            
            files = [obj['Key'] for obj in response['Contents']]
            logger.info(f"Found {len(files)} files in {prefix}")
            return files
        
        except Exception as e:
            logger.error(f"Error listing files from S3: {e}")
            raise
    
    def read_csv(self, key: str) -> pd.DataFrame:
        """Read CSV file from S3 into DataFrame."""
        try:
            response = self.client.get_object(Bucket=DO_SPACES_BUCKET, Key=key)
            df = pd.read_csv(BytesIO(response['Body'].read()))
            logger.debug(f"Read {len(df)} rows from {key}")
            return df
        
        except Exception as e:
            logger.error(f"Error reading CSV from S3 ({key}): {e}")
            raise
    
    def write_csv(self, df: pd.DataFrame, key: str) -> None:
        """Write DataFrame as CSV to S3."""
        try:
            csv_buffer = BytesIO()
            df.to_csv(csv_buffer, index=False)
            csv_buffer.seek(0)
            
            self.client.put_object(
                Bucket=DO_SPACES_BUCKET,
                Key=key,
                Body=csv_buffer.getvalue(),
                ContentType='text/csv'
            )
            logger.info(f"Written {len(df)} rows to {key}")
        
        except Exception as e:
            logger.error(f"Error writing CSV to S3 ({key}): {e}")
            raise


class MLflowInferenceClient:
    """Client for MLflow inference service with retry logic."""
    
    def __init__(self, url: str = MLFLOW_INFERENCE_URL):
        self.url = url
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
    
    @retry(
        stop=stop_after_attempt(MAX_RETRIES),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((requests.exceptions.RequestException, requests.exceptions.Timeout)),
        reraise=True
    )
    def predict(self, df: pd.DataFrame) -> List[float]:
        """Send prediction request with automatic retry logic."""
        payload = {
            "dataframe_split": {
                "columns": df.columns.tolist(),
                "data": df.values.tolist()
            }
        }
        
        try:
            response = self.session.post(
                self.url,
                json=payload,
                timeout=REQUEST_TIMEOUT
            )
            response.raise_for_status()
            result = response.json()
            
            logger.debug(f"Raw response type: {type(result)}, first 200 chars: {str(result)[:200]}")
            
            # Handle different response formats from MLflow
            if isinstance(result, list):
                # Direct list of predictions
                predictions = result
            elif isinstance(result, dict):
                # Dictionary response - try common keys
                if 'predictions' in result:
                    predictions = result['predictions']
                elif 'prediction' in result:
                    predictions = result['prediction']
                elif 'outputs' in result:
                    predictions = result['outputs']
                # Check if dict has numeric string keys (MLflow common format: {"0": val, "1": val, ...})
                elif all(str(k).isdigit() for k in result.keys()):
                    logger.debug(f"Detected numeric-keyed dict response with {len(result)} predictions")
                    predictions = [result[str(i)] for i in range(len(result))]
                else:
                    # Log the actual keys to help debug
                    logger.warning(f"Unexpected dict response format. Keys: {list(result.keys())[:10]}")
                    raise ValueError(f"Cannot extract predictions from dict. Keys: {list(result.keys())[:10]}, Sample: {str(result)[:500]}")
            else:
                raise ValueError(f"Unexpected response format: {type(result)}, value: {str(result)[:200]}")
            
            # Ensure predictions is a list
            if not isinstance(predictions, list):
                predictions = list(predictions)
            
            logger.debug(f"Extracted {len(predictions)} predictions")
            return predictions
        
        except requests.exceptions.Timeout:
            logger.error(f"Request timeout after {REQUEST_TIMEOUT}s")
            raise
        
        except requests.exceptions.RequestException as e:
            logger.error(f"Request failed: {e}")
            raise
        
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON response: {e}")
            raise


class BatchInferenceProcessor:
    """Orchestrates batch inference workflow."""
    
    def __init__(self, max_workers: int = MAX_WORKERS, today: Optional[str] = None):
        self.s3_client = S3Client()
        self.inference_client = MLflowInferenceClient()
        self.max_workers = max_workers
        self.today = datetime.date.today().strftime("%Y-%m-%d") if today is None else today
    
    def load_batch_jobs(self, input_prefix: Optional[str] = None) -> List[BatchJob]:
        """Load all batch jobs from S3."""
        if input_prefix is None:
            input_prefix = f'input/raw/{self.today}/'
        
        logger.info(f"Loading batch jobs from: {input_prefix}")
        
        file_keys = self.s3_client.list_files(input_prefix)
        
        if not file_keys:
            logger.warning("No batch jobs found")
            return []
        
        jobs = []
        for key in file_keys:
            # Skip non-CSV files
            if not key.endswith('.csv'):
                continue
            
            try:
                df = self.s3_client.read_csv(key)
                job_id = key.split('/')[-1].replace('.csv', '')
                
                job = BatchJob(
                    job_id=job_id,
                    input_key=key,
                    data=df,
                    timestamp=self.today
                )
                jobs.append(job)
            
            except Exception as e:
                logger.error(f"Failed to load job from {key}: {e}")
                continue
        
        logger.info(f"Loaded {len(jobs)} batch jobs")
        return jobs
    
    def process_job(self, job: BatchJob) -> Tuple[BatchJob, Optional[pd.DataFrame], Optional[Exception]]:
        """Process a single batch job."""
        logger.info(f"Processing job: {job.job_id}")
        
        try:
            # Get predictions
            predictions = self.inference_client.predict(job.data)
            
            # Add predictions to DataFrame
            result_df = job.data.copy()
            result_df['prediction'] = predictions
            result_df['job_id'] = job.job_id
            result_df['processed_at'] = datetime.datetime.utcnow().isoformat()
            
            logger.info(f"✓ Job {job.job_id} completed successfully")
            return job, result_df, None
        
        except Exception as e:
            logger.error(f"✗ Job {job.job_id} failed: {e}")
            return job, None, e
    
    def save_results(self, job: BatchJob, result_df: pd.DataFrame) -> None:
        """Save prediction results to S3."""
        output_key = f'input/processed/{job.timestamp}/{job.job_id}.csv'
        
        try:
            self.s3_client.write_csv(result_df, output_key)
            logger.info(f"✓ Results saved: {output_key}")
        
        except Exception as e:
            logger.error(f"✗ Failed to save results for {job.job_id}: {e}")
            raise
    
    def run(self, input_prefix: Optional[str] = None) -> Dict[str, any]:
        """Run batch inference pipeline with parallel processing."""
        start_time = time.time()
        logger.info("="*60)
        logger.info("Starting Batch Inference Pipeline")
        logger.info("="*60)
        
        # Load jobs
        jobs = self.load_batch_jobs(input_prefix)
        
        if not jobs:
            logger.warning("No jobs to process")
            return {
                'status': 'no_jobs',
                'total_jobs': 0,
                'successful': 0,
                'failed': 0,
                'duration_seconds': 0
            }
        
        # Process jobs in parallel
        successful = 0
        failed = 0
        errors = []
        
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # Submit all jobs
            future_to_job = {
                executor.submit(self.process_job, job): job 
                for job in jobs
            }
            
            # Collect results as they complete
            for future in as_completed(future_to_job):
                job = future_to_job[future]
                
                try:
                    job, result_df, error = future.result()
                    
                    if error is None and result_df is not None:
                        # Save successful results
                        self.save_results(job, result_df)
                        successful += 1
                    else:
                        failed += 1
                        errors.append({
                            'job_id': job.job_id,
                            'error': str(error)
                        })
                
                except Exception as e:
                    failed += 1
                    errors.append({
                        'job_id': job.job_id,
                        'error': str(e)
                    })
                    logger.error(f"Unexpected error processing job: {e}")
        
        # Summary
        duration = time.time() - start_time
        logger.info("="*60)
        logger.info("Batch Inference Pipeline Completed")
        logger.info(f"Total jobs: {len(jobs)}")
        logger.info(f"Successful: {successful}")
        logger.info(f"Failed: {failed}")
        logger.info(f"Duration: {duration:.2f}s")
        logger.info("="*60)
        
        if errors:
            logger.error("Failed jobs:")
            for err in errors:
                logger.error(f"  - {err['job_id']}: {err['error']}")
        
        return {
            'status': 'completed',
            'total_jobs': len(jobs),
            'successful': successful,
            'failed': failed,
            'errors': errors,
            'duration_seconds': duration
        }


def main():
    """Main entry point for batch inference."""
    try:
        processor = BatchInferenceProcessor(max_workers=MAX_WORKERS, today="2024-12-30")
        results = processor.run()
        
        # Exit with appropriate code
        if results['failed'] > 0:
            logger.warning(f"Pipeline completed with {results['failed']} failures")
            exit(1)
        else:
            logger.info("Pipeline completed successfully")
            exit(0)
    
    except Exception as e:
        logger.error(f"Pipeline failed with critical error: {e}")
        exit(1)


if __name__ == "__main__":
    main()


