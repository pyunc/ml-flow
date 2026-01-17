import mlflow.sklearn
from sklearn.datasets import make_regression

model_name = "wine-cls"
model_version = "challenger"


# Load the model from the Model Registry
# model_uri = f"models:/{model_name}/{model_version}"
model_uri = f"models:/{model_name}@{model_version}"
model = mlflow.sklearn.load_model(model_uri)

# Generate a new dataset for prediction and predict
X_new, _ = make_regression(n_features=13, n_informative=1, random_state=42, shuffle=False)
y_pred_new = model.predict(X_new)

print(X_new)

# bash 

# serve local
# mlflow models serve -m models:/wine-cls/production -p 5000

# serve with docker
# mlflow models build-docker -m models:/wine-cls/production -n docker.io/pauloyuncha/wine-cls --enable-mlserver

# run docker container
# docker run -p 5001:8080 -e DISABLE_NGINX=true -e MLFLOW_MODELS_WORKERS=4 docker.io/pauloyuncha/wine-cls:latest 


