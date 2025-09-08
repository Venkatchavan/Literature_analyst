"""
Flask Web Interface for Literary Analyst Agent
A traditional web application with REST API endpoints
"""

from flask import Flask, render_template, request, jsonify, send_file, flash, redirect, url_for, send_from_directory
import json
import os
import tempfile
from datetime import datetime
from pathlib import Path
import requests
import re
from collections import Counter
from werkzeug.utils import secure_filename
import io
import zipfile

app = Flask(__name__)
app.secret_key = 'literary_analyst_secret_key_2025'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
app.config['UPLOAD_FOLDER'] = 'uploads'

# Ensure upload folder exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

ALLOWED_EXTENSIONS = {'txt', 'md'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def check_ollama():
    """Check if Ollama is available."""
    try:
        response = requests.get("http://localhost:11434/api/tags", timeout=5)
        return response.status_code == 200
    except:
        return False

def calculate_reading_time(text: str, words: list) -> dict:
    """Calculate realistic reading time with multiple factors."""
    word_count = len(words)
    
    # Base reading speeds (words per minute)
    reading_speeds = {
        'slow': 200,      # Careful/studying reading
        'average': 250,   # Normal reading
        'fast': 300       # Speed reading
    }
    
    # Difficulty factors
    difficult_words = sum(1 for word in words if len(word) > 8)
    difficulty_ratio = difficult_words / word_count if word_count > 0 else 0
    
    # Sentence complexity (average words per sentence)
    sentences = [s for s in text.split('.') if s.strip()]
    avg_sentence_length = word_count / len(sentences) if sentences else 0
    
    # Adjust reading speed based on complexity
    base_speed = reading_speeds['average']
    
    # Reduce speed for difficult text
    if difficulty_ratio > 0.2:  # More than 20% long words
        base_speed *= 0.85
    if avg_sentence_length > 20:  # Long sentences
        base_speed *= 0.9
    
    # Calculate times for different reading speeds
    times = {}
    for speed_type, speed in reading_speeds.items():
        adjusted_speed = speed * (base_speed / reading_speeds['average'])
        minutes = word_count / adjusted_speed
        times[speed_type] = minutes
    
    # Primary reading time (average)
    primary_minutes = times['average']
    
    # Format the time nicely
    if primary_minutes < 1:
        time_str = f"{int(primary_minutes * 60)} sec"
        detailed_time = f"Less than 1 minute"
    elif primary_minutes < 60:
        mins = int(primary_minutes)
        secs = int((primary_minutes - mins) * 60)
        if secs > 0:
            time_str = f"{mins}m {secs}s"
        else:
            time_str = f"{mins}m"
        detailed_time = f"{mins} minute{'s' if mins != 1 else ''}"
        if secs > 0:
            detailed_time += f" and {secs} second{'s' if secs != 1 else ''}"
    else:
        hours = int(primary_minutes // 60)
        mins = int(primary_minutes % 60)
        time_str = f"{hours}h {mins}m"
        detailed_time = f"{hours} hour{'s' if hours != 1 else ''}"
        if mins > 0:
            detailed_time += f" and {mins} minute{'s' if mins != 1 else ''}"
    
    return {
        'time_str': time_str,
        'detailed_time': detailed_time,
        'minutes': round(primary_minutes, 1),
        'reading_speeds': {
            'slow': {
                'minutes': round(times['slow'], 1),
                'formatted': format_time(times['slow'])
            },
            'average': {
                'minutes': round(times['average'], 1),
                'formatted': format_time(times['average'])
            },
            'fast': {
                'minutes': round(times['fast'], 1),
                'formatted': format_time(times['fast'])
            }
        },
        'complexity': {
            'difficulty_ratio': round(difficulty_ratio, 2),
            'avg_sentence_length': round(avg_sentence_length, 1),
            'level': get_difficulty_level(difficulty_ratio, avg_sentence_length)
        }
    }

def format_time(minutes: float) -> str:
    """Format time duration into human-readable string."""
    if minutes < 1:
        return f"{int(minutes * 60)}s"
    elif minutes < 60:
        mins = int(minutes)
        secs = int((minutes - mins) * 60)
        if secs > 0:
            return f"{mins}m {secs}s"
        else:
            return f"{mins}m"
    else:
        hours = int(minutes // 60)
        mins = int(minutes % 60)
        if mins > 0:
            return f"{hours}h {mins}m"
        else:
            return f"{hours}h"

def get_difficulty_level(difficulty_ratio: float, avg_sentence_length: float) -> str:
    """Determine text difficulty level."""
    if difficulty_ratio > 0.25 or avg_sentence_length > 25:
        return "Advanced"
    elif difficulty_ratio > 0.15 or avg_sentence_length > 18:
        return "Intermediate"
    else:
        return "Beginner"
def simple_analysis(text: str) -> dict:
    """Perform simple keyword-based analysis."""
    
    # Basic text statistics
    words = text.split()
    sentences = text.split('.')
    paragraphs = text.split('\n\n')
    
    # Calculate advanced reading time
    reading_time_data = calculate_reading_time(text, words)
    
    stats = {
        'words': len(words),
        'sentences': len(sentences),
        'paragraphs': len(paragraphs),
        'characters': len(text),
        'reading_time': reading_time_data['minutes'],
        'reading_time_formatted': reading_time_data['time_str'],
        'reading_time_detailed': reading_time_data['detailed_time'],
        'reading_speeds': reading_time_data['reading_speeds'],
        'text_complexity': reading_time_data['complexity']
    }
    
    # Word frequency
    word_counts = Counter(word.lower().strip('.,!?";()[]') for word in words if len(word) > 3)
    most_common = word_counts.most_common(10)
    
    # Theme analysis based on keywords
    themes = {
        'isolation': ['alone', 'lonely', 'solitude', 'isolated', 'abandoned', 'exile', 'outcast', 'withdrawn'],
        'love': ['love', 'heart', 'romantic', 'passion', 'affection', 'beloved', 'romance', 'tender'],
        'death': ['death', 'died', 'grave', 'funeral', 'mortality', 'corpse', 'cemetery', 'mourning'],
        'nature': ['forest', 'tree', 'river', 'mountain', 'sky', 'earth', 'wind', 'rain', 'sun'],
        'conflict': ['war', 'battle', 'fight', 'struggle', 'conflict', 'enemy', 'violence', 'combat'],
        'family': ['mother', 'father', 'brother', 'sister', 'family', 'parent', 'child', 'relative'],
        'society': ['society', 'community', 'social', 'class', 'culture', 'tradition', 'custom'],
        'time': ['time', 'past', 'future', 'memory', 'yesterday', 'tomorrow', 'ancient', 'modern']
    }
    
    text_lower = text.lower()
    theme_scores = {}
    
    for theme, keywords in themes.items():
        score = sum(text_lower.count(keyword) for keyword in keywords)
        if score > 0:
            theme_scores[theme] = score
    
    # Character analysis (simple name detection)
    potential_names = re.findall(r'\b[A-Z][a-z]+\b', text)
    name_counts = Counter(potential_names)
    frequent_names = [name for name, count in name_counts.items() if count >= 3]
    
    return {
        'stats': stats,
        'word_frequency': most_common,
        'themes': theme_scores,
        'characters': frequent_names,
        'analysis_date': datetime.now().isoformat(),
        'analysis_mode': 'simple'
    }

def ai_analysis(text_content: str, query: str) -> dict:
    """Perform AI-powered analysis using Ollama."""
    try:
        prompt = f"""
        Literary Analysis Task: {query}
        
        Text to analyze:
        {text_content[:4000]}  # Limit for processing
        
        Please provide a detailed literary analysis addressing the query above.
        Focus on themes, character development, literary devices, and symbolic meaning.
        """
        
        response = requests.post(
            "http://localhost:11434/api/generate",
            json={
                "model": "llama3.1:8b-instruct-q3_K_M",
                "prompt": prompt,
                "stream": False
            },
            timeout=120
        )
        
        if response.status_code == 200:
            result = response.json()
            return {
                "success": True, 
                "analysis": result.get("response", ""),
                "analysis_date": datetime.now().isoformat(),
                "analysis_mode": "ai",
                "query": query
            }
        else:
            return {"success": False, "error": f"HTTP {response.status_code}"}
            
    except Exception as e:
        return {"success": False, "error": str(e)}

@app.route('/')
def index():
    """Main page."""
    ai_available = check_ollama()
    return render_template('index.html', ai_available=ai_available)

@app.route('/api/status')
def api_status():
    """API status endpoint."""
    return jsonify({
        'status': 'online',
        'ai_available': check_ollama(),
        'timestamp': datetime.now().isoformat()
    })

@app.route('/upload', methods=['POST'])
def upload_file():
    """Handle file upload."""
    if 'file' not in request.files:
        flash('No file selected')
        return redirect(request.url)
    
    file = request.files['file']
    
    if file.filename == '':
        flash('No file selected')
        return redirect(request.url)
    
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        # Read and analyze the file
        with open(filepath, 'r', encoding='utf-8') as f:
            text_content = f.read()
        
        analysis_mode = request.form.get('analysis_mode', 'simple')
        query = request.form.get('query', 'Perform a general literary analysis')
        
        if analysis_mode == 'ai' and check_ollama():
            result = ai_analysis(text_content, query)
            if not result.get('success', False):
                # Fallback to simple analysis
                result = simple_analysis(text_content)
        else:
            result = simple_analysis(text_content)
        
        result['filename'] = filename
        result['file_size'] = len(text_content)
        
        # Clean up uploaded file
        os.remove(filepath)
        
        return render_template('results.html', 
                             result=result, 
                             filename=filename,
                             text_preview=text_content[:500] + ('...' if len(text_content) > 500 else ''))
    
    flash('Invalid file type. Please upload .txt or .md files only.')
    return redirect(url_for('index'))

@app.route('/analyze', methods=['POST'])
def analyze_text():
    """Analyze text from form input."""
    text_content = request.form.get('text_content', '').strip()
    
    if not text_content:
        flash('Please provide text to analyze')
        return redirect(url_for('index'))
    
    analysis_mode = request.form.get('analysis_mode', 'simple')
    query = request.form.get('query', 'Perform a general literary analysis')
    
    if analysis_mode == 'ai' and check_ollama():
        result = ai_analysis(text_content, query)
        if not result.get('success', False):
            # Fallback to simple analysis
            result = simple_analysis(text_content)
    else:
        result = simple_analysis(text_content)
    
    result['filename'] = 'pasted_text.txt'
    result['file_size'] = len(text_content)
    
    return render_template('results.html', 
                         result=result, 
                         filename='Pasted Text',
                         text_preview=text_content[:500] + ('...' if len(text_content) > 500 else ''))

@app.route('/api/analyze', methods=['POST'])
def api_analyze():
    """API endpoint for text analysis."""
    data = request.get_json()
    
    if not data or 'text' not in data:
        return jsonify({'error': 'No text provided'}), 400
    
    text_content = data['text']
    analysis_mode = data.get('mode', 'simple')
    query = data.get('query', 'Perform a general literary analysis')
    
    if analysis_mode == 'ai' and check_ollama():
        result = ai_analysis(text_content, query)
        if not result.get('success', False):
            result = simple_analysis(text_content)
    else:
        result = simple_analysis(text_content)
    
    return jsonify(result)

@app.route('/download/<format>')
def download_results(format):
    """Download analysis results."""
    # This would typically get results from session or database
    # For demo purposes, we'll create sample data
    sample_result = {
        'filename': 'sample_analysis.txt',
        'analysis_date': datetime.now().isoformat(),
        'stats': {
            'words': 1000,
            'sentences': 50,
            'paragraphs': 10,
            'characters': 5000,
            'reading_time': 4.2,
            'reading_time_formatted': '4m 12s',
            'reading_time_detailed': '4 minutes and 12 seconds'
        },
        'themes': {
            'isolation': 5,
            'love': 3,
            'nature': 2
        },
        'characters': ['Alice', 'Bob', 'Charlie'],
        'word_frequency': [('the', 50), ('and', 30), ('of', 25)]
    }
    
    if format == 'json':
        output = io.StringIO()
        json.dump(sample_result, output, indent=2)
        output.seek(0)
        
        return send_file(
            io.BytesIO(output.getvalue().encode()),
            mimetype='application/json',
            as_attachment=True,
            download_name=f'analysis_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json'
        )
    
    elif format == 'txt':
        report = f"""
LITERARY ANALYSIS REPORT
========================
File: {sample_result['filename']}
Analysis Date: {sample_result['analysis_date']}

TEXT STATISTICS:
- Words: {sample_result['stats']['words']:,}
- Sentences: {sample_result['stats']['sentences']:,}
- Paragraphs: {sample_result['stats']['paragraphs']:,}
- Characters: {sample_result['stats']['characters']:,}
- Reading Time: {sample_result['stats']['reading_time_detailed'] if 'reading_time_detailed' in sample_result['stats'] else str(sample_result['stats']['reading_time']) + ' minutes'}

THEMES DETECTED:
{chr(10).join([f"- {theme.title()}: {count} mentions" for theme, count in sample_result['themes'].items()])}

CHARACTERS:
{chr(10).join([f"- {char}" for char in sample_result['characters']])}

TOP WORDS:
{chr(10).join([f"- {word}: {count}" for word, count in sample_result['word_frequency'][:10]])}
"""
        
        return send_file(
            io.BytesIO(report.encode()),
            mimetype='text/plain',
            as_attachment=True,
            download_name=f'report_{datetime.now().strftime("%Y%m%d_%H%M%S")}.txt'
        )
    
    return jsonify({'error': 'Invalid format'}), 400

@app.route('/sample')
def use_sample():
    """Use sample book for analysis."""
    sample_path = Path("sample_book.txt")
    
    if not sample_path.exists():
        flash('Sample book not found. Please upload a file.')
        return redirect(url_for('index'))
    
    with open(sample_path, 'r', encoding='utf-8') as f:
        text_content = f.read()
    
    result = simple_analysis(text_content)
    result['filename'] = 'sample_book.txt'
    result['file_size'] = len(text_content)
    
    return render_template('results.html', 
                         result=result, 
                         filename='Sample Book',
                         text_preview=text_content[:500] + ('...' if len(text_content) > 500 else ''))

@app.errorhandler(413)
def too_large(e):
    flash('File too large. Maximum size is 16MB.')
    return redirect(url_for('index'))

# PWA Support Routes
@app.route('/manifest.json')
def manifest():
    return send_from_directory('static', 'manifest.json')

@app.route('/sw.js')
def service_worker():
    return send_from_directory('static', 'sw.js')

@app.route('/favicon.ico')
def favicon():
    return send_from_directory('static', 'favicon.ico')

# Additional API Routes
@app.route('/api/health')
def health_check():
    """Health check endpoint for monitoring."""
    return jsonify({
        'status': 'healthy',
        'version': '2.0.0',
        'features': {
            'ai_analysis': check_ollama(),
            'file_upload': True,
            'text_analysis': True,
            'export': True
        },
        'timestamp': datetime.now().isoformat()
    })

@app.route('/api/capabilities')
def api_capabilities():
    """API capabilities endpoint."""
    return jsonify({
        'endpoints': [
            {'path': '/api/analyze', 'method': 'POST', 'description': 'Analyze text content'},
            {'path': '/api/status', 'method': 'GET', 'description': 'System status'},
            {'path': '/api/health', 'method': 'GET', 'description': 'Health check'},
            {'path': '/upload', 'method': 'POST', 'description': 'File upload'},
            {'path': '/download/<format>', 'method': 'GET', 'description': 'Download results'}
        ],
        'supported_formats': ['txt', 'md'],
        'analysis_modes': ['simple', 'ai'],
        'export_formats': ['json', 'txt']
    })

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
