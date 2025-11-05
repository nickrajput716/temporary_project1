from flask import Flask, render_template, request, send_file, jsonify
from seating_model import SeatingPlanner
import json
import os

app = Flask(__name__)
planner = SeatingPlanner()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/generate_seating', methods=['POST'])
def generate_seating():
    try:
        data = request.json
        classes = data.get('classes', [])
        halls = data.get('halls', [])
        
        if not classes or not halls:
            return jsonify({'error': 'Please provide both classes and halls data'}), 400
        
        # Generate seating arrangement
        result = planner.generate_arrangement(classes, halls)
        
        if 'error' in result:
            return jsonify(result), 400
        
        return jsonify(result)
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/download_pdf', methods=['POST'])
def download_pdf():
    try:
        data = request.json
        arrangement = data.get('arrangement', {})
        
        if not arrangement:
            return jsonify({'error': 'No arrangement data provided'}), 400
        
        # Generate PDF
        pdf_path = planner.generate_pdf(arrangement)
        
        return send_file(
            pdf_path,
            as_attachment=True,
            download_name='seating_arrangement.pdf',
            mimetype='application/pdf'
        )
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    # Create necessary directories
    os.makedirs('static', exist_ok=True)
    os.makedirs('templates', exist_ok=True)
    os.makedirs('output', exist_ok=True)
    
    app.run(debug=True, port=5000)