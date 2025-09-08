from flask import Flask, request, jsonify
from flask_cors import CORS
from movie_shield import MovieShieldDetector

app = Flask(__name__)
CORS(app)  # Enable CORS for all routes

# Initialize the detector
detector = MovieShieldDetector()
detector.train()  # Train with sample data

@app.route('/analyze', methods=['POST'])
def analyze_text():
    data = request.json
    text = data.get('text', '')
    
    if not text:
        return jsonify({'error': 'No text provided'}), 400
    
    # Get sensitivity from request
    sensitivity = data.get('sensitivity', 'medium')
    
    # Analyze text
    result = detector.detect_spoilers(text)
    
    # Adjust confidence based on sensitivity
    if sensitivity == 'high':
        result.confidence *= 0.8  # Lower threshold for high sensitivity
    elif sensitivity == 'low':
        result.confidence *= 1.2  # Higher threshold for low sensitivity
    
    return jsonify({
        'is_spoiler': result.is_spoiler,
        'confidence': result.confidence,
        'spoiler_type': result.spoiler_type,
        'severity_score': result.severity_score,
        'detected_entities': result.detected_entities,
        'emotional_intensity': result.emotional_intensity,
        'temporal_position': result.temporal_position,
        'explanation': result.explanation
    })

if __name__ == '__main__':
    app.run(port=5000) 