from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from functools import wraps
import os

app = Flask(__name__)

app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv("DATABASE_URL","postgresql://postgres:postgres@db:5432/fertility_db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

def verify_date(date):
    try:
        parsed_date = datetime.strptime(date, "%Y-%m-%d")
        return parsed_date
    except (ValueError, TypeError):
        return None

class Sample(db.Model):
    __tablename__ = 'samples'
    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.String(20), nullable=False)
    collection_date = db.Column(db.String(30), nullable=False)
    sperm_count = db.Column(db.Integer, nullable=False)
    motility_percentage = db.Column(db.Float, nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "patient_id": self.patient_id,
            "collection_date": self.collection_date,
            "sperm_count": self.sperm_count,
            "motility_percentage": self.motility_percentage
        }
    
with app.app_context():
    db.create_all()

def require_api_key(view_function):
    @wraps(view_function)
    def decorated_function(*args, **kwargs):
        api_key = request.headers.get("X-API-Key")

        expected_key = os.getenv("API_KEY", "dev-secret-key-123")

        if not api_key or api_key != expected_key:
            return jsonify({"error":"Unauthorized","message":"Valid X-API"}), 401
        
        return view_function(*args, **kwargs)
    return decorated_function


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "healthy"}), 200

# Get samples

@app.route("/samples", methods=["GET"])
@require_api_key
def get_samples():
    query = Sample.query

    min_motility = request.args.get("min_motility")
    if min_motility:
        try:
            min_motility = float(min_motility)
            query = query.filter(Sample.motility_percentage >= min_motility)
        except (ValueError, TypeError):
            return jsonify({"error": "incorrect args past into route"}), 400
    patient_id = request.args.get("patient_id")
    if patient_id:
        query = query.filter(Sample.patient_id == patient_id)
        
    samples = query.all()

        
    return jsonify([samp.to_dict() for samp in samples]), 200

@app.route("/samples", methods=["POST"])
@require_api_key
def post_samples():
    
    
    if not request.is_json:
        return jsonify({"error": "must be in JSON format"}), 415
    
    data = request.get_json()

    required = ["patient_id", "collection_date", "sperm_count", "motility_percentage"]
    missing = [field for field in required if field not in data]

    if missing:
        return jsonify({"error": f"missing required fields {missing}"}), 400
    
    date = data["collection_date"]
    if not date:
        return jsonify({"error": "not a valid date, must be in YYYY-mm-dd format"}), 400
    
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
    
    sample = Sample(patient_id = data["patient_id"], collection_date = data["collection_date"], sperm_count = sperm, motility_percentage = motility)
    db.session.add(sample)
    db.session.commit()
    
    return jsonify(sample.to_dict()), 201


# Get samples by id
@app.route("/samples/<int:sample_id>", methods=["GET"])
@require_api_key
def find_sample(sample_id):
    sample = db.get_or_404(Sample, sample_id)
    return jsonify(sample.to_dict()), 200

# update samples (partial okay)
@app.route("/samples/<int:sample_id>", methods=["PUT"])
@require_api_key
def update_sample(sample_id):
    sample = db.get_or_404(Sample, sample_id)
   
    
    if not request.is_json:
        return jsonify({"error": "must be in json format"}), 415
    
    data = request.get_json()

    if "patient_id" in data:
        sample.patient_id = data["patient_id"]
    
    if "collection_date" in data:
        date = verify_date(data["collection_date"])
        if not date:
            return jsonify({"error": "not a valid date must be in YYYY-mm-dd format"}), 400
        sample.collection_date = data["collection_date"]
    
    if "sperm_count" in data:
        try:
            sperm = int(data["sperm_count"])

            sample.sperm_count = sperm
        except (ValueError, TypeError):
            return jsonify({"error": "sperm count must be an int"}), 400
    if "motility_percentage" in data:
        try:
            motility = float(data["motility_percentage"])

            if not (0.0 <= motility <= 100):
                return jsonify({"error": "motility must be between 0 and 100"}), 400
            sample.motility_percentage = motility
        except (ValueError, TypeError):
            return jsonify({"error": "motiltity must be a float"}), 400
        
    db.session.commit()
    return jsonify(sample.to_dict()), 200

@app.route("/samples/<int:sample_id>", methods=["DELETE"])
@require_api_key
def delete_sample(sample_id):
    sample = db.get_or_404(Sample, sample_id)
    db.session.delete(sample)
    db.session.commit()
    return jsonify({"message": f"sample of id {sample_id} successfully deleted"}), 200



if __name__ == '__main__':
    app.run(debug=True, host="0.0.0.0", port = 5000)
    

