from flask import Flask, render_template, request, jsonify
from movie_shield import MovieShieldDetector

app = Flask(__name__)
detector = MovieShieldDetector()

# Train the model when the app starts
detector.train()

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/check_spoiler', methods=['POST'])
def check_spoiler():
    text = request.json.get('text', '')
    if not text:
        return jsonify({'error': 'No text provided'}), 400
    
    result = detector.detect_spoilers(text)
    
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
    app.run(debug=True) 