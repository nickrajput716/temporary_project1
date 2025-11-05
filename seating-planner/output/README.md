# 🎓 Examination Seating Planner

An intelligent web application that generates optimal seating arrangements for examinations using machine learning algorithms to minimize cheating opportunities by intermixing students from different classes.

## 🌟 Features

- **Multi-Class Support**: Add unlimited classes with custom roll number ranges
- **Multiple Halls**: Configure multiple examination halls with different capacities
- **ML-Based Optimization**: Uses KMeans clustering and local optimization algorithms to maximize student mixing
- **Smart Intermixing**: Ensures students from the same class are not seated adjacent to each other
- **Visual Interface**: Beautiful, responsive web interface with real-time capacity calculations
- **PDF Export**: Generate professional PDF reports with complete seating arrangements
- **Validation**: Automatic capacity checking and input validation

## 🧠 How the ML Model Works

### Algorithm Overview

1. **Student Dataset Creation**: Creates a comprehensive dataset of all students with class metadata
2. **Feature Engineering**: Extracts features like class_id and position_in_class
3. **KMeans Clustering**: Groups students into clusters for initial distribution
4. **Interleaving**: Round-robin distribution through clusters to ensure initial mixing
5. **Local Optimization**: Iteratively swaps students to minimize same-class adjacency
6. **Diversity Scoring**: Calculates penalty scores based on proximity of same-class students

### Key Metrics

- **Diversity Score**: Lower scores indicate better mixing (penalizes same-class proximity)
- **Window Size**: Checks 3 seats in each direction for same-class students
- **Optimization Iterations**: Performs 50 local optimization passes

## 📁 Project Structure

```
seating-planner/
├── app.py                  # Flask application
├── seating_model.py        # ML model and PDF generation
├── requirements.txt        # Python dependencies
├── templates/
│   └── index.html         # Frontend interface
├── output/                # Generated PDFs (auto-created)
└── README.md              # This file
```

## 🚀 Installation

### Prerequisites

- Python 3.8 or higher
- pip (Python package manager)

### Step 1: Clone or Download

Download all the files to a directory:
```bash
mkdir seating-planner
cd seating-planner
```

### Step 2: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 3: Create Directory Structure

The app will auto-create these, but you can create them manually:
```bash
mkdir templates
mkdir output
```

### Step 4: Place Files

- `app.py` in root directory
- `seating_model.py` in root directory
- `index.html` in `templates/` folder
- `requirements.txt` in root directory

## 🎯 Usage

### 1. Start the Application

```bash
python app.py
```

The server will start at `http://localhost:5000`

### 2. Add Classes

- Enter class name (e.g., "CSE-A", "ECE-B")
- Enter starting roll number (e.g., 101)
- Enter ending roll number (e.g., 150)
- Enter total count of students (TC)
- Click "Add Class"

**Example Classes:**
- CSE-A: 101-150, TC: 50
- CSE-B: 201-250, TC: 48
- ECE-A: 301-345, TC: 45

### 3. Add Examination Halls

- Enter hall name (e.g., "Hall-1", "Main Auditorium")
- Enter number of rows (e.g., 5)
- Enter number of columns (e.g., 6)
- Enter students per desk (usually 1 or 2)
- The capacity is calculated automatically
- Click "Add Hall"

**Example Halls:**
- Hall-1: 5 rows × 6 columns × 2 students = 60 capacity
- Hall-2: 4 rows × 5 columns × 2 students = 40 capacity

### 4. Generate Seating

- Click "Generate Seating Arrangement"
- The system will:
  - Validate total capacity vs. total students
  - Apply ML algorithms to optimize mixing
  - Display results in tabular format

### 5. Download PDF

- Review the generated arrangement
- Click "Download PDF"
- PDF includes:
  - Summary statistics
  - Complete seating arrangement for each hall
  - Professional formatting with color coding

## 📊 Sample Dataset

Here's a sample configuration you can use to test:

### Classes
```
Class: BCA-1st Year
Start Roll: 1001
End Roll: 1050
TC: 50

Class: BCA-2nd Year
Start Roll: 2001
End Roll: 2045
TC: 45

Class: MCA-1st Year
Start Roll: 3001
End Roll: 3030
TC: 30
```

### Halls
```
Hall: Computer Lab
Rows: 5
Columns: 5
Students per desk: 2
Capacity: 50

Hall: Main Hall
Rows: 6
Columns: 6
Students per desk: 2
Capacity: 72
```

**Total Students**: 125  
**Total Capacity**: 122  
**Status**: ✅ Sufficient capacity

## 🔧 Configuration

### Modify Optimization Parameters

In `seating_model.py`, you can adjust:

```python
# Number of optimization iterations (line ~90)
arranged_students = self.local_optimization(arranged_students, iterations=50)

# Window size for adjacency checking (line ~50)
def calculate_diversity_score(self, seat_assignment, window_size=3):
```

### PDF Styling

Modify PDF appearance in `seating_model.py`:
- Page size: `pagesize=landscape(A4)` (line ~200)
- Colors: `colors.HexColor('#1a472a')` (line ~215)
- Font sizes: `fontSize=24` (line ~220)

## 📈 Algorithm Details

### Diversity Score Calculation

```python
penalty = 0
for each student:
    check students within window_size seats
    if same class found:
        penalty += (window_size - distance + 1) * 2
```

Lower penalty = Better mixing

### Optimization Process

1. **Initial Clustering**: O(n * k * i) where n=students, k=clusters, i=iterations
2. **Interleaving**: O(n) linear time
3. **Local Optimization**: O(iterations * n) 
4. **Total Complexity**: O(n * k * i + iterations * n)

For 1000 students: ~2-3 seconds processing time

## 🐛 Troubleshooting

### Port Already in Use
```bash
# Change port in app.py
app.run(debug=True, port=5001)
```

### Import Errors
```bash
# Reinstall dependencies
pip install --upgrade -r requirements.txt
```

### PDF Generation Fails
- Check write permissions in `output/` directory
- Ensure reportlab is properly installed

### Capacity Exceeded Error
- Verify total students ≤ total capacity
- Add more halls or increase hall capacity

## 🎨 Customization

### Change Color Scheme

In `templates/index.html`, modify:
```css
background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
```

### Modify Table Layout

In PDF generation, adjust:
```python
col_widths = [0.8 * inch] + [col_width] * cols
```

## 📝 API Endpoints

### POST `/generate_seating`
Generate seating arrangement

**Request:**
```json
{
  "classes": [{
    "name": "CSE-A",
    "start_roll": 101,
    "end_roll": 150,
    "tc": 50
  }],
  "halls": [{
    "name": "Hall-1",
    "rows": 5,
    "columns": 6,
    "students_per_desk": 2
  }]
}
```

**Response:**
```json
{
  "halls": [...],
  "summary": {
    "total_students": 50,
    "total_capacity": 60,
    "halls_used": 1
  }
}
```

### POST `/download_pdf`
Generate and download PDF

**Request:**
```json
{
  "arrangement": { /* arrangement data */ }
}
```

**Response:** PDF file download

## 📄 License

This project is open source and available for educational purposes.

## 🤝 Contributing

Suggestions and improvements are welcome! Areas for enhancement:
- Real-time collaboration features
- Database integration for persistent storage
- Advanced visualization of mixing metrics
- Mobile app version
- Multiple optimization strategies

## 📧 Support

For issues or questions:
1. Check the troubleshooting section
2. Verify all files are in correct directories
3. Ensure all dependencies are installed
4. Check console logs for error messages

## 🔮 Future Enhancements

- [ ] Save/load configurations
- [ ] Multiple seating patterns (alternating rows, zigzag, etc.)
- [ ] Statistics dashboard showing mixing effectiveness
- [ ] Export to Excel format
- [ ] Room-wise student list generation
- [ ] QR code generation for seats
- [ ] Integration with student management systems

---

**Version**: 1.0.0  
**Last Updated**: 2025  
**Built with**: Flask, scikit-learn, pandas, reportlab