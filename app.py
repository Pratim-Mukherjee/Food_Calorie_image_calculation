from flask import Flask, render_template, request, jsonify, send_from_directory
from werkzeug.utils import secure_filename
import os
import json
from datetime import datetime
from calorie_test_1 import analyze_meal_photo_gemini  # Import the function
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

# Setup directories
UPLOAD_FOLDER = 'static/uploads'
OUTPUT_FOLDER = 'static/outputs'

# Safely ensure folders exist
for folder in [UPLOAD_FOLDER, OUTPUT_FOLDER]:
    if not os.path.exists(folder):
        os.makedirs(folder)
    elif not os.path.isdir(folder):
        raise Exception(f"{folder} exists but is not a directory.")

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['OUTPUT_FOLDER'] = OUTPUT_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

@app.route('/')
def index():
    return render_template('food_calorie_analyser.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    print("Upload endpoint hit!")  # Debug log
    
    if 'image' not in request.files:
        print("No image in request files")  # Debug log
        return jsonify({'error': 'No image uploaded'}), 400

    image = request.files['image']
    if image.filename == '':
        print("No file selected")  # Debug log
        return jsonify({'error': 'No file selected'}), 400

    print(f"Processing file: {image.filename}")  # Debug log

    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = secure_filename(f"{timestamp}_{image.filename}")
    image_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    
    try:
        image.save(image_path)
        print(f"Image saved to: {image_path}")  # Debug log
    except Exception as e:
        print(f"Error saving image: {e}")  # Debug log
        return jsonify({'error': f'Failed to save image: {str(e)}'}), 500

    try:
        print("Starting analysis...")  # Debug log
        result = analyze_meal_photo_gemini(image_path)
        print(f"Analysis result: {result}")  # Debug log
        
        if 'error' in result:
            return jsonify({'error': result['error']}), 500
            
    except Exception as e:
        print(f"Analysis error: {e}")  # Debug log
        return jsonify({'error': f'Analysis failed: {str(e)}'}), 500

    # Save analysis to output file
    output_filename = f"{timestamp}_analysis.json"
    output_path = os.path.join(app.config['OUTPUT_FOLDER'], output_filename)

    try:
        with open(output_path, 'w') as f:
            json.dump(result, f, indent=4)
        print(f"Analysis saved to: {output_path}")  # Debug log
    except Exception as e:
        print(f"Error saving analysis: {e}")  # Debug log

    return jsonify({
        'timestamp': timestamp,
        'image_url': f"/static/uploads/{filename}",
        'output_url': f"/static/outputs/{output_filename}",
        'analysis': result
    })

# Serve static files
@app.route('/static/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

@app.route('/static/outputs/<filename>')
def output_file(filename):
    return send_from_directory(app.config['OUTPUT_FOLDER'], filename)

if __name__ == '__main__':
    print("Starting Flask app...")
    print(f"Upload folder: {UPLOAD_FOLDER}")
    print(f"Output folder: {OUTPUT_FOLDER}")
    app.run(debug=True, host='0.0.0.0', port=5001)