"""
MLflow Model Registry Example - Register and manage model versions
"""
import os
import mlflow
from mlflow.tracking import MlflowClient
from dotenv import load_dotenv
load_dotenv()

# Configuration
MLFLOW_TRACKING_URI = os.getenv("MLFLOW_TRACKING_URI", "http://mlflow.drausaude.com.br")
MLFLOW_USERNAME = os.getenv("MLFLOW_USERNAME", "mlflow")
MLFLOW_PASSWORD = os.getenv("MLFLOW_PASSWORD")

# Set up authentication
os.environ["MLFLOW_TRACKING_USERNAME"] = MLFLOW_USERNAME
os.environ["MLFLOW_TRACKING_PASSWORD"] = MLFLOW_PASSWORD

# S3/Spaces configuration for artifacts
AWS_ACCESS_KEY_ID = os.getenv("AWS_ACCESS_KEY_ID")
AWS_SECRET_ACCESS_KEY = os.getenv("AWS_SECRET_ACCESS_KEY")
MLFLOW_S3_ENDPOINT_URL = os.getenv("MLFLOW_S3_ENDPOINT_URL")

# Set up S3/Spaces credentials for artifact storage
if AWS_ACCESS_KEY_ID:
    os.environ["AWS_ACCESS_KEY_ID"] = AWS_ACCESS_KEY_ID
if AWS_SECRET_ACCESS_KEY:
    os.environ["AWS_SECRET_ACCESS_KEY"] = AWS_SECRET_ACCESS_KEY
if MLFLOW_S3_ENDPOINT_URL:
    os.environ["MLFLOW_S3_ENDPOINT_URL"] = MLFLOW_S3_ENDPOINT_URL



# Set tracking URI
mlflow.set_tracking_uri(MLFLOW_TRACKING_URI)

# Initialize client
client = MlflowClient()

def get_best_model(experiment_name="iris-classification", metric="accuracy"):
    """
    Find the best model from an experiment based on a metric
    """
    experiment = client.get_experiment_by_name(experiment_name)
    if experiment is None:
        print(f"Experiment '{experiment_name}' not found!")
        return None
    
    runs = client.search_runs(
        experiment_ids=[experiment.experiment_id],
        order_by=[f"metrics.{metric} DESC"],
        max_results=1
    )

    #print(runs)
    
    if not runs:
        print("No runs found!")
        return None
    
    best_run = runs[0]
    # print(f"Best run ID: {best_run.info.run_id}")
    # print(f"Best {metric}: {best_run.data.metrics[metric]:.4f}")
    # print(f"Parameters: {best_run.data.params}")
    print('all best_run params:')
    print(best_run)
    
    return best_run

# get_best_model()

def register_best_model(model_name="iris-classifier", experiment_name="iris-classification"):
    """
    Register the best model from an experiment
    """
    best_run = get_best_model(experiment_name)
    if best_run is None:
        return None
    
    # The model might already be registered from training
    # Let's get the latest version
    # try:
    #     latest_versions = client.get_latest_versions(model_name, stages=["None"])
    #     if latest_versions:
    #         latest_version = latest_versions[0].version
    #         print(f"Latest model version: {latest_version}")
    #         return model_name, latest_version
    # except:
    #     print(f"Model '{model_name}' not found in registry")
    
    # Register model from the best run
    model_uri = f"runs:/{best_run.info.run_id}/model"
    model_details = mlflow.register_model(model_uri, model_name)
    
    print(f"Registered model '{model_name}' version {model_details.version}")
    print('model_details')
    print(model_details)
    return model_name, model_details.version

def promote_to_production(model_name="iris-classifier", version=None):
    """
    Promote a model version to production
    """
    if version is None:
        # Get the latest version
        versions = client.get_latest_versions(model_name, stages=["None"])
        if not versions:
            print("No model versions found!")
            return False
        version = versions[0].version
    
    # Transition to production
    client.transition_model_version_stage(
        name=model_name,
        version=version,
        stage="Production",
        archive_existing_versions=True
    )
    
    print(f"Model '{model_name}' version {version} promoted to Production")
    return True

def list_models():
    """
    List all registered models
    """
    models = client.search_registered_models()
    
    print("\nRegistered Models:")
    print("=" * 80)
    
    for model in models:
        print(f"\nModel Name: {model.name}")
        print(f"Description: {model.description or 'N/A'}")
        
        # Get all versions
        versions = client.search_model_versions(f"name='{model.name}'")
        
        for version in versions:
            print(f"  Version {version.version}:")
            print(f"    Stage: {version.current_stage}")
            print(f"    Run ID: {version.run_id}")
            print(f"    Status: {version.status}")

def get_production_model(model_name="iris-classifier"):
    """
    Get the production model URI
    """
    versions = client.get_latest_versions(model_name, stages=["Production"])
    
    if not versions:
        print(f"No production version found for '{model_name}'")
        return None
    
    version = versions[0]
    model_uri = f"models:/{model_name}/production"
    
    print(f"Production model: {model_name} v{version.version}")
    print(f"Model URI: {model_uri}")
    print(f"Run ID: {version.run_id}")
    
    return model_uri



if __name__ == "__main__":
    print(f"MLflow Server: {MLFLOW_TRACKING_URI}")
    print("-" * 80)
    
    # List existing models
    list_models()
    
    print("\n" + "=" * 80)
    print("Model Registration Workflow")
    print("=" * 80)
    
    # Register best model
    model_name, version = register_best_model()
    print(f"\nRegistered Model: {model_name}, Version: {version}")
    
    if model_name and version:
        # Promote to production
        print(f"\nPromoting model to production...")
        promote_to_production(model_name, version)
        
        # Get production model URI
        print(f"\nProduction model:")
        model_uri = get_production_model(model_name)
        
        print("\n" + "=" * 80)
        print("Deployment Instructions:")
        print("=" * 80)
        print(f"To deploy this model to the serving endpoint, run on the server:")
        print(f"  sudo /opt/mlflow/deploy_model.sh {model_uri}")
        print("\nOr use SSH:")
        print(f"  ssh root@YOUR_SERVER_IP 'sudo /opt/mlflow/deploy_model.sh {model_uri}'")
