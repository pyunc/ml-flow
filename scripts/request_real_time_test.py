# import requests
# import json
# from sklearn.datasets import make_regression

# # Generate sample data for prediction
# X_new, _ = make_regression(n_features=13, n_informative=1, random_state=42, shuffle=False)

# # Prepare the payload for the POST request
# payload = {
#     "dataframe_split": {
#         "columns": [f"feature_{i}" for i in range(13)],
#         "data": X_new.tolist()[:5]  # Use first 5 samples
#     }
# }

# # Send POST request to MLflow model server
# url = "http://0.0.0.0:8081/invocations"
# headers = {"Content-Type": "application/json"}

# response = requests.post(url, json=payload, headers=headers)

# print("Status Code:", response.status_code)
# print("Response:", response.json())

import requests
import json
from sklearn.datasets import make_regression

# Generate sample data for prediction
X_new, _ = make_regression(n_features=13, n_informative=1, random_state=42, shuffle=False)

# Prepare the payload for the POST request
payload = {
    "dataframe_split": {
        "columns": [f"feature_{i}" for i in range(13)],
        "data": X_new.tolist()[:5]  # Use first 5 samples
    }
}

# Send POST request to MLflow model server running in Docker
url = "http://localhost:5001/invocations"
headers = {"Content-Type": "application/json"}

try:
    response = requests.post(url, json=payload, headers=headers)
    print("Status Code:", response.status_code)
    print("Response:", response.json())
except requests.exceptions.ConnectionError:
    print("Error: Could not connect to MLflow server at localhost:5001")
    print("Make sure Docker container is running:")
    print("docker run -p 5001:8080 -e DISABLE_NGINX=true -e MLFLOW_MODELS_WORKERS=4 docker.io/pauloyuncha/wine-cls:latest")