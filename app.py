from flask import Flask, request, jsonify
from datetime import datetime

app = Flask(__name__)

samples = []

def find_sample_by_id(id):
    for sample in samples:
        if sample["id"] == id:
            return sample
    return None 

def verify_date(date):
    try:
        parsed_date = datetime.strptime(date, "%Y-%m-%d")
        return parsed_date
    except (ValueError):
        return None

@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "healthy"}), 200

# Get samples

@app.route("/samples", methods=["GET","POST"])
def get_samples():
    if request.method == "GET":
        return jsonify(samples), 200
    
    if not request.is_json:
        return jsonify({"error": "must be in JSON format"}), 415
    
    data = request.get_json()

    required = ["patient_id", "collection_date", "sperm_count", "motility_percentage"]
    missing = [field for field in required if field not in data]

    if missing:
        return jsonify({"error": f"missing required fields {missing}"}), 400
    
    date = verify_date(data["collection_date"])
    if not date:
        return jsonify({"error": "not a valid collection date (YYYY-mm-dd)"}), 400
    
    try:
        sperm = int(data["sperm_count"])
    except (ValueError, TypeError):
        return jsonify({"error": "sperm count must be an integer"}), 400
    
    try:
        motility = float(data["motility_percentage"])

        if not (0.0 <= motility <= 100):
            return jsonify({"error": "motility percentage must be between 0 and 100"}), 400
    except (ValueError, TypeError):
        return jsonify({"error": "motility percentage must be a float"}), 400
    
    id = max((d["id"] for d in samples), default=0) + 1

    sample = {"id": id, "patient_id": data["patient_id"], "collection_date": date.isoformat(), "sperm_count": sperm, "motility_percentage": motility}

    samples.append(sample)
    return jsonify(sample), 201


# Get samples by id
@app.route("/samples/<int:sample_id>", methods=["GET"])
def find_sample(sample_id):
    sample = find_sample_by_id(sample_id)
    if not sample:
        return jsonify({"error":f"sample with id of {sample_id} not found"}), 404
    return jsonify(sample), 200

# update samples (partial okay)
@app.route("/samples/<int:sample_id>", methods=["PUT"])
def update_sample(sample_id):
    sample = find_sample_by_id(sample_id)
    if not sample:
        return jsonify({"error": f"couldnt find sample of {sample_id}"}), 404
    
    if not request.is_json:
        return jsonify({"error": "must be in json format"}), 415
    
    data = request.get_json()

    if "patient_id" in data:
        sample["patient_id"] = data["patient_id"]
    
    if "collection_date" in data:
        date = verify_date(data["collection_date"])
        if not date:
            return jsonify({"error": "not a valid date (YYYY-mm-dd)"}), 400
        sample["collection_date"] = date
    
    if "sperm_count" in data:
        try:
            sperm = int(data["sperm_count"])

            sample["sperm_count"] = sperm
        except (ValueError, TypeError):
            return jsonify({"error": "sperm count must be an int"}), 400
    if "motility_percentage" in data:
        try:
            motility = float(data["motility_percentage"])

            if not (0.0 <= motility <= 100):
                return jsonify({"error": "motility must be between 0 and 100"}), 400
            sample["motility_percentage"] = motility
        except (ValueError, TypeError):
            return jsonify({"error": "motiltity must be a float"}), 400
    return jsonify(sample), 200

if __name__ == '__main__':
    app.run(debug=True, host="0.0.0.0", port = 5000)
    

