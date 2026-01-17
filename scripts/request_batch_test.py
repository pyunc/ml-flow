import requests
import json
import pandas as pd
from sklearn.datasets import make_regression

# Generate sample data for prediction
X_new, _ = make_regression(n_features=13, n_informative=1, random_state=42, shuffle=False)

# Create a DataFrame and save as CSV
df = pd.DataFrame(X_new, columns=[f"feature_{i}" for i in range(13)])
csv_file = "batch_data.csv"
df.to_csv(csv_file, index=False)

print(f"CSV file created: {csv_file}")
print(df.head())

# Prepare the payload for batch prediction using CSV format
payload = {
    "dataframe_split": {
        "columns": df.columns.tolist(),
        "data": df.values.tolist()
    }
}

# Send POST request to MLflow model server
url = "http://localhost:5001/invocations"
headers = {"Content-Type": "application/json"}

response = requests.post(url, json=payload, headers=headers)

print("\nStatus Code:", response.status_code)
print("Response:", response.json())

# Save predictions to output CSV
predictions = response.json()
df['prediction'] = predictions
df.to_csv("batch_predictions.csv", index=False)
print(f"\nPredictions saved to: batch_predictions.csv")


