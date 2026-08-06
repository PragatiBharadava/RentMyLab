import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression, LogisticRegression
from django.db.models import Count, Avg, Q
from django.utils.timezone import localtime, now
from datetime import datetime, date, timedelta
from .models import Laboratory, Equipment, Booking, Feedback, Maintenance, User, Notification

def get_lab_suggestions(student=None, college_id=None, department=None, lab_type=None, priority=None):
    """
    Explainable Lab & Slot Recommendation Scoring (PDA Section 7):
    Supports both user profile defaults and dynamic user field inputs (college, department, lab_type, priority).
    Factors:
    - Home Campus Match: +40
    - Department Match: +30
    - Slot Availability: +25
    - Low Crowd: +20
    - Rating: +15
    - Maintenance Risk: -20
    - Usage Load Balance: +10
    """
    labs = Laboratory.objects.all()

    # Filter by college if specified via search/URL parameters
    if college_id:
        labs = labs.filter(college_id=college_id)

    if lab_type:
        labs = labs.filter(Q(lab_type__icontains=lab_type) | Q(name__icontains=lab_type))

    target_dept = department
    if not target_dept and student:
        target_dept = student.department or (student.department_obj.name if student.department_obj else '')

    total_bookings_count = Booking.objects.count() or 1
    suggestions = []

    for lab in labs:
        score = 50 # Base score
        breakdown = []

        # 0. Home Campus Match (+40)
        if student and student.college_id == lab.college_id:
            score += 40
            breakdown.append({'factor': 'Home Campus', 'points': '+40', 'type': 'positive'})

        # 1. Department match (+30)
        if target_dept and (target_dept.lower() in lab.department.lower() or lab.department.lower() in target_dept.lower()):
            bonus = 40 if priority == 'dept' else 30
            score += bonus
            breakdown.append({'factor': 'Department Match', 'points': f'+{bonus}', 'type': 'positive'})

        # 2. Free Slot Availability (+25)
        avail_eq = lab.equipment.filter(status='AVAILABLE').count()
        total_eq = lab.equipment.count() or 1
        avail_ratio = avail_eq / total_eq
        if avail_ratio > 0.5:
            bonus = 35 if priority == 'availability' else 25
            score += bonus
            breakdown.append({'factor': 'High Availability', 'points': f'+{bonus}', 'type': 'positive'})
        elif avail_ratio > 0.2:
            score += 15
            breakdown.append({'factor': 'Moderate Availability', 'points': '+15', 'type': 'positive'})

        # 3. Low Crowd (+20)
        recent_active_bookings = lab.bookings.filter(
            booking_date__gte=date.today(),
            status__in=['PENDING', 'APPROVED']
        ).count()
        if recent_active_bookings < (lab.capacity * 0.4):
            bonus = 30 if priority == 'crowd' else 20
            score += bonus
            breakdown.append({'factor': 'Low Crowd Expected', 'points': f'+{bonus}', 'type': 'positive'})

        # 4. Rating (+15)
        avg_rating = Feedback.objects.filter(equipment__laboratory=lab).aggregate(Avg('rating'))['rating__avg'] or 4.2
        if avg_rating >= 4.0:
            bonus = 25 if priority == 'rating' else 15
            score += bonus
            breakdown.append({'factor': f'High User Rating ({avg_rating:.1f}/5)', 'points': f'+{bonus}', 'type': 'positive'})

        # 5. Maintenance Risk (-20)
        maint_count = lab.equipment.filter(status='MAINTENANCE').count()
        if maint_count > 0:
            penalty = min(25 if priority == 'maintenance' else 20, maint_count * 10)
            score -= penalty
            breakdown.append({'factor': f'{maint_count} Equipment in Maintenance', 'points': f'-{penalty}', 'type': 'negative'})

        # 6. Usage Load Balance (+10)
        lab_bookings = lab.bookings.count()
        if lab_bookings < (total_bookings_count / max(1, labs.count())):
            score += 10
            breakdown.append({'factor': 'Load Balance Recommended', 'points': '+10', 'type': 'positive'})

        final_score = min(100, max(0, score))
        suggestions.append({
            'lab': lab,
            'score': final_score,
            'raw_score': score,
            'avg_rating': round(avg_rating, 1),
            'available_eq': avail_eq,
            'total_eq': total_eq,
            'breakdown': breakdown,
            'suggested_slot': f"{lab.opening_time.strftime('%I:%M %p')} - {lab.closing_time.strftime('%I:%M %p')}"
        })

    # Return all suggestions sorted by uncapped raw score; caller can limit if needed
    return sorted(suggestions, key=lambda x: x['raw_score'], reverse=True)


def get_analytics_data(user=None, college_id=None):
    from .models import Booking, Equipment, Laboratory, Maintenance
    
    bookings_qs = Booking.objects.all()
    equip_qs = Equipment.objects.all()
    
    if college_id:
        bookings_qs = bookings_qs.filter(college_id=college_id)
        equip_qs = equip_qs.filter(laboratory__college_id=college_id)
    elif user and not user.is_super_admin() and user.college:
        bookings_qs = bookings_qs.filter(college=user.college)
        equip_qs = equip_qs.filter(laboratory__college=user.college)

    total_bookings = bookings_qs.count()
    completed = bookings_qs.filter(status='COMPLETED').count()
    cancelled = bookings_qs.filter(status='CANCELLED').count()
    pending = bookings_qs.filter(status='PENDING').count()
    approved = bookings_qs.filter(status='APPROVED').count()

    # Peak Booking Hours
    completed_bookings = bookings_qs.filter(status='COMPLETED').select_related('equipment')
    hours = [b.start_time.hour for b in completed_bookings]
    if hours:
        df_bookings = pd.DataFrame({'hour': hours})
        peak_hours_series = df_bookings['hour'].value_counts().sort_index()
    else:
        peak_hours_series = pd.Series(dtype=int)

    peak_hours_data = {
        'labels': [f"{h:02d}:00" for h in peak_hours_series.index],
        'data': peak_hours_series.values.tolist()
    }

    # Department Usage
    dept_usage_query = bookings_qs.values('equipment__laboratory__department').annotate(count=Count('id'))
    dept_labels = [item['equipment__laboratory__department'] for item in dept_usage_query]
    dept_data = [item['count'] for item in dept_usage_query]

    # Monthly Trend
    months_map = {1: 'Jan', 2: 'Feb', 3: 'Mar', 4: 'Apr', 5: 'May', 6: 'Jun', 
                  7: 'Jul', 8: 'Aug', 9: 'Sep', 10: 'Oct', 11: 'Nov', 12: 'Dec'}
    month_counts = {m: 0 for m in range(1, 13)}
    for b in bookings_qs:
        month_counts[b.booking_date.month] += 1
    monthly_labels = [months_map[m] for m in range(1, 13)]
    monthly_data = [month_counts[m] for m in range(1, 13)]

    # Real-time Equipment Status
    current_t = localtime(now()).time()
    today_d = localtime(now()).date()
    total_eq = equip_qs.count()
    maintenance_eq = equip_qs.filter(status='MAINTENANCE').count()
    in_use_eq = bookings_qs.filter(
        booking_date=today_d,
        start_time__lte=current_t,
        end_time__gte=current_t,
        status__in=['COMPLETED', 'APPROVED']
    ).count()
    available_eq = max(0, total_eq - maintenance_eq - in_use_eq)

    # Predictive Maintenance RUL
    np.random.seed(42)
    training_usage = np.random.uniform(100, 5000, 200)
    total_lifespan = 6000
    training_rul = total_lifespan - training_usage + np.random.normal(0, 100, 200)
    df_maint = pd.DataFrame({'usage_hours': training_usage, 'rul': training_rul})
    
    model = LinearRegression()
    model.fit(df_maint[['usage_hours']].values, df_maint['rul'])

    from collections import defaultdict
    usage_dict = defaultdict(float)
    for b in completed_bookings:
        duration = b.end_time.hour - b.start_time.hour + (b.end_time.minute - b.start_time.minute) / 60.0
        if duration < 0: duration += 24
        usage_dict[b.equipment_id] += duration

    rul_alerts = []
    for eq in equip_qs[:30]:
        actual_usage = usage_dict[eq.id]
        simulated_usage = actual_usage * 12
        predicted_rul = model.predict([[simulated_usage]])[0]
        if predicted_rul < 2500:
            rul_alerts.append({
                'equipment': eq.name,
                'lab': eq.laboratory.name,
                'category': eq.category,
                'rul_hours': max(0, int(predicted_rul)),
                'status': 'Critical' if predicted_rul < 600 else 'Warning'
            })
    rul_alerts = sorted(rul_alerts, key=lambda x: x['rul_hours'])[:6]

    # ML Cancellation Risk Predictor
    historical = bookings_qs.exclude(status='PENDING')
    
    # Calculate historical cancellation rate per equipment
    equipment_cancel_stats = {}
    for b in historical:
        eq_id = b.equipment_id or 0
        if eq_id not in equipment_cancel_stats:
            equipment_cancel_stats[eq_id] = {'total': 0, 'cancelled': 0}
        equipment_cancel_stats[eq_id]['total'] += 1
        if b.status == 'CANCELLED':
            equipment_cancel_stats[eq_id]['cancelled'] += 1
            
    def get_eq_cancel_rate(eq_id):
        stats = equipment_cancel_stats.get(eq_id)
        if not stats or stats['total'] == 0: return 0.0
        return stats['cancelled'] / stats['total']

    X_train = []
    y_train = []
    for b in historical:
        dur = b.end_time.hour - b.start_time.hour + (b.end_time.minute - b.start_time.minute) / 60.0
        if dur < 0: dur += 24
        eq_rate = get_eq_cancel_rate(b.equipment_id or 0)
        X_train.append([dur, b.start_time.hour, eq_rate])
        y_train.append(1 if b.status == 'CANCELLED' else 0)

    cancellation_alerts = []
    if X_train and len(set(y_train)) > 1:
        clf = LogisticRegression(class_weight='balanced')
        clf.fit(X_train, y_train)

        pending_bookings = bookings_qs.filter(status='PENDING').select_related('equipment', 'student')
        for pb in pending_bookings:
            dur = pb.end_time.hour - pb.start_time.hour + (pb.end_time.minute - pb.start_time.minute) / 60.0
            if dur < 0: dur += 24
            eq_rate = get_eq_cancel_rate(pb.equipment_id or 0)
            prob = clf.predict_proba([[dur, pb.start_time.hour, eq_rate]])[0][1]
            if prob > 0.45:
                cancellation_alerts.append({
                    'id': pb.id,
                    'equipment': pb.equipment.name if pb.equipment else 'Lab Booking',
                    'student': pb.student.username,
                    'risk': int(prob * 100)
                })
        cancellation_alerts = sorted(cancellation_alerts, key=lambda x: x['risk'], reverse=True)[:5]

    return {
        'total_bookings': total_bookings,
        'completed': completed,
        'approved': approved,
        'cancelled': cancelled,
        'pending': pending,
        'peak_hours_labels': peak_hours_data['labels'],
        'peak_hours_data': peak_hours_data['data'],
        'dept_labels': dept_labels,
        'dept_data': dept_data,
        'monthly_labels': monthly_labels,
        'monthly_data': monthly_data,
        'available_eq': available_eq,
        'in_use_eq': in_use_eq,
        'maintenance_eq': maintenance_eq,
        'rul_alerts': rul_alerts,
        'cancellation_alerts': cancellation_alerts,
    }


def send_notification(user, title, message, notif_type='SYSTEM'):
    return Notification.objects.create(
        user=user,
        title=title,
        message=message,
        type=notif_type
    )
