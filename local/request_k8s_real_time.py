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

# URLs to try (in order of preference)
urls = [
    # "http://localhost:8501/invocations",  # k3d port mapping
    "http://165.227.244.37:8501/invocations",  # External IP from LoadBalancer
    # "http://127.0.0.1:8501/invocations",  # Alternative localhost
]

headers = {"Content-Type": "application/json"}

print("Testing MLflow inference service on Kubernetes...")
print("-" * 60)

for url in urls:
    print(f"\nTrying URL: {url}")
    try:
        response = requests.post(url, json=payload, headers=headers, timeout=10)
        print(f"✓ Status Code: {response.status_code}")
        if response.status_code == 200:
            print(f"✓ Response: {response.json()}")
            print("\n✓ Success! Inference service is working.")
            break
        else:
            print(f"✗ Error Response: {response.text}")
    except requests.exceptions.ConnectionError as e:
        print(f"✗ Connection Error: Could not connect")
    except requests.exceptions.Timeout:
        print(f"✗ Timeout: Request took too long")
    except Exception as e:
        print(f"✗ Error: {str(e)}")
else:
    print("\n" + "=" * 60)
    print("All URLs failed. Troubleshooting steps:")
    print("=" * 60)
    print("1. Check if pods are running:")
    print("   kubectl get pods -l app=mlflow-inference")
    print("\n2. Check pod logs:")
    print("   kubectl logs -l app=mlflow-inference --tail=50")
    print("\n3. Port forward to test locally:")
    print("   kubectl port-forward svc/mlflow-inference-service 8501:8501")
    print("\n4. Check service endpoints:")
    print("   kubectl get endpoints mlflow-inference-service")
    print("\n5. Verify k3d port mapping:")
    print("   k3d cluster list")
    print("   docker ps | grep k3d")