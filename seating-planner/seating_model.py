import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
import random
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, PageBreak, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from datetime import datetime
import os

class SeatingPlanner:
    def __init__(self):
        self.scaler = StandardScaler()
        
    def create_student_dataset(self, classes):
        """Create a dataset of all students with their class information, excluding TC students"""
        students = []
        
        for cls in classes:
            class_name = cls['name']
            start_roll = int(cls['start_roll'])
            end_roll = int(cls['end_roll'])
            tc_students = cls.get('tc', '').strip()
            
            # Parse TC (Transfer/Left) students
            tc_list = []
            if tc_students:
                tc_list = [int(x.strip()) for x in tc_students.split(',') if x.strip().isdigit()]
            
            # Generate student records, excluding TC students
            position = 0
            for roll_no in range(start_roll, end_roll + 1):
                if roll_no not in tc_list:
                    students.append({
                        'roll_no': roll_no,
                        'class_name': class_name,
                        'class_id': hash(class_name) % 1000,
                        'position_in_class': position
                    })
                    position += 1
        
        return pd.DataFrame(students)
    
    def calculate_diversity_score(self, seat_assignment, window_size=3):
        """Calculate how well students are mixed (lower score = better mixing)"""
        if len(seat_assignment) < 2:
            return 0
        
        penalty = 0
        for i in range(len(seat_assignment)):
            current_class = seat_assignment[i]['class_name']
            
            # Check surrounding seats
            for j in range(max(0, i - window_size), min(len(seat_assignment), i + window_size + 1)):
                if i != j and seat_assignment[j]['class_name'] == current_class:
                    distance = abs(i - j)
                    penalty += (window_size - distance + 1) * 2
        
        return penalty
    
    def check_row_constraint(self, row_students):
        """Check if any two students from same class are in the same row"""
        class_counts = {}
        for student in row_students:
            if student:
                class_name = student['class_name']
                class_counts[class_name] = class_counts.get(class_name, 0) + 1
                if class_counts[class_name] > 1:
                    return False
        return True
    
    def optimize_seating(self, students_df, hall_capacity):
        """Use ML-inspired approach to optimize student mixing"""
        if len(students_df) == 0:
            return []
        
        # Create features for clustering
        features = students_df[['class_id', 'position_in_class']].values
        
        # Normalize features
        if len(features) > 1:
            features_scaled = self.scaler.fit_transform(features)
        else:
            features_scaled = features
        
        # Use KMeans to group students for initial distribution
        n_clusters = min(len(students_df), max(3, len(students_df) // 10))
        if len(students_df) > 1:
            kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
            students_df['cluster'] = kmeans.fit_predict(features_scaled)
        else:
            students_df['cluster'] = 0
        
        # Create initial arrangement by interleaving clusters
        arranged_students = []
        clusters = students_df.groupby('cluster')
        
        # Round-robin through clusters
        cluster_lists = {k: list(v.to_dict('records')) for k, v in clusters}
        
        while any(cluster_lists.values()):
            for cluster_id in sorted(cluster_lists.keys()):
                if cluster_lists[cluster_id]:
                    arranged_students.append(cluster_lists[cluster_id].pop(0))
        
        # Apply local optimization (swap students to reduce adjacency)
        arranged_students = self.local_optimization(arranged_students, iterations=50)
        
        return arranged_students[:hall_capacity]
    
    def local_optimization(self, arrangement, iterations=50):
        """Perform local search to improve mixing"""
        best_arrangement = arrangement.copy()
        best_score = self.calculate_diversity_score(best_arrangement)
        
        for _ in range(iterations):
            # Try random swaps
            i, j = random.sample(range(len(arrangement)), 2)
            arrangement[i], arrangement[j] = arrangement[j], arrangement[i]
            
            new_score = self.calculate_diversity_score(arrangement)
            
            if new_score < best_score:
                best_score = new_score
                best_arrangement = arrangement.copy()
            else:
                # Revert swap
                arrangement[i], arrangement[j] = arrangement[j], arrangement[i]
        
        return best_arrangement
    
    def arrange_with_row_constraint(self, students, rows, columns, students_per_desk):
        """Arrange students ensuring no same class in the same row"""
        total_seats = rows * columns * students_per_desk
        seating_grid = [[[] for _ in range(columns)] for _ in range(rows)]
        
        # Group students by class
        class_groups = {}
        for student in students:
            class_name = student['class_name']
            if class_name not in class_groups:
                class_groups[class_name] = []
            class_groups[class_name].append(student)
        
        # Shuffle each class group
        for class_name in class_groups:
            random.shuffle(class_groups[class_name])
        
        # Create a pool of students organized by class
        class_names = list(class_groups.keys())
        class_indices = {name: 0 for name in class_names}
        
        student_idx = 0
        max_attempts = 1000
        
        for row in range(rows):
            used_classes_in_row = set()
            
            for col in range(columns):
                for seat in range(students_per_desk):
                    if student_idx >= len(students):
                        seating_grid[row][col].append(None)
                        continue
                    
                    # Find a student from a class not yet used in this row
                    placed = False
                    attempts = 0
                    
                    # Try to find a class not used in this row
                    available_classes = [c for c in class_names if c not in used_classes_in_row]
                    
                    if not available_classes:
                        # If all classes used in row, use any available student
                        available_classes = class_names
                    
                    # Shuffle to randomize selection
                    random.shuffle(available_classes)
                    
                    for class_name in available_classes:
                        if class_indices[class_name] < len(class_groups[class_name]):
                            student = class_groups[class_name][class_indices[class_name]]
                            seating_grid[row][col].append(student)
                            used_classes_in_row.add(class_name)
                            class_indices[class_name] += 1
                            student_idx += 1
                            placed = True
                            break
                        attempts += 1
                        if attempts > max_attempts:
                            break
                    
                    if not placed:
                        seating_grid[row][col].append(None)
        
        return seating_grid
    
    def generate_arrangement(self, classes, halls):
        """Generate the complete seating arrangement"""
        # Create student dataset
        students_df = self.create_student_dataset(classes)
        
        total_students = len(students_df)
        total_capacity = sum(int(h['rows']) * int(h['columns']) * int(h['students_per_desk']) 
                           for h in halls)
        
        if total_students > total_capacity:
            return {
                'error': f'Not enough capacity! Students: {total_students}, Capacity: {total_capacity}'
            }
        
        # Shuffle students for initial randomization
        students_df = students_df.sample(frac=1, random_state=42).reset_index(drop=True)
        
        result = {
            'halls': [],
            'summary': {
                'total_students': total_students,
                'total_capacity': total_capacity,
                'halls_used': len(halls)
            }
        }
        
        student_pool = students_df.to_dict('records')
        
        for hall in halls:
            hall_name = hall['name']
            rows = int(hall['rows'])
            columns = int(hall['columns'])
            students_per_desk = int(hall['students_per_desk'])
            hall_capacity = rows * columns * students_per_desk
            
            if not student_pool:
                break
            
            # Get students for this hall
            hall_students_count = min(len(student_pool), hall_capacity)
            hall_students = student_pool[:hall_students_count]
            
            # Arrange with row constraint
            seating_grid = self.arrange_with_row_constraint(
                hall_students, rows, columns, students_per_desk
            )
            
            # Remove assigned students from pool
            student_pool = student_pool[hall_students_count:]
            
            # Count occupied seats
            occupied = sum(1 for row in seating_grid for desk in row for student in desk if student)
            
            result['halls'].append({
                'name': hall_name,
                'rows': rows,
                'columns': columns,
                'students_per_desk': students_per_desk,
                'capacity': hall_capacity,
                'occupied': occupied,
                'seating': seating_grid
            })
        
        return result
    
    def generate_pdf(self, arrangement):
        """Generate PDF of seating arrangement"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        pdf_path = f"output/seating_arrangement_{timestamp}.pdf"
        
        doc = SimpleDocTemplate(pdf_path, pagesize=landscape(A4),
                              rightMargin=30, leftMargin=30,
                              topMargin=30, bottomMargin=30)
        
        elements = []
        styles = getSampleStyleSheet()
        
        # Title style
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#1a472a'),
            spaceAfter=30,
            alignment=1
        )
        
        # Add main title
        elements.append(Paragraph("Examination Seating Arrangement", title_style))
        elements.append(Spacer(1, 0.3 * inch))
        
        # Summary
        summary = arrangement.get('summary', {})
        summary_data = [
            ['Total Students:', str(summary.get('total_students', 0))],
            ['Total Capacity:', str(summary.get('total_capacity', 0))],
            ['Halls Used:', str(summary.get('halls_used', 0))],
            ['Generated:', datetime.now().strftime("%Y-%m-%d %H:%M:%S")]
        ]
        
        summary_table = Table(summary_data, colWidths=[2*inch, 2*inch])
        summary_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#f0f0f0')),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('GRID', (0, 0), (-1, -1), 1, colors.grey),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ]))
        
        elements.append(summary_table)
        elements.append(Spacer(1, 0.5 * inch))
        
        # Generate tables for each hall
        for hall in arrangement.get('halls', []):
            # Hall title
            hall_title = Paragraph(f"<b>{hall['name']}</b> (Capacity: {hall['capacity']}, Occupied: {hall['occupied']})",
                                  styles['Heading2'])
            elements.append(hall_title)
            elements.append(Spacer(1, 0.2 * inch))
            
            # Create seating table
            seating = hall['seating']
            rows = len(seating)
            cols = len(seating[0]) if rows > 0 else 0
            
            # Prepare table data
            table_data = [[''] + [f'Col {i+1}' for i in range(cols)]]
            
            for row_idx, row in enumerate(seating):
                row_label = f'Row {row_idx + 1}'
                row_cells = [row_label]
                
                for desk in row:
                    cell_content = []
                    for student in desk:
                        if student:
                            cell_content.append(f"{student['roll_no']}\n({student['class_name']})")
                        else:
                            cell_content.append("Empty")
                    row_cells.append('\n'.join(cell_content))
                
                table_data.append(row_cells)
            
            # Calculate column widths
            available_width = 10 * inch
            col_width = available_width / (cols + 1)
            col_widths = [0.8 * inch] + [col_width] * cols
            
            seating_table = Table(table_data, colWidths=col_widths)
            
            # Style the table
            table_style = [
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1a472a')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (0, -1), colors.HexColor('#e0e0e0')),
                ('FONTNAME', (0, 1), (0, -1), 'Helvetica-Bold'),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
                ('FONTSIZE', (1, 1), (-1, -1), 8),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ]
            
            # Alternate row colors
            for i in range(1, len(table_data)):
                if i % 2 == 0:
                    table_style.append(('BACKGROUND', (1, i), (-1, i), colors.HexColor('#f9f9f9')))
            
            seating_table.setStyle(TableStyle(table_style))
            
            elements.append(seating_table)
            elements.append(PageBreak())
        
        # Build PDF
        doc.build(elements)
        
        return pdf_path